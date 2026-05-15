import ctypes
import numpy as np
import tensorrt as trt
from cuda import cuda, cudart


class TrtEngine:
    """TensorRT 10.x engine with GPU-accelerated inference."""

    def __init__(self, engine_path: str):
        self.logger = trt.Logger(trt.Logger.WARNING)
        self.runtime = trt.Runtime(self.logger)

        with open(engine_path, "rb") as f:
            engine_data = f.read()
        self.engine = self.runtime.deserialize_cuda_engine(engine_data)
        self.context = self.engine.create_execution_context()

        self.inputs = []
        self.outputs = []
        self.stream = None

        self._allocate_buffers()

    def _allocate_buffers(self):
        for i in range(self.engine.num_io_tensors):
            name = self.engine.get_tensor_name(i)
            shape = self.engine.get_tensor_shape(name)
            dtype = self.engine.get_tensor_dtype(name)
            size = trt.volume(shape)

            if dtype == trt.DataType.FLOAT:
                itemsize, np_dtype = 4, np.float32
            elif dtype == trt.DataType.HALF:
                itemsize, np_dtype = 2, np.float16
            elif dtype == trt.DataType.INT32:
                itemsize, np_dtype = 4, np.int32
            else:
                itemsize, np_dtype = 1, np.uint8

            buf_bytes = int(size * itemsize)
            _, d_buf = cuda.cuMemAlloc(buf_bytes)
            _, h_buf = cudart.cudaHostAlloc(buf_bytes, cudart.cudaHostAllocWriteCombined)

            info = {
                "name": name, "shape": tuple(shape), "dtype": dtype,
                "device": d_buf, "host": h_buf, "np_dtype": np_dtype,
                "size": int(size), "bytes": buf_bytes,
            }

            if self.engine.get_tensor_mode(name) == trt.TensorIOMode.INPUT:
                self.inputs.append(info)
            else:
                self.outputs.append(info)

        self.stream = cuda.cuStreamCreate(0)[1]

    def infer(self, input_data: np.ndarray):
        """Run GPU-accelerated inference. Returns list of output numpy arrays."""

        # Copy input to device via page-locked host buffer
        inp = self.inputs[0]
        host_in = _view_as_array(inp["host"], inp["shape"], inp["np_dtype"])
        host_in[:] = input_data.astype(inp["np_dtype"])
        cuda.cuMemcpyHtoDAsync(inp["device"], inp["host"], inp["bytes"], self.stream)

        # Set tensor addresses (TensorRT 10 API)
        for info in self.inputs + self.outputs:
            self.context.set_tensor_address(info["name"], info["device"])

        # Async execution
        self.context.execute_async_v3(self.stream)

        # Copy outputs device → host
        for out in self.outputs:
            cuda.cuMemcpyDtoHAsync(out["host"], out["device"], out["bytes"], self.stream)

        cuda.cuStreamSynchronize(self.stream)

        return [
            _view_as_array(o["host"], o["shape"], o["np_dtype"]).copy()
            for o in self.outputs
        ]

    def get_input_info(self):
        return self.inputs[0] if self.inputs else None

    def get_output_info(self):
        return self.outputs

    def __del__(self):
        try:
            if self.stream is not None:
                cuda.cuStreamDestroy(self.stream)
            for info in self.inputs + self.outputs:
                cuda.cuMemFree(info["device"])
                cudart.cudaFreeHost(info["host"])
        except Exception:
            pass


def _view_as_array(host_ptr, shape, np_dtype):
    """Wrap a cudaHostAlloc pointer as a writable numpy array."""
    total = int(np.prod(shape))
    ctype = _np_to_ctypes(np_dtype)
    buf_t = ctype * total
    buf = buf_t.from_address(host_ptr)
    arr = np.ctypeslib.as_array(buf)
    return arr.reshape(shape)


def _np_to_ctypes(np_dtype):
    mapping = {
        np.float32: ctypes.c_float,
        np.float16: ctypes.c_uint16,
        np.int32: ctypes.c_int32,
        np.uint8: ctypes.c_uint8,
    }
    return mapping.get(np_dtype, ctypes.c_uint8)
