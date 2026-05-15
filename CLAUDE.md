# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick Reference

```bash
# Backend (Python FastAPI + TensorRT)
conda activate fish_monitoring
cd /home/nvidia/Documents/fish_monitoring
python run.py                     # Start on 0.0.0.0:8000

# Frontend (Vue 3 + TypeScript)
cd fish-monitoring-web
export PATH="/home/nvidia/node-v20.14.0-linux-arm64/bin:$PATH"
npm run dev                       # Dev server on :5173, proxies /api->:8000
npm run build                     # Production build to dist/

# Full stack after frontend changes
npm run build && cd .. && kill $(ss -tlnp | grep 8000 | grep -oP 'pid=\K\d+'); \
  nohup /home/nvidia/anaconda3/envs/fish_monitoring/bin/python run.py > /tmp/server.log 2>&1 &
```

The backend serves the Vue SPA from `fish-monitoring-web/dist/` at `http://0.0.0.0:8000`. After rebuilding the frontend, restart the Python server to pick up new assets.

## Architecture

### Backend Pipeline (3 queues, bounded)

```
RTSP/HLS Camera -> capture_loop -> raw_frame_queue (maxsize=2)
  -> inference_loop (preprocess -> TrtEngine FP16 -> postprocess -> ByteTracker -> length estimation)
  -> det_frame_queue (maxsize=2)
  -> overlay_loop (bbox/label drawing + JPEG encode)
  -> web_frame_queue (maxsize=5)
  -> broadcast_loop (WebSocket binary frames + SQLite writes)
```

### Camera Lifecycle

**Cameras are NOT auto-started from config.yaml.** The server starts with an empty camera manager. All data sources (cameras, streams, GB28181, video files) are managed through the data-access UI at `/data-access`, which calls:

- `POST /api/data-sources/{id}/start` — calls `camera_manager.add()` + `camera_manager.start()`, begins capture
- `POST /api/data-sources/{id}/stop` — calls `camera_manager.stop()`, stops capture
- `POST /api/data-sources/{id}/test` — real OpenCV `cv2.VideoCapture` connectivity test

Camera data persists in `data/data_sources.json`. The only camera stream that runs is what the user explicitly starts via the UI or API.

### RTSP Capture: GStreamer HW Decode with OpenCV Fallback

`src/camera.py` tries GStreamer HW decode (nvv4l2decoder) first. If the pipeline fails to open, it falls back to OpenCV's ffmpeg backend (software decode). This is critical because some RTSP cameras are incompatible with GStreamer's `rtspsrc` element.

### WebSocket Binary Protocol

4-byte JSON header length (uint32 LE) + JSON (detections metadata) + JPEG bytes.

### TensorRT Engine

`weight/best_fp16.engine` — YOLO instance segmentation, input `[1,3,640,640]` float32 RGB, 10 fish species. Built via `trtexec --onnx=weight/best.onnx --saveEngine=weight/best_fp16.engine --fp16`.

### Frontend State (Pinia)

- `stores/detection.ts` — detections, WebSocket connection, frame info
- `stores/camera.ts` — camera CRUD (legacy, being replaced by dataSource store)
- `stores/dataSource.ts` — unified data source store; `activeSources` computed = enabled camera/stream types
- `stores/system.ts` — CPU/GPU/memory polling
- `stores/app.ts` — sidebar visibility

### API Pattern

Service files (`src/services/`) wrap API calls with `USE_MOCK` toggle for local development. Currently `USE_MOCK = false` — all calls hit real backend endpoints.

### VideoPlayer Display Logic

`VideoPlayer.vue` auto-layouts panels based on `dataSourceStore.activeSources.length`:
- 0 sources: placeholder text "请在数据接入模块启用摄像头或视频流"
- 1 source: single full canvas
- 2 sources: vertical stack (1x2)
- 3-4 sources: 2x2 grid

All panels receive the same WebSocket frame. Panel labels come from data source names in the store.

### Data Access Module (`/data-access`)

Supports 4 data source types: camera (RTSP), stream (HLS/HTTP), GB28181, video file.
- CRUD via `/api/data-sources` endpoints
- "测试连接" button does real OpenCV stream test
- Algorithm binding with custom inference parameter override (confidence, iou, etc.)
- Custom inference params stored in `DataSource.inferenceParams` field

### Algorithm Repository (`/algorithm-repository`)

ZIP-only import: each `.zip` must contain `model.engine` (or other model file) + `config.yaml` (model metadata + species labels).
- `POST /api/algorithms/import` — extracts ZIP, saves model to `weight/`, persists metadata to `weight/algorithms.json`
- `POST /api/algorithms/validate` — validates ZIP structure before import

### Key Files

| File | Role |
|---|---|
| `run.py` | Entry point: creates queues, engine, threads, starts web server |
| `src/engine.py` | TensorRT 10.x inference |
| `src/camera.py` | RTSP/HLS capture: GStreamer HW decode with OpenCV ffmpeg fallback |
| `src/camera_manager.py` | Multi-camera lifecycle (add/start/stop/remove) |
| `src/web_server.py` | FastAPI routes (data-sources, algorithms, alarms, config), WebSocket, MJPEG, system monitor |
| `src/tracker.py` | ByteTrack-style multi-object tracker |
| `src/postprocess.py` | End2end YOLO output parsing (bbox + mask coeffs) |
| `src/overlay.py` | BBox/label drawing + JPEG encode |
| `src/alarm_db.py` | SQLite WAL mode, auto-pruing at 100k records |
| `src/system_monitor.py` | Jetson GPU/CPU/memory polling via psutil + sysfs |
| `config.yaml` | Model/inference/web/storage/logging config (NOT camera sources) |
| `data/data_sources.json` | Data source persistence (cameras, streams, GB28181, video files) |
| `weight/algorithms.json` | Algorithm metadata persistence |
| `fish-monitoring-web/src/App.vue` | Shell layout + sidebar nav + WebSocket init |
| `fish-monitoring-web/src/views/Dashboard.vue` | Main monitoring dashboard |
| `fish-monitoring-web/src/components/VideoPlayer.vue` | Auto-layout video panels from activeSources |
| `fish-monitoring-web/src/views/data-access/index.vue` | Data source management (4 types, test connection, inference params) |
| `fish-monitoring-web/src/views/algorithm-repository/` | Algorithm warehouse with ZIP import dialog |

### Species Color Mapping

`fish-monitoring-web/src/utils/speciesColors.ts` — shared color map for 10 species used across all components.

### Frontend Module Architecture

- `src/types/` — TypeScript interfaces (`data-source.ts`, `algorithm.ts`)
- `src/mock/` — mock data for local development
- `src/services/` — API wrappers with mock/real toggle
- `src/stores/` — Pinia stores
- `src/composables/` — Vue composables (useWebSocket)

Removed from navigation (files kept on disk): Cameras.vue, Replay.vue, Algorithm.vue.

## Conda Environment

Located at `/home/nvidia/anaconda3/envs/fish_monitoring/`. Python 3.10. TensorRT, CUDA bindings, and psutil are installed in the env but not listed in `requirements.txt`.

## Hardware

NVIDIA Jetson (Linux 5.15.148-tegra). GStreamer HW decode via nvv4l2decoder for H.264 RTSP streams. Falls back to OpenCV ffmpeg software decode when GStreamer pipeline fails (some cameras are incompatible with rtspsrc).
