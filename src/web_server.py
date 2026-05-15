import asyncio
import io
import json
import os
import struct
import time
import logging
import zipfile
import tempfile
import shutil
import uuid
from typing import List, Optional

import cv2
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, Header, Request, UploadFile, File, Form
from fastapi.responses import StreamingResponse, HTMLResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import yaml

from src.alarm_db import AlarmDB, get_alarm_db

logger = logging.getLogger("fish_monitoring")

app = FastAPI(title="Fish Monitoring System")

# Shared state (initialized by start_server)
web_frame_queue = None
camera_manager = None
alarm_engine = None
alarm_db: AlarmDB | None = None
system_monitor = None
app_config = None  # AppConfig instance for runtime config updates
CONFIG_PATH = "config.yaml"
WEIGHT_DIR = "weight"

_start_time = time.time()
_frame_count = 0
_last_detections = []
_latest_frame_info = {"fps": 0, "timestamp": ""}
_detection_history: list = []
_detection_id_counter = 0
_detection_snapshots: dict[int, bytes] = {}
_max_detection_history = 500


# ---- Pydantic models ----

class LoginRequest(BaseModel):
    username: str
    password: str


class CameraCreate(BaseModel):
    name: str
    rtsp_url: str
    codec: str = "h264"
    ai_strategy: str = "detect"
    detect_interval: int = 1


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    rtsp_url: Optional[str] = None
    codec: Optional[str] = None
    ai_strategy: Optional[str] = None
    detect_interval: Optional[int] = None


class AlarmProcessRequest(BaseModel):
    action: str = "confirm"  # confirm | false_positive | reset
    handler: str = ""
    opinion: str = ""


class AlarmBatchRequest(BaseModel):
    action: str  # process | delete
    ids: list[int]
    status: str = "confirmed"  # for process action
    handler: str = ""
    opinion: str = ""


# ---- Connection Manager ----

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active_connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active_connections:
            self.active_connections.remove(ws)

    async def broadcast(self, message: bytes):
        stale = []
        for ws in self.active_connections:
            try:
                await ws.send_bytes(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


manager = ConnectionManager()


# ---- Frame protocol ----

def _build_frame_message(frame_data: dict) -> bytes:
    global _latest_frame_info
    jpeg = frame_data.get("jpeg", b"")
    detections = frame_data.get("detections", [])
    camera_name = frame_data.get("camera_name", "鱼道摄像头 #1")

    clean_dets = []
    for d in detections:
        clean_dets.append({
            "track_id": d.get("track_id", 0),
            "species": d.get("class_name", "fish"),
            "confidence": round(float(d.get("score", 0)), 3),
            "bbox": [int(v) for v in d.get("bbox", [0, 0, 0, 0])],
            "length_cm": round(float(d.get("length_cm", 0)), 1),
        })

    header = {
        "type": "frame",
        "camera_id": camera_name,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        "fps": round(_latest_frame_info.get("fps", 0), 1),
        "detections": clean_dets,
        "frame_size": len(jpeg),
    }
    header_json = json.dumps(header, ensure_ascii=False).encode("utf-8")
    header_len = struct.pack("<I", len(header_json))
    return header_len + header_json + jpeg


async def broadcast_loop():
    global _frame_count, _last_detections, _latest_frame_info, _detection_history
    loop = asyncio.get_event_loop()
    last_fps_time = time.time()
    local_frame_count = 0

    while True:
        frame_data = await loop.run_in_executor(None, web_frame_queue.get)
        _frame_count += 1
        local_frame_count += 1

        now = time.time()
        elapsed = now - last_fps_time
        if elapsed >= 2.0:
            _latest_frame_info["fps"] = local_frame_count / elapsed
            local_frame_count = 0
            last_fps_time = now

        detections = frame_data.get("detections", [])
        camera_name = frame_data.get("camera_name", "鱼道摄像头 #1")
        if detections:
            global _detection_id_counter, _detection_snapshots
            _last_detections = detections
            ts = time.strftime("%Y-%m-%d %H:%M:%S")
            snapshot_jpeg = frame_data.get("jpeg", b"")
            original_jpeg = frame_data.get("original_jpeg", b"")
            for d in detections:
                _detection_id_counter += 1
                did = _detection_id_counter
                _detection_history.append({
                    "id": did,
                    "track_id": d.get("track_id", 0),
                    "species": d.get("class_name", "fish"),
                    "confidence": round(float(d.get("score", 0)), 3),
                    "bbox": [int(v) for v in d.get("bbox", [0, 0, 0, 0])],
                    "length_cm": round(float(d.get("length_cm", 0)), 1),
                    "camera_id": 1,
                    "site": camera_name,
                    "detect_time": ts,
                })
                if snapshot_jpeg:
                    _detection_snapshots[did] = snapshot_jpeg

                # Also write to alarm DB
                if alarm_db:
                    bbox = d.get("bbox", [0, 0, 0, 0])
                    alarm_db.insert({
                        "camera_id": 1,
                        "camera_name": camera_name,
                        "data_source": "rtsp",
                        "ip_address": "",
                        "species": d.get("class_name", "fish"),
                        "confidence": float(d.get("score", 0)),
                        "bbox": bbox,
                        "length_cm": float(d.get("length_cm", 0)),
                        "count": 1,
                        "detection_type": "detection",
                        "danger_level": "info",
                        "alarm_type": "",
                        "snapshot_jpeg": snapshot_jpeg,
                        "original_jpeg": original_jpeg,
                        "alarm_time": ts,
                    })

            # Trim history and snapshots together
            if len(_detection_history) > _max_detection_history:
                removed = _detection_history[:-_max_detection_history]
                _detection_history = _detection_history[-_max_detection_history:]
                for entry in removed:
                    _detection_snapshots.pop(entry["id"], None)

            # Feed alarm engine (also writes to alarm DB with elevated levels)
            if alarm_engine:
                alarm_engine.evaluate(
                    detections,
                    camera_id=1,
                    camera_name=camera_name,
                    snapshot_jpeg=frame_data.get("jpeg"),
                    original_jpeg=frame_data.get("original_jpeg"),
                )

        message = _build_frame_message(frame_data)
        await manager.broadcast(message)


# ---- Lifecycle ----

@app.on_event("startup")
async def startup():
    asyncio.create_task(broadcast_loop())
    if system_monitor:
        system_monitor.start()
    # Mount Vue3 assets as static files if dist exists
    if _HAS_VUE_DIST:
        assets_dir = os.path.join(_VUE_DIST, "assets")
        if os.path.isdir(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
    logger.info("Broadcast loop started")


@app.on_event("shutdown")
async def shutdown():
    if system_monitor:
        system_monitor.stop()


# ---- WebSocket ----

@app.websocket("/ws/stream")
async def stream_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)


# ---- MJPEG ----

async def mjpeg_generator():
    while True:
        frame_data = await asyncio.get_event_loop().run_in_executor(
            None, web_frame_queue.get
        )
        jpeg_bytes = frame_data.get("jpeg", b"")
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + jpeg_bytes + b"\r\n")


