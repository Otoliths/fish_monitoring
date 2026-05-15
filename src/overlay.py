import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLORS = [
    (0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255),
    (255, 255, 0), (255, 0, 255), (0, 128, 255), (255, 128, 0),
    (128, 0, 255), (0, 255, 128), (128, 255, 0), (255, 0, 128),
]

FONT_PATH = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
FONT_SIZE = 20
FONT_CJK = ImageFont.truetype(FONT_PATH, FONT_SIZE)

# Separate font for probability numbers (clean ASCII rendering)
FONT_PROB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", FONT_SIZE)


def _draw_label(img_pil, name, prob_str, xy, color_bgr):
    """Draw label background rectangle, then Chinese name + probability separately."""
    color_rgb = (color_bgr[2], color_bgr[1], color_bgr[0])
    draw = ImageDraw.Draw(img_pil)
    x, y = xy

    # Measure both parts to draw a single background rectangle
    name_bbox = draw.textbbox((x, y), name, font=FONT_CJK)
    prob_bbox = draw.textbbox((name_bbox[2] + 4, y), prob_str, font=FONT_PROB)

    # Combined background
    draw.rectangle(
        [name_bbox[0] - 2, name_bbox[1] - 2, prob_bbox[2] + 2, prob_bbox[3] + 2],
        fill=color_rgb,
    )

    # Draw Chinese name with CJK font
    draw.text((x, y), name, fill=(255, 255, 255), font=FONT_CJK)

    # Draw probability with DejaVu font
    draw.text((name_bbox[2] + 4, y), prob_str, fill=(255, 255, 255), font=FONT_PROB)


def draw_detections(frame, detections, jpeg_quality=85):
    """Draw bounding boxes with Chinese labels. No mask overlay."""
    h, w = frame.shape[:2]

    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        color = COLORS[det.get("class_id", 0) % len(COLORS)]
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

    if detections:
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(frame_rgb)

        for det in detections:
            x1, y1 = det["bbox"][:2]
            name = det.get("class_name", "fish")
            score = float(det.get("score", 0))
            score = max(0.0, min(1.0, score))
            color = COLORS[det.get("class_id", 0) % len(COLORS)]
            prob_str = f"{int(score * 100)}%"
            label_x = max(0, min(x1, w - 1))
            label_y = max(0, y1 - FONT_SIZE - 8)
            _draw_label(img_pil, name, prob_str, (label_x, label_y), color)

        frame = cv2.cvtColor(np.asarray(img_pil), cv2.COLOR_RGB2BGR)

    _, jpeg = cv2.imencode(".jpg", frame,
                           [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality])
    return jpeg.tobytes()


def overlay_loop(det_queue, web_queue, model_config, recorder, logger):
    """Overlay thread: draws boxes + labels, encodes JPEG, pushes to web queue."""
    logger.info("Overlay thread started")
    jpeg_quality = 85

    while True:
        item = det_queue.get()
        if item is None:
            continue
        cam_name, frame, detections = item

        # Encode original frame (no boxes) before drawing
        if detections:
            _, original_jpeg = cv2.imencode(".jpg", frame,
                           [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality])
            original_bytes = original_jpeg.tobytes()
        else:
            original_bytes = b""

        jpeg_bytes = draw_detections(frame, detections, jpeg_quality)

        if recorder and detections:
            recorder.save_screenshot(frame, detections)

        frame_data = {
            "jpeg": jpeg_bytes,
            "detections": detections,
            "original_jpeg": original_bytes,
            "camera_name": cam_name,
        }

        if web_queue.full():
            try:
                web_queue.get_nowait()
            except Exception:
                pass
        web_queue.put(frame_data)
