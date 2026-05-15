import cv2
import numpy as np


def letterbox(img, new_shape=(640, 640), color=(114, 114, 114), stride=32):
    """Resize and pad image preserving aspect ratio."""
    h, w = img.shape[:2]
    r = min(new_shape[0] / h, new_shape[1] / w)
    new_unpad = (int(round(w * r)), int(round(h * r)))
    dw = new_shape[1] - new_unpad[0]
    dh = new_shape[0] - new_unpad[1]
    dw /= 2
    dh /= 2

    if (w, h) != new_unpad:
        img = cv2.resize(img, new_unpad, interpolation=cv2.INTER_LINEAR)

    top = int(round(dh - 0.1))
    bottom = int(round(dh + 0.1))
    left = int(round(dw - 0.1))
    right = int(round(dw + 0.1))
    img = cv2.copyMakeBorder(img, top, bottom, left, right,
                             cv2.BORDER_CONSTANT, value=color)
    return img, (r, dw, dh)


def preprocess(frame, input_size=640):
    """
    YOLOv6-segment preprocessing:
    1. Letterbox resize
    2. BGR -> RGB
    3. Normalize to [0, 1]
    4. HWC -> CHW
    5. Add batch dimension
    Returns: (input_tensor, (ratio, dw, dh), original_shape)
    """
    img, (ratio, dw, dh) = letterbox(frame, (input_size, input_size), stride=32)
    img = img[:, :, ::-1]  # BGR to RGB
    img = img.astype(np.float32) / 255.0
    img = np.transpose(img, (2, 0, 1))  # HWC to CHW
    img = np.expand_dims(img, axis=0)    # (1, 3, 640, 640)
    return np.ascontiguousarray(img), (ratio, dw, dh), frame.shape[:2]