@app.get("/stream")
async def mjpeg_stream():
    return StreamingResponse(
        mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


# ---- Auth ----

@app.post("/api/auth/login")
async def login(req: LoginRequest):
    from src.auth import authenticate, create_token
    user = authenticate(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(user["username"], user["role"])
    return {"token": token, "username": user["username"], "role": user["role"]}


# ---- Cameras CRUD ----

@app.get("/api/cameras")
async def list_cameras():
    if not camera_manager:
        return []
    return [camera_manager.to_dict(c) for c in camera_manager.list_all()]


@app.post("/api/cameras")
async def create_camera(req: CameraCreate):
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")
    cam = camera_manager.add(
        name=req.name, rtsp_url=req.rtsp_url,
        codec=req.codec, ai_strategy=req.ai_strategy,
        detect_interval=req.detect_interval,
    )
    return camera_manager.to_dict(cam)


@app.put("/api/cameras/{cam_id}")
async def update_camera(cam_id: int, req: CameraUpdate):
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")
    cam = camera_manager.update(cam_id, **req.model_dump(exclude_none=True))
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    return camera_manager.to_dict(cam)


@app.delete("/api/cameras/{cam_id}")
async def delete_camera(cam_id: int):
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")
    if not camera_manager.remove(cam_id):
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"ok": True}


@app.post("/api/cameras/{cam_id}/start")
async def start_camera(cam_id: int):
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")
    if not camera_manager.start(cam_id):
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"ok": True}


@app.post("/api/cameras/{cam_id}/stop")
async def stop_camera(cam_id: int):
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")
    if not camera_manager.stop(cam_id):
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"ok": True}


# ---- Alarms (DB-backed) ----

def _alarm_row_to_dict(row: dict) -> dict:
    """Convert DB row to API response dict."""
    level = row.get("danger_level", "info")
    level_text = {"critical": "严重", "warning": "警告", "info": "提示"}.get(level, "提示")
    status = row.get("processed_status", "unprocessed")
    status_text = {"unprocessed": "未处理", "confirmed": "已确认", "false_positive": "误报"}.get(status, "未处理")
    return {
        "id": row["id"],
        "camera_id": row.get("camera_id", 1),
        "camera_name": row.get("camera_name", ""),
        "data_source": row.get("data_source", "rtsp"),
        "ip_address": row.get("ip_address", ""),
        "species": row["species"],
        "confidence": row.get("confidence", 0),
        "bbox_x1": row.get("bbox_x1", 0),
        "bbox_y1": row.get("bbox_y1", 0),
        "bbox_x2": row.get("bbox_x2", 0),
        "bbox_y2": row.get("bbox_y2", 0),
        "length_cm": row.get("length_cm", 0),
        "count": row.get("count", 1),
        "detection_type": row.get("detection_type", "detection"),
        "danger_level": level,
        "level_text": level_text,
        "alarm_type": row.get("alarm_type", ""),
        "processed_status": status,
        "processed_status_text": status_text,
        "processed_by": row.get("processed_by", ""),
        "processed_opinion": row.get("processed_opinion", ""),
        "processed_time": row.get("processed_time", ""),
        "alarm_time": row.get("alarm_time", ""),
        "has_snapshot": row.get("snapshot_jpeg") is not None and len(row.get("snapshot_jpeg", b"") or b"") > 0,
        "has_original": row.get("original_jpeg") is not None and len(row.get("original_jpeg", b"") or b"") > 0,
    }


