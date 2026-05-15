from dataclasses import dataclass, field
from typing import List
from pathlib import Path
import yaml


@dataclass
class CameraConfig:
    stream_url: str
    width: int = 1920
    height: int = 1080
    fps: int = 30
    reconnect_initial_delay: float = 1.0
    reconnect_max_delay: float = 30.0
    max_consecutive_failures: int = 30


@dataclass
class ModelConfig:
    engine_path: str = "weight/best_fp16.engine"
    input_width: int = 640
    input_height: int = 640
    confidence_threshold: float = 0.25
    nms_iou_threshold: float = 0.45
    pixel_per_cm: float = 12.0
    track_high_thresh: float = 0.5
    track_low_thresh: float = 0.1
    track_max_time_lost: int = 30
    species_names: List[str] = field(default_factory=list)


@dataclass
class InferenceConfig:
    fp16: bool = True
    max_batch_size: int = 1


@dataclass
class WebConfig:
    host: str = "0.0.0.0"
    port: int = 8000
    jpeg_quality: int = 85
    max_websocket_connections: int = 10


@dataclass
class StorageConfig:
    enabled: bool = False
    save_detection_screenshots: bool = True
    screenshot_dir: str = "data/screenshots"
    recording_enabled: bool = False
    recording_dir: str = "data/recordings"
    max_storage_gb: int = 10
    retention_days: int = 30


@dataclass
class LoggingConfig:
    level: str = "INFO"
    file: str = "logs/fish_monitor.log"
    max_file_size_mb: int = 50
    backup_count: int = 5


@dataclass
class AppConfig:
    camera: CameraConfig
    model: ModelConfig
    inference: InferenceConfig
    web: WebConfig
    storage: StorageConfig
    logging: LoggingConfig

    @classmethod
    def from_yaml(cls, path: str) -> "AppConfig":
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(
            camera=CameraConfig(**data.get("camera", {})),
            model=ModelConfig(**data.get("model", {})),
            inference=InferenceConfig(**data.get("inference", {})),
            web=WebConfig(**data.get("web", {})),
            storage=StorageConfig(**data.get("storage", {})),
            logging=LoggingConfig(**data.get("logging", {})),
        )
