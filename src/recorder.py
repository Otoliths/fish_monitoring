import time
import cv2
from pathlib import Path
from datetime import datetime


class Recorder:
    def __init__(self, storage_config):
        self.config = storage_config
        self.screenshot_dir = Path(storage_config.screenshot_dir)
        self.recording_dir = Path(storage_config.recording_dir)
        self.save_screenshots = storage_config.save_detection_screenshots
        self.last_save_time = 0
        self.save_interval = 1.0  # minimum seconds between saves

        if self.save_screenshots:
            self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        if storage_config.recording_enabled:
            self.recording_dir.mkdir(parents=True, exist_ok=True)

    def save_screenshot(self, frame, detections):
        if not self.save_screenshots:
            return

        now = time.time()
        if now - self.last_save_time < self.save_interval:
            return
        self.last_save_time = now

        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        species = "_".join(set(d["class_name"] for d in detections))
        filename = f"{ts}_{species}.jpg"
        filepath = self.screenshot_dir / filename
        cv2.imwrite(str(filepath), frame)
