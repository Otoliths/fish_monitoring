"""Alarm engine — triggers alarms based on detection rules."""

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger("fish_monitoring")


class AlarmLevel(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlarmType(str, Enum):
    INVASIVE = "invasive"
    HIGH_COUNT = "count"
    RARE_SPECIES = "rare"


RARE_SPECIES = {"拉萨裸裂尻鱼", "高原鳅", "中华青鳉"}
INVASIVE_SPECIES = {}  # Configure per deployment


@dataclass
class Alarm:
    id: int
    camera_id: int
    camera_name: str
    species: str
    level: AlarmLevel
    alarm_type: AlarmType
    confidence: float
    length_cm: float
    snapshot_jpeg: bytes | None
    original_jpeg: bytes | None = None
    processed: bool = False
    alarm_time: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))


class AlarmEngine:
    """Evaluates detection batches against alarm rules."""

    def __init__(self, max_alarms: int = 500):
        self._alarms: list[Alarm] = []
        self._next_id = 1
        self._lock = threading.Lock()
        self.max_alarms = max_alarms
        self._alarm_db = None

        # Rule: min confidence to trigger any alarm
        self.min_confidence = 0.7

        # Rule: high count threshold per species per frame
        self.high_count_threshold = 10

    def set_alarm_db(self, db):
        self._alarm_db = db

    def evaluate(self, detections: list, camera_id: int, camera_name: str,
                 snapshot_jpeg: bytes | None = None,
                 original_jpeg: bytes | None = None):
        """Evaluate a batch of detections and trigger relevant alarms."""
        if not detections:
            return

        # Count by species
        species_counts: dict[str, list] = {}
        for d in detections:
            species = d.get("class_name", "fish")
            score = float(d.get("score", 0))
            if score < self.min_confidence:
                continue
            species_counts.setdefault(species, []).append(d)

        for species, items in species_counts.items():
            count = len(items)
            best = max(items, key=lambda d: float(d.get("score", 0)))
            best_bbox = [int(v) for v in best.get("bbox", [0, 0, 0, 0])]

            # Invasive species check
            if species in INVASIVE_SPECIES:
                self._add_alarm(Alarm(
                    id=0,
                    camera_id=camera_id,
                    camera_name=camera_name,
                    species=species,
                    level=AlarmLevel.CRITICAL,
                    alarm_type=AlarmType.INVASIVE,
                    confidence=float(best.get("score", 0)),
                    length_cm=float(best.get("length_cm", 0)),
                    snapshot_jpeg=snapshot_jpeg,
                    original_jpeg=original_jpeg,
                ), bbox=best_bbox)

            # High count check
            if count >= self.high_count_threshold:
                self._add_alarm(Alarm(
                    id=0,
                    camera_id=camera_id,
                    camera_name=camera_name,
                    species=species,
                    level=AlarmLevel.WARNING,
                    alarm_type=AlarmType.HIGH_COUNT,
                    confidence=float(best.get("score", 0)),
                    length_cm=0,
                    snapshot_jpeg=snapshot_jpeg,
                    original_jpeg=original_jpeg,
                ), bbox=best_bbox)

            # Rare species check
            if species in RARE_SPECIES:
                self._add_alarm(Alarm(
                    id=0,
                    camera_id=camera_id,
                    camera_name=camera_name,
                    species=species,
                    level=AlarmLevel.INFO,
                    alarm_type=AlarmType.RARE_SPECIES,
                    confidence=float(best.get("score", 0)),
                    length_cm=float(best.get("length_cm", 0)),
                    snapshot_jpeg=snapshot_jpeg,
                    original_jpeg=original_jpeg,
                ), bbox=best_bbox)

    def _add_alarm(self, alarm: Alarm, bbox: list[int] | None = None):
        with self._lock:
            alarm.id = self._next_id
            self._next_id += 1
            self._alarms.append(alarm)
            if len(self._alarms) > self.max_alarms:
                self._alarms = self._alarms[-self.max_alarms:]

        # Also write to persistent alarm DB
        if self._alarm_db:
            bb = bbox or [0, 0, 0, 0]
            self._alarm_db.insert({
                "camera_id": alarm.camera_id,
                "camera_name": alarm.camera_name,
                "data_source": "rtsp",
                "ip_address": "",
                "species": alarm.species,
                "confidence": alarm.confidence,
                "bbox": bb,
                "length_cm": alarm.length_cm,
                "count": 1,
                "detection_type": "alarm",
                "danger_level": alarm.level.value,
                "alarm_type": alarm.alarm_type.value,
                "snapshot_jpeg": alarm.snapshot_jpeg,
                "original_jpeg": alarm.original_jpeg,
                "alarm_time": alarm.alarm_time,
            })

    def list_all(self, level: str | None = None,
                 species: str | None = None,
                 processed: bool | None = None,
                 limit: int = 50) -> list[Alarm]:
        with self._lock:
            result = self._alarms
            if level:
                result = [a for a in result if a.level.value == level]
            if species:
                result = [a for a in result if a.species == species]
            if processed is not None:
                result = [a for a in result if a.processed == processed]
            return list(reversed(result))[:limit]

    def mark_processed(self, alarm_id: int) -> bool:
        with self._lock:
            for a in self._alarms:
                if a.id == alarm_id:
                    a.processed = True
                    return True
            return False

    def to_dict(self, alarm: Alarm) -> dict:
        return {
            "id": alarm.id,
            "camera_id": alarm.camera_id,
            "camera_name": alarm.camera_name,
            "species": alarm.species,
            "level": alarm.level.value,
            "level_text": {"critical": "严重", "warning": "警告", "info": "提示"}[alarm.level.value],
            "alarm_type": alarm.alarm_type.value,
            "confidence": round(alarm.confidence, 3),
            "length_cm": alarm.length_cm,
            "processed": alarm.processed,
            "alarm_time": alarm.alarm_time,
            "has_snapshot": alarm.snapshot_jpeg is not None and len(alarm.snapshot_jpeg) > 0,
            "has_original": alarm.original_jpeg is not None and len(alarm.original_jpeg) > 0,
        }
