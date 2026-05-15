#!/usr/bin/env python3
"""
Fish Monitoring System — Main Entry Point
Launches capture, inference, overlay, and web server threads.

Usage:
  conda activate fish_monitoring
  python run.py
"""

import sys
import signal
import threading
import queue
import time
import logging
from pathlib import Path

from src.config import AppConfig
from src.engine import TrtEngine
from src.preprocess import preprocess
from src.postprocess import PostProcessor
from src.overlay import overlay_loop
from src.web_server import start_server
from src.recorder import Recorder
from src.tracker import ByteTracker
from src.length_estimator import LengthEstimator
from src.camera_manager import CameraManager
from src.alarm_engine import AlarmEngine
from src.system_monitor import SystemMonitor


def inference_loop(engine, postprocessor, tracker, length_estimator,
                   raw_queue, det_queue, model_config, logger):
    """Inference thread: preprocess, run model, postprocess, track, estimate length."""
    logger.info("Inference thread started")
    input_size = model_config.input_width

    while True:
        try:
            item = raw_queue.get(timeout=1)
        except queue.Empty:
            continue

        cam_name, ts, frame = item
        try:
            tensor, letterbox_params, orig_shape = preprocess(frame, input_size)
            outputs = engine.infer(tensor)
            detections = postprocessor.parse_outputs(outputs, orig_shape, letterbox_params)
        except Exception as e:
            logger.error(f"Inference error: {e}")
            detections = []

        # Multi-object tracking
        if detections:
            detections = tracker.update(detections)
            # Estimate fish length for tracked detections
            detections = length_estimator.estimate_batch(detections)

        if det_queue.full():
            try:
                det_queue.get_nowait()
            except Exception:
                pass
        det_queue.put((cam_name, frame, detections))


def setup_logger(logging_config):
    log_dir = Path(logging_config.file).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("fish_monitoring")
    logger.setLevel(getattr(logging, logging_config.level.upper(), logging.INFO))

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(threadName)s: %(message)s"
    )

    fh = logging.FileHandler(logging_config.file)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    return logger


def main():
    config = AppConfig.from_yaml("config.yaml")
    logger = setup_logger(config.logging)
    logger.info("Fish Monitoring System starting")

    # Queues (bounded to prevent memory growth)
    raw_frame_queue = queue.Queue(maxsize=2)
    det_frame_queue = queue.Queue(maxsize=2)
    web_frame_queue = queue.Queue(maxsize=5)

    # Inference engine
    engine_path = config.model.engine_path
    if not Path(engine_path).exists():
        logger.error(f"TensorRT engine not found: {engine_path}")
        logger.error("Please build the engine first: trtexec --onnx=weight/best.onnx "
                      "--saveEngine=weight/best_fp16.engine --fp16")
        sys.exit(1)

    logger.info(f"Loading TensorRT engine: {engine_path}")
    engine = TrtEngine(engine_path)
    postprocessor = PostProcessor(config.model)

    # Tracker and length estimator
    tracker = ByteTracker(
        track_high_thresh=config.model.track_high_thresh,
        track_low_thresh=config.model.track_low_thresh,
        max_time_lost=config.model.track_max_time_lost,
    )
    length_estimator = LengthEstimator(pixel_per_cm=config.model.pixel_per_cm)

    # Recorder
    recorder = Recorder(config.storage) if config.storage.enabled else None

    # Camera manager, alarm engine, system monitor
    cam_mgr = CameraManager()
    cam_mgr.set_frame_queue(raw_frame_queue)
    alarm_eng = AlarmEngine()
    sys_mon = SystemMonitor(interval=2.0)

    # Cameras are started via data-access UI (POST /api/data-sources/{id}/start)
    # which calls camera_manager.add() + camera_manager.start()

    # Start threads
    stop_event = threading.Event()

    threads = [
        threading.Thread(target=inference_loop,
                         args=(engine, postprocessor, tracker, length_estimator,
                               raw_frame_queue, det_frame_queue, config.model, logger),
                         name="inference", daemon=True),
        threading.Thread(target=overlay_loop,
                         args=(det_frame_queue, web_frame_queue,
                               config.model, recorder, logger),
                         name="overlay", daemon=True),
    ]

    for t in threads:
        t.start()
        logger.info(f"Started thread: {t.name}")

    # Signal handling
    def shutdown(signum, frame):
        logger.info("Shutdown signal received")
        stop_event.set()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Start web server (blocking on main thread)
    try:
        logger.info(f"Web server starting on {config.web.host}:{config.web.port}")
        start_server(config.web, web_frame_queue, stop_event,
                     cam_mgr=cam_mgr, alarm_eng=alarm_eng, sys_mon=sys_mon, cfg=config)
    except KeyboardInterrupt:
        pass
    finally:
        logger.info("Shutting down...")
        stop_event.set()
        cam_mgr.shutdown()
        for t in threads:
            t.join(timeout=5.0)
        logger.info("Shutdown complete")


if __name__ == "__main__":
    main()