@app.get("/api/alarms")
async def list_alarms(
    data_source: Optional[str] = Query(None),
    detection_type: Optional[str] = Query(None),
    danger_level: Optional[str] = Query(None),
    processed_status: Optional[str] = Query(None),
    species: Optional[str] = Query(None),
    camera_name: Optional[str] = Query(None),
    start_time: Optional[str] = Query(None),
    end_time: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    if not alarm_db:
        return {"total": 0, "items": []}
    filters = {}
    if data_source: filters["data_source"] = data_source
    if detection_type: filters["detection_type"] = detection_type
    if danger_level: filters["danger_level"] = danger_level
    if processed_status: filters["processed_status"] = processed_status
    if species: filters["species"] = species
    if camera_name: filters["camera_name"] = camera_name
    if start_time: filters["start_time"] = start_time
    if end_time: filters["end_time"] = end_time
    if search: filters["search"] = search
    total, rows = alarm_db.query(filters, limit=limit, offset=offset)
    return {"total": total, "items": [_alarm_row_to_dict(r) for r in rows]}


@app.get("/api/alarms/statistics")
async def alarm_statistics():
    if not alarm_db:
        return {"total": 0, "unprocessed": 0}
    return alarm_db.get_statistics()


@app.get("/api/alarms/{alarm_id}")
async def get_alarm(alarm_id: int):
    if not alarm_db:
        raise HTTPException(status_code=503, detail="Alarm DB not available")
    row = alarm_db.get_by_id(alarm_id)
    if not row:
        raise HTTPException(status_code=404, detail="Alarm not found")
    return _alarm_row_to_dict(row)


@app.put("/api/alarms/{alarm_id}/process")
async def process_alarm(alarm_id: int, req: AlarmProcessRequest):
    if not alarm_db:
        raise HTTPException(status_code=503, detail="Alarm DB not available")
    action_map = {"confirm": "confirmed", "false_positive": "false_positive", "reset": "unprocessed"}
    status = action_map.get(req.action)
    if not status:
        raise HTTPException(status_code=400, detail=f"Invalid action: {req.action}")
    if not alarm_db.process(alarm_id, status, handler=req.handler, opinion=req.opinion):
        raise HTTPException(status_code=404, detail="Alarm not found")
    return {"ok": True, "status": status}


@app.post("/api/alarms/batch")
async def batch_alarms(req: AlarmBatchRequest):
    if not alarm_db:
        raise HTTPException(status_code=503, detail="Alarm DB not available")
    if not req.ids:
        raise HTTPException(status_code=400, detail="No IDs provided")
    if req.action == "delete":
        n = alarm_db.batch_delete(req.ids)
        return {"ok": True, "deleted": n}
    elif req.action == "process":
        action_map = {"confirmed": "confirmed", "false_positive": "false_positive", "reset": "unprocessed"}
        status = action_map.get(req.status, "confirmed")
        n = alarm_db.batch_process(req.ids, status, handler=req.handler, opinion=req.opinion)
        return {"ok": True, "processed": n}
    else:
        raise HTTPException(status_code=400, detail=f"Invalid action: {req.action}")


@app.get("/api/alarms/{alarm_id}/snapshot")
async def alarm_snapshot(alarm_id: int):
    if not alarm_db:
        raise HTTPException(status_code=503, detail="Alarm DB not available")
    row = alarm_db.get_by_id(alarm_id)
    if not row or not row.get("snapshot_jpeg"):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return Response(content=row["snapshot_jpeg"], media_type="image/jpeg")


@app.get("/api/alarms/{alarm_id}/original")
async def alarm_original(alarm_id: int):
    if not alarm_db:
        raise HTTPException(status_code=503, detail="Alarm DB not available")
    row = alarm_db.get_by_id(alarm_id)
    if not row or not row.get("original_jpeg"):
        raise HTTPException(status_code=404, detail="Original image not found")
    return Response(content=row["original_jpeg"], media_type="image/jpeg")


# ---- Detections ----

@app.get("/api/detections")
async def list_detections(
    species: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    global _detection_history
    result = _detection_history
    if species:
        result = [d for d in result if d["species"] == species]
    total = len(result)
    page = list(reversed(result))[offset:offset + limit]
    items = []
    for d in page:
        entry = dict(d)
        entry["has_snapshot"] = entry["id"] in _detection_snapshots
        items.append(entry)
    return {"total": total, "items": items}


@app.get("/api/detections/{detection_id}/snapshot")
async def detection_snapshot(detection_id: int):
    global _detection_snapshots
    jpeg = _detection_snapshots.get(detection_id)
    if not jpeg:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return Response(content=jpeg, media_type="image/jpeg")


# ---- Statistics ----

@app.get("/api/statistics")
async def get_statistics(range: str = Query("realtime")):
    """Aggregated stats by species for the given time range."""
    global _detection_history
    species_map: dict[str, dict] = {}
    for d in _detection_history:
        s = d["species"]
        if s not in species_map:
            species_map[s] = {"species": s, "count": 0, "total_confidence": 0.0, "total_length": 0.0, "length_count": 0}
        species_map[s]["count"] += 1
        species_map[s]["total_confidence"] += d["confidence"]
        if d["length_cm"] > 0:
            species_map[s]["total_length"] += d["length_cm"]
            species_map[s]["length_count"] += 1

    result = []
    for s, agg in species_map.items():
        entry = {
            "species": s,
            "count": agg["count"],
            "avg_confidence": round(agg["total_confidence"] / agg["count"], 3) if agg["count"] else 0,
        }
        if agg["length_count"] > 0:
            entry["avg_length_cm"] = round(agg["total_length"] / agg["length_count"], 1)
        else:
            entry["avg_length_cm"] = 0.0
        result.append(entry)
    result.sort(key=lambda x: x["count"], reverse=True)
    return result


# ---- System Stats ----

@app.get("/api/system/stats")
async def system_stats():
    if not system_monitor:
        return {
            "cpu_percent": 0, "gpu_percent": 0, "gpu_temp": 0,
            "memory_percent": 0, "memory_used_gb": 0, "memory_total_gb": 0,
            "disk_used_gb": 0, "disk_total_gb": 0,
            "gpu_memory_used_gb": 0, "gpu_memory_total_gb": 0,
            "cpu_history": [], "gpu_history": [], "memory_history": [],
        }
    return system_monitor.snapshot()


@app.get("/api/system/storage")
async def system_storage():
    """Return detailed storage info for alarm DB and disk usage."""
    if not alarm_db:
        return {"error": "Alarm DB not initialized"}
    return alarm_db.get_disk_usage()


@app.post("/api/system/cleanup")
async def system_cleanup(keep_days: int = 0, keep_count: int = 0):
    """Trigger cleanup in background. Returns immediately.
    Use GET /api/system/cleanup/status to track progress."""
    if not alarm_db:
        raise HTTPException(500, "Alarm DB not initialized")
    if keep_days <= 0 and keep_count <= 0:
        raise HTTPException(400, "Must specify keep_days or keep_count")
    result = alarm_db.start_cleanup_async(keep_days=keep_days, keep_count=keep_count)
    if "error" in result:
        raise HTTPException(409, result["error"])
    return result


@app.get("/api/system/cleanup/status")
async def cleanup_status():
    """Get current cleanup operation status."""
    if not alarm_db:
        return {"running": False, "progress": 0, "phase": "idle"}
    return alarm_db.get_cleanup_status()


@app.post("/api/system/compact")
async def system_compact():
    """Rebuild the alarm database to reclaim disk space.
    Only works when record count is < 10000."""
    if not alarm_db:
        raise HTTPException(500, "Alarm DB not initialized")
    result = alarm_db.rebuild_compact()
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


# ---- Algorithm Config ----

@app.get("/api/algorithm/config")
async def get_algorithm_config():
    """Return current algorithm/model configuration."""
    if not app_config:
        raise HTTPException(500, "Config not loaded")
    mc = app_config.model
    ic = app_config.inference
    return {
        "model": {
            "engine_path": mc.engine_path,
            "input_width": mc.input_width,
            "input_height": mc.input_height,
            "confidence_threshold": mc.confidence_threshold,
            "nms_iou_threshold": mc.nms_iou_threshold,
            "pixel_per_cm": mc.pixel_per_cm,
            "track_high_thresh": mc.track_high_thresh,
            "track_low_thresh": mc.track_low_thresh,
            "track_max_time_lost": mc.track_max_time_lost,
            "species_names": mc.species_names,
        },
        "inference": {
            "fp16": ic.fp16,
            "max_batch_size": ic.max_batch_size,
        },
    }


class AlgorithmConfigUpdate(BaseModel):
    confidence_threshold: Optional[float] = None
    nms_iou_threshold: Optional[float] = None
    pixel_per_cm: Optional[float] = None
    track_high_thresh: Optional[float] = None
    track_low_thresh: Optional[float] = None
    track_max_time_lost: Optional[int] = None


@app.put("/api/algorithm/config")
async def update_algorithm_config(body: AlgorithmConfigUpdate):
    """Update algorithm inference parameters. Writes to config.yaml and updates runtime."""
    if not app_config:
        raise HTTPException(500, "Config not loaded")
    updates = {}
    mc = app_config.model
    for field in ["confidence_threshold", "nms_iou_threshold", "pixel_per_cm",
                   "track_high_thresh", "track_low_thresh", "track_max_time_lost"]:
        val = getattr(body, field, None)
        if val is not None:
            setattr(mc, field, val)
            updates[field] = val
    # Persist to config.yaml
    try:
        _save_config(app_config)
    except Exception as e:
        logger.warning(f"Failed to save config.yaml: {e}")
    return {"updated": updates, "restart_required": False}


def _save_config(cfg):
    """Write AppConfig back to config.yaml."""
    data = {
        "camera": {
            "stream_url": cfg.camera.stream_url,
            "width": cfg.camera.width,
            "height": cfg.camera.height,
            "fps": cfg.camera.fps,
            "reconnect_initial_delay": cfg.camera.reconnect_initial_delay,
            "reconnect_max_delay": cfg.camera.reconnect_max_delay,
            "max_consecutive_failures": cfg.camera.max_consecutive_failures,
        },
        "model": {
            "engine_path": cfg.model.engine_path,
            "input_width": cfg.model.input_width,
            "input_height": cfg.model.input_height,
            "confidence_threshold": cfg.model.confidence_threshold,
            "nms_iou_threshold": cfg.model.nms_iou_threshold,
            "pixel_per_cm": cfg.model.pixel_per_cm,
            "track_high_thresh": cfg.model.track_high_thresh,
            "track_low_thresh": cfg.model.track_low_thresh,
            "track_max_time_lost": cfg.model.track_max_time_lost,
            "species_names": cfg.model.species_names,
        },
        "inference": {
            "fp16": cfg.inference.fp16,
            "max_batch_size": cfg.inference.max_batch_size,
        },
        "web": {
            "host": cfg.web.host,
            "port": cfg.web.port,
            "jpeg_quality": cfg.web.jpeg_quality,
            "max_websocket_connections": cfg.web.max_websocket_connections,
        },
        "storage": {
            "enabled": cfg.storage.enabled,
            "save_detection_screenshots": cfg.storage.save_detection_screenshots,
            "screenshot_dir": cfg.storage.screenshot_dir,
            "recording_enabled": cfg.storage.recording_enabled,
            "recording_dir": cfg.storage.recording_dir,
            "max_storage_gb": cfg.storage.max_storage_gb,
            "retention_days": cfg.storage.retention_days,
        },
        "logging": {
            "level": cfg.logging.level,
            "file": cfg.logging.file,
            "max_file_size_mb": cfg.logging.max_file_size_mb,
            "backup_count": cfg.logging.backup_count,
        },
    }
    with open(CONFIG_PATH, "w") as f:
        yaml.safe_dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


# ---- Data Sources ----

import threading as _threading

DATA_SOURCES_JSON = "data/data_sources.json"
_data_source_lock = _threading.Lock()


def _load_data_sources() -> list[dict]:
    if not os.path.exists(DATA_SOURCES_JSON):
        return []
    try:
        with open(DATA_SOURCES_JSON, "r") as f:
            return json.load(f)
    except Exception:
        return []


def _save_data_sources(items: list[dict]):
    os.makedirs("data", exist_ok=True)
    with _data_source_lock:
        with open(DATA_SOURCES_JSON, "w") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)


def _next_ds_id(items: list[dict]) -> str:
    max_n = 0
    for item in items:
        try:
            n = int(item["id"].split("-")[-1])
            if n > max_n:
                max_n = n
        except Exception:
            pass
    return f"ds-{max_n + 1:04d}"


def _stream_url_from_ds(ds: dict) -> str:
    """Build a stream URL from a DataSource dict."""
    # Direct stream URL (camera RTSP, stream HLS, etc.)
    if ds.get("streamUrl"):
        return ds["streamUrl"]
    # Camera: construct RTSP URL from ip/port/credentials
    if ds.get("type") == "camera" and ds.get("ip"):
        proto = ds.get("protocol", "rtsp")
        auth = ""
        if ds.get("username") and ds.get("password"):
            auth = f"{ds['username']}:{ds['password']}@"
        port = ds.get("port", 554)
        channel = ds.get("mainStream") or "streaming/channels/1"
        return f"{proto}://{auth}{ds['ip']}:{port}/{channel}"
    # Video file: use local file path
    if ds.get("type") == "video" and ds.get("fileName"):
        import os
        path = ds["fileName"]
        if os.path.isfile(path):
            return path
        # Try relative to project root
        root_rel = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), path)
        if os.path.isfile(root_rel):
            return root_rel
        # Try in data directory
        data_rel = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", path)
        if os.path.isfile(data_rel):
            return data_rel
    return ""


