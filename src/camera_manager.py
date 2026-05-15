"""Multi-camera manager — manages StreamSource lifecycle and capture threads."""

import logging
import threading
import time
import queue
from dataclasses import dataclass
from typing import Optional

from src.camera import StreamSource

logger = logging.getLogger("fish_monitoring")


@dataclass
class CameraState:
    id: int
    name: str
    rtsp_url: str
    codec: str = "h264"
    ai_strategy: str = "detect"
    detect_interval: int = 1
    status: str = "offline"
    error: str = ""
    started_at: float = 0.0


class CameraManager:
    """Manages lifecycle of multiple camera capture threads with real stream control."""

    def __init__(self):
        self._cameras: dict[int, CameraState] = {}
        self._streams: dict[int, StreamSource] = {}
        self._threads: dict[int, threading.Thread] = {}
        self._stop_flags: dict[int, threading.Event] = {}
        self._next_id = 1
        self._lock = threading.Lock()
        self._raw_frame_queue: Optional[queue.Queue] = None

    def set_frame_queue(self, q: queue.Queue):
        self._raw_frame_queue = q

    def add(self, name: str, rtsp_url: str, codec: str = "h264",
            ai_strategy: str = "detect", detect_interval: int = 1) -> CameraState:
        with self._lock:
            cam = CameraState(
                id=self._next_id,
                name=name,
                rtsp_url=rtsp_url,
                codec=codec,
                ai_strategy=ai_strategy,
                detect_interval=detect_interval,
            )
            self._cameras[cam.id] = cam
            self._next_id += 1
            logger.info("Camera %d added: %s", cam.id, cam.name)
            return cam

    def remove(self, cam_id: int) -> bool:
        with self._lock:
            cam = self._cameras.get(cam_id)
            if not cam:
                return False
            if cam.status == "online":
                self._stop_locked(cam_id)
            del self._cameras[cam_id]
            logger.info("Camera %d removed", cam_id)
            return True

    def start(self, cam_id: int) -> bool:
        with self._lock:
            cam = self._cameras.get(cam_id)
            if not cam:
                return False
            if cam.status in ("online", "reconnecting"):
                return True
            cam.status = "connecting"
            stream_url = cam.rtsp_url

        # Open stream outside lock (I/O)
        try:
            stream = StreamSource(stream_url=stream_url)
            stream.open()
        except Exception as e:
            with self._lock:
                cam.status = "offline"
                cam.error = str(e)
            logger.error("Camera %d start failed: %s", cam_id, e)
            return False

        with self._lock:
            cam.status = "online"
            cam.started_at = time.time()
            cam.error = ""
            self._streams[cam_id] = stream
            stop_flag = threading.Event()
            self._stop_flags[cam_id] = stop_flag
            t = threading.Thread(
                target=self._capture_loop,
                args=(cam_id, stream, stop_flag),
                name=f"capture-cam{cam_id}",
                daemon=True,
            )
            self._threads[cam_id] = t
            t.start()
        logger.info("Camera %d started: %s", cam_id, cam.name)
        return True

    def stop(self, cam_id: int) -> bool:
        with self._lock:
            cam = self._cameras.get(cam_id)
            if not cam:
                return False
            if cam.status != "online":
                return True
            self._stop_locked(cam_id)
            cam.status = "offline"
            logger.info("Camera %d stopped", cam_id)
            return True

    def update(self, cam_id: int, **kwargs) -> Optional[CameraState]:
        need_restart = False
        new_url = None

        with self._lock:
            cam = self._cameras.get(cam_id)
            if not cam:
                return None

            was_online = cam.status == "online"
            url_changed = "rtsp_url" in kwargs and kwargs["rtsp_url"] != cam.rtsp_url
            codec_changed = "codec" in kwargs and kwargs["codec"] != cam.codec

            for k, v in kwargs.items():
                if hasattr(cam, k):
                    setattr(cam, k, v)

            if was_online and (url_changed or codec_changed):
                need_restart = True
                new_url = cam.rtsp_url
                cam.status = "reconnecting"
                cam.error = ""

        if need_restart:
            # Stop old stream (brief lock for cleanup bookkeeping)
            with self._lock:
                if cam_id in self._stop_flags:
                    flag = self._stop_flags.pop(cam_id)
                    flag.set()
                if cam_id in self._threads:
                    t = self._threads.pop(cam_id)
                else:
                    t = None
                if cam_id in self._streams:
                    old_stream = self._streams.pop(cam_id)
                else:
                    old_stream = None

            # Join outside lock to avoid deadlock
            if t is not None:
                t.join(timeout=3)
            if old_stream is not None:
                old_stream.release()

            # Open new stream
            try:
                stream = StreamSource(stream_url=new_url)
                stream.open()

                with self._lock:
                    cam.status = "online"
                    self._streams[cam_id] = stream
                    stop_flag = threading.Event()
                    self._stop_flags[cam_id] = stop_flag
                    t = threading.Thread(
                        target=self._capture_loop,
                        args=(cam_id, stream, stop_flag),
                        name=f"capture-cam{cam_id}",
                        daemon=True,
                    )
                    self._threads[cam_id] = t
                    t.start()
                logger.info("Camera %d restarted with new URL: %s", cam_id, cam.name)
            except Exception as e:
                with self._lock:
                    cam.status = "offline"
                    cam.error = str(e)
                logger.error("Camera %d restart failed: %s", cam_id, e)

        return self._cameras.get(cam_id)

    def get(self, cam_id: int) -> Optional[CameraState]:
        return self._cameras.get(cam_id)

    def list_all(self) -> list[CameraState]:
        with self._lock:
            return list(self._cameras.values())

    def to_dict(self, cam: CameraState) -> dict:
        return {
            "id": cam.id,
            "name": cam.name,
            "rtsp_url": cam.rtsp_url,
            "codec": cam.codec,
            "ai_strategy": cam.ai_strategy,
            "detect_interval": cam.detect_interval,
            "status": cam.status,
            "error": cam.error,
        }

    def shutdown(self):
        with self._lock:
            for cam_id in list(self._cameras.keys()):
                self._stop_locked(cam_id)
                self._cameras[cam_id].status = "offline"

    # ---- internal ----

    def _stop_locked(self, cam_id: int):
        """Must be called with _lock held."""
        if cam_id in self._stop_flags:
            self._stop_flags[cam_id].set()
            del self._stop_flags[cam_id]

        if cam_id in self._threads:
            self._threads[cam_id].join(timeout=3)
            del self._threads[cam_id]

        if cam_id in self._streams:
            self._streams[cam_id].release()
            del self._streams[cam_id]

    def _capture_loop(self, cam_id: int, stream: StreamSource, stop_flag: threading.Event):
        """Capture frames from a camera and push to the shared raw queue."""
        logger.info("Capture thread started for camera %d", cam_id)
        frame_idx = 0
        q = self._raw_frame_queue

        while not stop_flag.is_set():
            frame = stream.read()
            if frame is not None:
                frame_idx += 1
                if frame_idx == 1:
                    logger.info("Camera %d first frame: %s", cam_id, frame.shape)
                if frame_idx % 100 == 0:
                    logger.info("Camera %d frame %d", cam_id, frame_idx)

                if q is not None:
                    if q.full():
                        try:
                            q.get_nowait()
                        except queue.Empty:
                            pass
                    cam_name = self._cameras[cam_id].name
                    q.put((cam_name, time.time(), frame))
            # stream.read() handles its own reconnect delays

        logger.info("Capture thread stopped for camera %d (%d frames)", cam_id, frame_idx)
