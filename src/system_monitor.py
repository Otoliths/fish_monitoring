"""System resource monitor — collects CPU / GPU / Memory / Temperature stats."""

import logging
import threading
import time

logger = logging.getLogger("fish_monitoring")


class SystemMonitor:
    """Collects system resource usage with psutil and optional GPUtil."""

    def __init__(self, interval: float = 2.0):
        self.interval = interval
        self._running = False
        self._thread = None
        self._lock = threading.Lock()

        # Current snapshot
        self.cpu_percent = 0.0
        self.gpu_percent = 0.0
        self.gpu_temp = 0
        self.memory_percent = 0.0
        self.memory_used_gb = 0.0
        self.memory_total_gb = 0.0
        self.disk_used_gb = 0.0
        self.disk_total_gb = 0.0
        self.gpu_memory_used_gb = 0.0
        self.gpu_memory_total_gb = 0.0

        # History (last 60 samples = 2 min at 2s interval)
        self.cpu_history = []
        self.gpu_history = []
        self.memory_history = []
        self.max_history = 60

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        logger.info("SystemMonitor started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    def snapshot(self) -> dict:
        import math
        def _s(v):
            if v is None or not math.isfinite(float(v)):
                return 0.0
            return float(v)
        with self._lock:
            return {
                "cpu_percent": _s(self.cpu_percent),
                "gpu_percent": _s(self.gpu_percent),
                "gpu_temp": int(_s(self.gpu_temp)),
                "memory_percent": _s(self.memory_percent),
                "memory_used_gb": _s(self.memory_used_gb),
                "memory_total_gb": _s(self.memory_total_gb),
                "disk_used_gb": _s(self.disk_used_gb),
                "disk_total_gb": _s(self.disk_total_gb),
                "gpu_memory_used_gb": _s(self.gpu_memory_used_gb),
                "gpu_memory_total_gb": _s(self.gpu_memory_total_gb),
                "cpu_history": [_s(v) for v in self.cpu_history],
                "gpu_history": [_s(v) for v in self.gpu_history],
                "memory_history": [_s(v) for v in self.memory_history],
            }

    def _poll_loop(self):
        import psutil

        # Jetson GPU detection
        _gpu_load_path = "/sys/devices/platform/17000000.gpu/load"
        _gpu_temp_path = "/sys/class/thermal/thermal_zone1/temp"

        while self._running:
            try:
                cpu = psutil.cpu_percent(interval=0.1)
                mem = psutil.virtual_memory()
                disk = psutil.disk_usage("/")

                # GPU load from Jetson sysfs (0–1000, divide by 10)
                gpu = 0.0
                try:
                    with open(_gpu_load_path) as f:
                        gpu = int(f.read().strip()) / 10.0
                except Exception:
                    pass

                # GPU temperature from thermal zone (millidegrees C)
                gpu_temp = 0
                try:
                    with open(_gpu_temp_path) as f:
                        gpu_temp = int(f.read().strip()) / 1000.0
                except Exception:
                    pass

                # GPU memory via cuda runtime
                gpu_mem_used = 0.0
                gpu_mem_total = 0.0
                try:
                    from cuda import cudart
                    _, free_bytes, total_bytes = cudart.cudaMemGetInfo()
                    gpu_mem_total = total_bytes / (1024 ** 3)
                    gpu_mem_used = (total_bytes - free_bytes) / (1024 ** 3)
                except Exception:
                    pass

                with self._lock:
                    self.cpu_percent = round(cpu, 1)
                    self.gpu_percent = round(gpu, 1)
                    self.gpu_temp = gpu_temp
                    self.memory_percent = round(mem.percent, 1)
                    self.memory_used_gb = round(mem.used / (1024 ** 3), 1)
                    self.memory_total_gb = round(mem.total / (1024 ** 3), 1)
                    self.disk_used_gb = round(disk.used / (1024 ** 3), 1)
                    self.disk_total_gb = round(disk.total / (1024 ** 3), 1)
                    self.gpu_memory_used_gb = round(gpu_mem_used, 1)
                    self.gpu_memory_total_gb = round(gpu_mem_total, 1)

                    self.cpu_history.append(self.cpu_percent)
                    self.gpu_history.append(self.gpu_percent)
                    self.memory_history.append(self.memory_percent)
                    if len(self.cpu_history) > self.max_history:
                        self.cpu_history = self.cpu_history[-self.max_history:]
                        self.gpu_history = self.gpu_history[-self.max_history:]
                        self.memory_history = self.memory_history[-self.max_history:]

            except Exception:
                logger.exception("SystemMonitor poll error")

            time.sleep(self.interval)