# Pydantic models for DataSource
class DataSourceCreate(BaseModel):
    name: str = ""
    type: str = "camera"
    protocol: str = "rtsp"
    ip: str = ""
    port: int = 554
    username: str = ""
    password: str = ""
    streamUrl: str = ""
    brand: str = ""
    channel: str = ""
    codec: str = "h264"
    sipId: str = ""
    sipDomain: str = ""
    sipPort: int = 5060
    sipPassword: str = ""
    fileName: str = ""
    fileSize: int = 0
    algorithmId: str = ""
    algorithmName: str = ""
    detectFrequency: int = 5
    mainStream: str = ""
    subStream: str = ""
    enabled: bool = True
    status: str = "idle"
    onlineStatus: str = "unknown"
    inferenceParams: Optional[dict] = None


class DataSourceBatchRequest(BaseModel):
    action: str = "enable"  # enable | disable
    ids: list[str]


@app.get("/api/data-sources")
async def list_data_sources():
    """List all data sources."""
    return _load_data_sources()


@app.get("/api/data-sources/{ds_id}")
async def get_data_source(ds_id: str):
    """Get a single data source by ID."""
    items = _load_data_sources()
    for ds in items:
        if ds["id"] == ds_id:
            return ds
    raise HTTPException(status_code=404, detail="Data source not found")


