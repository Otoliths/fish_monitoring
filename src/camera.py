import cv2
import time
import numpy as np
from typing import Optional


class StreamSource:
    """
    Video stream capture supporting HLS/HTTP and RTSP sources.
    - HLS (m3u8): OpenCV/ffmpeg backend
    - RTSP: GStreamer hardware decode (nvv4l2decoder)
    """

    def __init__(self, stream_url: str, reconnect_delay: float = 1.0,
                 max_reconnect_delay: float = 30.0,
                 max_consecutive_failures: int = 30):
        self.stream_url = stream_url
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_delay = max_reconnect_delay
        self.max_consecutive_failures = max_consecutive_failures
        self.cap = None
        self.consecutive_failures = 0
        self._is_rtsp = stream_url.lower().startswith("rtsp://")
        self._is_local = not self._is_rtsp and not stream_url.lower().startswith("http://") and not stream_url.lower().startswith("https://")

    def open(self):
        if self._is_rtsp:
            self._open_rtsp()
        elif self._is_local:
            self._open_local()
        else:
            self._open_http()

    def _open_http(self):
        self.cap = cv2.VideoCapture(self.stream_url)
        if not self.cap.isOpened():
            raise RuntimeError(f"Failed to open stream: {self.stream_url}")
        # Set buffer size small for low latency
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def _open_local(self):
        self.cap = cv2.VideoCapture(self.stream_url)
        if not self.cap.isOpened():
            raise RuntimeError(f"Failed to open local video: {self.stream_url}")
        self._local_frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._local_fps = self.cap.get(cv2.CAP_PROP_FPS)

    def _open_rtsp(self):
        # Try GStreamer HW decode first, fall back to OpenCV ffmpeg
        pipeline = (
            f"rtspsrc location={self.stream_url} latency=0 protocols=tcp "
            "! rtph264depay ! h264parse ! nvv4l2decoder "
            "! nvvidconv ! video/x-raw,format=BGRx "
            "! videoconvert ! video/x-raw,format=BGR "
            "! appsink name=sink emit-signals=True sync=False "
            "drop=True max-buffers=2"
        )
        self.cap = cv2.VideoCapture(pipeline, cv2.CAP_GSTREAMER)
        if not self.cap.isOpened():
            # Fallback: OpenCV ffmpeg backend (software decode)
            self.cap = cv2.VideoCapture(self.stream_url)
            if not self.cap.isOpened():
                raise RuntimeError(f"Failed to open RTSP stream: {self.stream_url}")
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def read(self) -> Optional[np.ndarray]:
        if self.cap is None:
            try:
                self.open()
            except Exception:
                self.consecutive_failures += 1
                time.sleep(self.reconnect_delay)
                self.reconnect_delay = min(
                    self.reconnect_delay * 2, self.max_reconnect_delay
                )
            return None

        ret, frame = self.cap.read()
        if not ret or frame is None:
            if self._is_local:
                # Loop local video back to start
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    self.consecutive_failures += 1
                    time.sleep(0.01)
                    return None
            else:
                self.consecutive_failures += 1
                if self.consecutive_failures >= self.max_consecutive_failures:
                    self._reconnect()
                time.sleep(0.01)
                return None

        self.consecutive_failures = 0
        self.reconnect_delay = 1.0
        return frame

    def _reconnect(self):
        if self.cap:
            self.cap.release()
            self.cap = None
        time.sleep(self.reconnect_delay)
        self.reconnect_delay = min(
            self.reconnect_delay * 2, self.max_reconnect_delay
        )
        try:
            self.open()
        except Exception:
            pass
        self.consecutive_failures = 0

    def release(self):
        if self.cap:
            self.cap.release()
            self.cap = None


def capture_loop(camera: StreamSource, frame_queue, logger):
    """Capture thread: reads frames and pushes to queue."""
    logger.info(f"Capture thread started ({'RTSP+HW' if camera._is_rtsp else 'HLS/HTTP'})")
    frame_idx = 0
    while True:
        frame = camera.read()
        if frame is not None:
            frame_idx += 1
            if frame_idx == 1:
                logger.info(f"First frame captured: {frame.shape}")
            if frame_idx % 100 == 0:
                logger.info(f"Frame {frame_idx}")
            if frame_queue.full():
                try:
                    frame_queue.get_nowait()
                except Exception:
                    pass
            frame_queue.put((time.time(), frame))