def _recount_algorithm_bindings():
    """Update bindCount for all algorithms based on enabled data source references."""
    ds_items = _load_data_sources()
    algo_items = _load_algorithms()

    # Count references per algorithm (only enabled data sources)
    counts: dict[str, int] = {}
    for ds in ds_items:
        if not ds.get("enabled", False):
            continue
        aid = ds.get("algorithmId", "")
        if aid:
            counts[aid] = counts.get(aid, 0) + 1

    changed = False
    for algo in algo_items:
        new_count = counts.get(algo["id"], 0)
        if algo.get("bindCount", 0) != new_count:
            algo["bindCount"] = new_count
            changed = True

    if changed:
        _save_algorithms(algo_items)


@app.post("/api/data-sources")
async def create_data_source(req: DataSourceCreate):
    """Create a new data source."""
    items = _load_data_sources()
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
    ds = req.model_dump()
    ds["id"] = _next_ds_id(items)
    ds["status"] = "idle"
    ds["onlineStatus"] = "unknown"
    ds["channels"] = []
    ds["uploadProgress"] = 0
    ds["createdAt"] = now
    ds["updatedAt"] = now
    items.append(ds)
    _save_data_sources(items)
    _recount_algorithm_bindings()
    return ds


@app.put("/api/data-sources/{ds_id}")
async def update_data_source(ds_id: str, req: DataSourceCreate):
    """Update a data source."""
    items = _load_data_sources()
    found = None
    for ds in items:
        if ds["id"] == ds_id:
            found = ds
            break
    if found is None:
        raise HTTPException(status_code=404, detail="Data source not found")

    updates = req.model_dump(exclude_unset=True)
    for k, v in updates.items():
        found[k] = v
    found["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
    _save_data_sources(items)
    _recount_algorithm_bindings()
    return found


@app.delete("/api/data-sources/{ds_id}")
async def delete_data_source(ds_id: str):
    """Delete a data source."""
    items = _load_data_sources()
    for i, ds in enumerate(items):
        if ds["id"] == ds_id:
            items.pop(i)
            _save_data_sources(items)
            _recount_algorithm_bindings()
            return {"ok": True}
    raise HTTPException(status_code=404, detail="Data source not found")


@app.post("/api/data-sources/{ds_id}/test")
async def test_data_source(ds_id: str):
    """Test stream connectivity using OpenCV VideoCapture."""
    items = _load_data_sources()
    ds = None
    for d in items:
        if d["id"] == ds_id:
            ds = d
            break
    if ds is None:
        raise HTTPException(status_code=404, detail="Data source not found")

    url = _stream_url_from_ds(ds)
    if not url:
        return {"success": False, "message": "无法构建流地址，请填写 IP/端口 或 流地址", "details": ""}

    logger.info(f"Testing stream: {url}")
    try:
        cap = cv2.VideoCapture(url)
        time.sleep(0.5)
        if not cap.isOpened():
            cap.release()
            return {"success": False, "message": "无法打开流地址", "details": f"URL: {url}"}

        ret, frame = cap.read()
        if ret and frame is not None:
            h, w = frame.shape[:2]
            cap.release()
            return {"success": True, "message": f"连接成功，分辨率 {w}x{h}", "details": f"URL: {url}"}
        else:
            cap.release()
            return {"success": False, "message": "流已打开但无法读取帧数据", "details": f"URL: {url}"}
    except Exception as e:
        return {"success": False, "message": f"连接测试异常: {str(e)[:100]}", "details": f"URL: {url}"}


@app.post("/api/data-sources/{ds_id}/start")
async def start_data_source(ds_id: str):
    """Start capture for a camera/stream data source."""
    items = _load_data_sources()
    ds = None
    for d in items:
        if d["id"] == ds_id:
            ds = d
            break
    if ds is None:
        raise HTTPException(status_code=404, detail="Data source not found")
    if ds["type"] not in ("camera", "stream", "video"):
        raise HTTPException(status_code=400, detail="Only camera/stream/video types can be started")

    url = _stream_url_from_ds(ds)
    if not url:
        raise HTTPException(status_code=400, detail="No stream URL configured")

    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")

    # Avoid double-add: check if already running.
    # For video file sources, allow duplicate URLs (different ds_id = different captures).
    # For cameras/streams, deduplicate by name OR URL (same physical device).
    all_cams = camera_manager.list_all()
    existing_cam = None
    for c in all_cams:
        cd = camera_manager.to_dict(c)
        if cd.get("name") == ds["name"]:
            existing_cam = c
            break
        if ds["type"] != "video" and cd.get("rtsp_url") == url:
            existing_cam = c
            break

    if existing_cam and existing_cam.status == "running":
        ds["enabled"] = True
        ds["status"] = "running"
        ds["onlineStatus"] = "online"
        ds["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
        _save_data_sources(items)
        _recount_algorithm_bindings()
        return {"ok": True, "camera_id": existing_cam.id, "message": "数据源已在运行"}

    if existing_cam:
        camera_manager.start(existing_cam.id)
        cam_id = existing_cam.id
    else:
        cam = camera_manager.add(
            name=ds["name"],
            rtsp_url=url,
            codec=ds.get("codec", "h264"),
            ai_strategy="track",
            detect_interval=ds.get("detectFrequency", 5),
        )
        camera_manager.start(cam.id)
        cam_id = cam.id

    ds["enabled"] = True
    ds["status"] = "running"
    ds["onlineStatus"] = "online"
    ds["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
    _save_data_sources(items)
    _recount_algorithm_bindings()

    return {"ok": True, "camera_id": cam_id, "message": "数据源已启动"}


@app.post("/api/data-sources/{ds_id}/stop")
async def stop_data_source(ds_id: str):
    """Stop capture for a data source."""
    if not camera_manager:
        raise HTTPException(status_code=503, detail="Camera manager not available")

    items = _load_data_sources()
    ds = None
    for d in items:
        if d["id"] == ds_id:
            ds = d
            break
    if ds is None:
        raise HTTPException(status_code=404, detail="Data source not found")

    # Find internal camera ID by name/session
    all_cams = camera_manager.list_all()
    stopped = False
    for cam in all_cams:
        cam_dict = camera_manager.to_dict(cam)
        if cam_dict.get("name") == ds["name"] or cam_dict.get("rtsp_url") == _stream_url_from_ds(ds):
            camera_manager.stop(cam.id)
            stopped = True
            break

    if not stopped:
        raise HTTPException(status_code=404, detail="No active camera found for this data source")

    ds["enabled"] = False
    ds["status"] = "idle"
    ds["onlineStatus"] = "offline"
    ds["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
    _save_data_sources(items)
    _recount_algorithm_bindings()

    return {"ok": True, "message": "数据源已停止"}


@app.post("/api/data-sources/batch")
async def batch_data_sources(req: DataSourceBatchRequest):
    """Batch enable or disable data sources."""
    items = _load_data_sources()
    updated = 0
    for ds in items:
        if ds["id"] in req.ids:
            if req.action == "enable":
                ds["enabled"] = True
                ds["onlineStatus"] = "online"
                ds["status"] = "running"
            elif req.action == "disable":
                ds["enabled"] = False
                ds["onlineStatus"] = "offline"
                ds["status"] = "idle"
            ds["updatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
            updated += 1
    _save_data_sources(items)
    return {"ok": True, "updated": updated}


# ---- Algorithm Repository ----

ALGORITHMS_JSON = os.path.join(WEIGHT_DIR, "algorithms.json")
MODEL_EXTENSIONS = {'.pt', '.onnx', '.engine', '.rknn', '.bin', '.weights'}


def _load_algorithms() -> list[dict]:
    """Load algorithm metadata from JSON file."""
    if not os.path.exists(ALGORITHMS_JSON):
        return []
    try:
        with open(ALGORITHMS_JSON, "r") as f:
            return json.load(f)
    except Exception:
        return []


def _save_algorithms(items: list[dict]):
    """Save algorithm metadata to JSON file."""
    os.makedirs(WEIGHT_DIR, exist_ok=True)
    with open(ALGORITHMS_JSON, "w") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def _is_model_file(name: str) -> bool:
    ext = os.path.splitext(name)[1].lower()
    return ext in MODEL_EXTENSIONS


@app.get("/api/algorithms")
async def list_algorithms():
    """List all imported algorithms."""
    items = _load_algorithms()
    return items


@app.get("/api/algorithms/{algo_id}")
async def get_algorithm(algo_id: str):
    """Get a single algorithm by ID."""
    items = _load_algorithms()
    for a in items:
        if a["id"] == algo_id:
            return a
    raise HTTPException(status_code=404, detail="Algorithm not found")


@app.post("/api/algorithms/validate")
async def validate_algorithm_package(file: UploadFile = File(...)):
    """Validate an uploaded algorithm ZIP package.
    Checks for: model file + config.yaml."""
    if not file.filename or not file.filename.lower().endswith('.zip'):
        raise HTTPException(status_code=400, detail="仅支持 .zip 格式的算法包")

    try:
        contents = await file.read()
        with zipfile.ZipFile(io.BytesIO(contents)) as zf:
            names = zf.namelist()
    except zipfile.BadZipFile:
        return {
            "valid": False,
            "errors": [{"path": "package", "message": "无效的 ZIP 文件", "severity": "error"}],
            "warnings": [],
            "files": [],
        }

    files = []
    errors = []
    warnings = []

    has_model = False
    has_config = False

    for name in names:
        base = os.path.basename(name)
        if not base or base.startswith('__MACOSX') or base.startswith('.'):
            continue
        info = zf.getinfo(name)
        if info.is_dir():
            continue

        if _is_model_file(base):
            has_model = True
            files.append({"name": base, "size": info.file_size, "type": "model", "status": "ok"})
        elif base == "config.yaml":
            has_config = True
            files.append({"name": base, "size": info.file_size, "type": "config", "status": "ok"})
        elif base.lower() == "readme.md":
            files.append({"name": base, "size": info.file_size, "type": "readme", "status": "ok"})
        else:
            files.append({"name": base, "size": info.file_size, "type": "other", "status": "ok"})

    if not has_model:
        errors.append({"path": "model.*", "message": "缺少模型权重文件 (.pt/.onnx/.engine/.rknn/.bin/.weights)", "severity": "error"})
    if not has_config:
        errors.append({"path": "config.yaml", "message": "缺少配置文件 config.yaml", "severity": "error"})

    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings, "files": files}


@app.post("/api/algorithms/import")
async def import_algorithm(
    file: UploadFile = File(...),
    name: str = Form(""),
    displayName: str = Form(""),
    category: str = Form(""),
    description: str = Form(""),
    version: str = Form(""),
    framework: str = Form(""),
    modelFormat: str = Form(""),
    importMode: str = Form("local"),
    serverPath: str = Form(""),
):
    """Import an algorithm from an uploaded ZIP package."""
    if importMode == "local":
        if not file or not file.filename:
            raise HTTPException(status_code=400, detail="请上传算法包文件")
        if not file.filename.lower().endswith('.zip'):
            raise HTTPException(status_code=400, detail="仅支持 .zip 格式的算法包")

        contents = await file.read()
        try:
            with zipfile.ZipFile(io.BytesIO(contents)) as zf:
                names = zf.namelist()
                # Find model file and config.yaml
                model_name = None
                config_name = None
                for nm in names:
                    base = os.path.basename(nm)
                    if not base or base.startswith('__MACOSX') or base.startswith('.'):
                        continue
                    if _is_model_file(base):
                        model_name = nm
                    elif base == "config.yaml":
                        config_name = nm

                if not model_name:
                    raise HTTPException(status_code=400, detail="ZIP 中未找到模型权重文件")
                if not config_name:
                    raise HTTPException(status_code=400, detail="ZIP 中未找到 config.yaml")

                # Extract model to temp dir, then copy to weight/
                with tempfile.TemporaryDirectory() as tmpdir:
                    zf.extractall(tmpdir)
                    model_src = os.path.join(tmpdir, model_name)
                    config_src = os.path.join(tmpdir, config_name)

                    # Parse config.yaml to get labels and params
                    config_data = {}
                    labels = []
                    default_params = {}
                    if os.path.exists(config_src):
                        with open(config_src, "r") as f:
                            config_data = yaml.safe_load(f) or {}
                        model_cfg = config_data.get("model", {})
                        labels = config_data.get("labels", [])
                        default_params = model_cfg.get("defaults", {})
                        # Override form fields with config values if form is empty
                        if not name:
                            name = model_cfg.get("name", "")
                        if not displayName:
                            displayName = model_cfg.get("display_name", "")
                        if not version:
                            version = str(model_cfg.get("version", ""))
                        if not framework:
                            framework = str(model_cfg.get("framework", ""))
                        if not modelFormat:
                            modelFormat = str(model_cfg.get("format", ""))
                        if not category:
                            category = str(model_cfg.get("category", ""))

                    # Copy model to weight/ directory
                    model_ext = os.path.splitext(model_name)[1]
                    dest_name = f"imported_{name.replace('-', '_')}_{version.replace('.', '_')}{model_ext}"
                    dest_path = os.path.join(WEIGHT_DIR, dest_name)
                    shutil.copy2(model_src, dest_path)
                    package_size = os.path.getsize(dest_path)

        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="无效的 ZIP 文件")
    else:
        dest_path = serverPath or ""
        package_size = 0

    # Build algorithm metadata
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.localtime())
    algo_id = f"algo-{uuid.uuid4().hex[:8]}"

    algo = {
        "id": algo_id,
        "name": name or "unknown",
        "displayName": displayName or name or "未命名算法",
        "category": category or "鱼类目标检测",
        "description": description or "",
        "version": version or "1.0.0",
        "framework": framework or "TensorRT",
        "modelFormat": modelFormat or ".engine",
        "outputType": config_data.get("model", {}).get("output_type", "detection") if config_data else "detection",
        "defaultFrequency": 5,
        "defaultParams": default_params if default_params else {"confidence": 0.5, "iou": 0.45},
        "labels": labels,
        "packagePath": dest_path if importMode == "local" else (serverPath or ""),
        "packageSize": package_size,
        "supportedCodec": ["h264", "h265"],
        "status": "active",
        "bindCount": 0,
        "createdAt": now,
        "updatedAt": now,
    }

    # Save to JSON store
    items = _load_algorithms()
    items.append(algo)
    _save_algorithms(items)

    return algo


@app.delete("/api/algorithms/{algo_id}")
async def delete_algorithm(algo_id: str):
    """Delete an algorithm. Does not delete the model file."""
    items = _load_algorithms()
    found = None
    for i, a in enumerate(items):
        if a["id"] == algo_id:
            found = items.pop(i)
            break
    if found is None:
        raise HTTPException(status_code=404, detail="Algorithm not found")
    _save_algorithms(items)
    # Optionally delete model file if it's under weight/ directory
    pkg_path = found.get("packagePath", "")
    if pkg_path.startswith(WEIGHT_DIR) and os.path.isfile(pkg_path):
        try:
            os.remove(pkg_path)
        except OSError:
            pass
    return {"ok": True}


# ---- Weight File Management ----

@app.get("/api/algorithm/weights")
async def list_weights():
    """List weight files in the weight directory."""
    if not os.path.isdir(WEIGHT_DIR):
        return {"weights": [], "active": ""}
    files = []
    active = app_config.model.engine_path if app_config else ""
    for fn in sorted(os.listdir(WEIGHT_DIR)):
        fp = os.path.join(WEIGHT_DIR, fn)
        if os.path.isfile(fp):
            st = os.stat(fp)
            files.append({
                "name": fn,
                "size_mb": round(st.st_size / (1024 * 1024), 1),
                "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
                "active": fp == active,
            })
    return {"weights": files, "active": os.path.basename(active) if active else ""}


@app.post("/api/algorithm/weights/upload")
async def upload_weight(file: UploadFile = File(...)):
    """Upload a new weight file."""
    if not file.filename:
        raise HTTPException(400, "No file provided")
    # Only allow common weight file extensions
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".pt", ".onnx", ".engine", ".pth", ".bin", ".weights"):
        raise HTTPException(400, f"Unsupported file type: {ext}")
    os.makedirs(WEIGHT_DIR, exist_ok=True)
    dest = os.path.join(WEIGHT_DIR, file.filename)
    # If exists, rename old file as backup
    if os.path.exists(dest):
        backup = dest + ".bak"
        os.replace(dest, backup)
    try:
        contents = await file.read()
        with open(dest, "wb") as f:
            f.write(contents)
        size_mb = round(len(contents) / (1024 * 1024), 1)
        return {"uploaded": file.filename, "size_mb": size_mb, "message": "上传成功，请激活后重启服务生效"}
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {e}")


class ActivateWeightRequest(BaseModel):
    name: str


@app.post("/api/algorithm/weights/activate")
async def activate_weight(body: ActivateWeightRequest):
    """Set a weight file as the active model (requires restart).
    Only .engine files become the active TensorRT engine path.
    Other file types (.pt, .onnx, etc.) are stored for reference only."""
    fp = os.path.join(WEIGHT_DIR, body.name)
    if not os.path.isfile(fp):
        raise HTTPException(404, f"Weight file not found: {body.name}")

    ext = os.path.splitext(body.name)[1].lower()
    if app_config:
        if ext == ".engine":
            # Only .engine files can be used as TensorRT engine
            app_config.model.engine_path = fp
            _save_config(app_config)
            return {"active": body.name, "message": "Engine 已激活，重启服务后生效",
                    "type": "engine"}
        else:
            return {"active": body.name, "message": f"权重文件已记录 ({ext})。非 .engine 文件不能作为推理引擎直接使用，请先转换为 TensorRT engine 格式。",
                    "type": "reference"}
    return {"active": body.name, "message": "已记录"}


@app.delete("/api/algorithm/weights/{name}")
async def delete_weight(name: str):
    """Delete a weight file. Cannot delete the currently active weight."""
    fp = os.path.join(WEIGHT_DIR, name)
    if not os.path.isfile(fp):
        raise HTTPException(404, f"Weight file not found: {name}")
    if app_config and fp == app_config.model.engine_path:
        raise HTTPException(400, "不能删除当前正在使用的权重文件，请先激活其他权重")
    os.remove(fp)
    return {"deleted": name}


# ---- Video File Serving ----

_VIDEO_SEARCH_DIRS = [
    "",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ""),
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"),
]

def _resolve_video_path(filename: str) -> str | None:
    """Resolve a video file name to an absolute path, searching known directories."""
    if os.path.isabs(filename) and os.path.isfile(filename):
        return filename
    for base in _VIDEO_SEARCH_DIRS:
        candidate = os.path.join(base, filename)
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
    return None


@app.get("/api/video/{filename:path}")
async def serve_video_file(filename: str):
    """Serve a local video file for HTML5 playback in the frontend.
    FileResponse handles Range requests automatically for seeking."""
    safe_name = os.path.basename(filename)
    file_path = _resolve_video_path(safe_name)
    if not file_path:
        raise HTTPException(status_code=404, detail=f"Video file not found: {safe_name}")
    if not file_path.lower().endswith(('.mp4', '.avi', '.mkv', '.mov', '.flv', '.wmv', '.webm')):
        raise HTTPException(status_code=403, detail="Unsupported file type")

    return FileResponse(file_path, media_type="video/mp4")


# ---- Status ----

@app.get("/api/status")
async def api_status():
    uptime = time.time() - _start_time
    fps = _frame_count / uptime if uptime > 0 else 0
    return {
        "uptime_seconds": round(uptime, 1),
        "fps": round(fps, 2),
        "frames_processed": _frame_count,
        "active_connections": len(manager.active_connections),
        "last_detections": [
            {
                "class_id": d.get("class_id", 0),
                "class_name": d.get("class_name", "fish"),
                "score": d.get("score", 0),
                "bbox": d.get("bbox", []),
                "track_id": d.get("track_id", 0),
                "length_cm": d.get("length_cm", 0),
                "timestamp": time.time(),
            }
            for d in _last_detections[-20:]
        ],
    }


# ---- Static: Vue3 SPA ----

_VUE_DIST = os.path.join(os.path.dirname(__file__), "..", "fish-monitoring-web", "dist")
_HAS_VUE_DIST = os.path.isdir(_VUE_DIST)


@app.get("/{path:path}")
async def spa_fallback(request: Request, path: str):
    """Catch-all: serve Vue3 SPA or legacy viewer."""
    if _HAS_VUE_DIST:
        file_path = os.path.join(_VUE_DIST, path)
        if path and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(_VUE_DIST, "index.html"))
    # Legacy fallback
    if path == "" or path == "index.html":
        try:
            with open("static/index.html") as f:
                return HTMLResponse(content=f.read())
        except Exception:
            pass
    return HTMLResponse(content="Vue3 app not built. Run: cd fish-monitoring-web && npm run build", status_code=404)


# ---- Server entry ----

def _periodic_cleanup(stop_event):
    """Periodically clean old records (runs in background thread)."""
    import time as _time
    import logging
    _logger = logging.getLogger("fish_monitoring.cleanup")
    # Wait 5 min after startup for first cleanup, then every 4 hours
    _time.sleep(300)
    while not stop_event.is_set():
        try:
            if alarm_db:
                deleted = alarm_db.cleanup_old_records(keep_days=30)
                if deleted > 0:
                    _logger.info(f"Auto-cleanup: removed {deleted} old records (>30 days)")
        except Exception:
            pass
        # Sleep 4 hours between cleanup cycles
        for _ in range(4 * 3600):
            if stop_event.is_set():
                break
            _time.sleep(1)


def start_server(web_config, frame_queue, stop_event,
                 cam_mgr=None, alarm_eng=None, sys_mon=None, cfg=None):
    global web_frame_queue, camera_manager, alarm_engine, alarm_db, system_monitor, app_config
    web_frame_queue = frame_queue
    camera_manager = cam_mgr
    alarm_engine = alarm_eng
    system_monitor = sys_mon
    app_config = cfg

    # Initialize persistent alarm DB and wire to alarm engine
    alarm_db = get_alarm_db()
    if alarm_engine:
        alarm_engine.set_alarm_db(alarm_db)

    # Start periodic cleanup thread
    import threading
    cleanup_thread = threading.Thread(
        target=_periodic_cleanup, args=(stop_event,), daemon=True)
    cleanup_thread.start()

    import uvicorn
    uvicorn.run(
        app, host=web_config.host, port=web_config.port,
        log_level="info"
    )
