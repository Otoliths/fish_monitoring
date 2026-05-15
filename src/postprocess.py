"""
YOLO26-segment postprocessing: output parsing and mask generation.
End2end ONNX format: output0 [1, 300, 38] + output1 [1, 32, 160, 160].
  38 = 4(bbox) + 1(score) + 1(class_id) + 32(mask_coeffs)
"""

import cv2
import numpy as np


class PostProcessor:
    def __init__(self, model_config):
        self.conf_thresh = model_config.confidence_threshold
        self.iou_thresh = model_config.nms_iou_threshold
        self.input_size = model_config.input_width
        self.species_names = model_config.species_names
        self.num_classes = len(self.species_names) if self.species_names else 10

    def parse_outputs(self, outputs, original_shape, letterbox_params):
        """
        Parse end2end ONNX outputs into detections with masks.

        output0: [1, 300, 38] — 300 max detections
          columns: x1, y1, x2, y2, score, class_id, mask_coeffs[32]

        Returns: list of {bbox, score, class_id, class_name, mask}
        """
        ratio, dw, dh = letterbox_params
        orig_h, orig_w = original_shape

        det_out = outputs[0]
        proto_out = outputs[1]
        detections = self._parse_end2end(det_out, proto_out)

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            x1 = max(0, (x1 - dw) / ratio)
            y1 = max(0, (y1 - dh) / ratio)
            x2 = min(orig_w, (x2 - dw) / ratio)
            y2 = min(orig_h, (y2 - dh) / ratio)
            det["bbox"] = (int(x1), int(y1), int(x2), int(y2))

            if det.get("mask") is not None:
                det["mask"] = self._crop_and_resize_mask(
                    det["mask"], (orig_h, orig_w), (dw, dh), ratio, self.input_size
                )

        return detections

    def _parse_end2end(self, det_out, proto_out):
        """
        Parse end2end output.
        Format per row: [x1, y1, x2, y2, score, class_id, coeff_0..coeff_31]
        """
        detections = []
        det_out = np.squeeze(det_out, axis=0)  # [300, 38]

        for row in det_out:
            x1, y1, x2, y2, score, class_id = row[:6]
            class_id = int(class_id)
            mask_coeffs = row[6:38]

            if score < self.conf_thresh or class_id < 0:
                continue

            name = self.species_names[class_id] if class_id < len(self.species_names) else f"class_{class_id}"

            mask = self._generate_mask(proto_out, mask_coeffs)

            detections.append({
                "bbox": (float(x1), float(y1), float(x2), float(y2)),
                "score": float(score),
                "class_id": class_id,
                "class_name": name,
                "mask": mask,
            })

        return detections

    def _generate_mask(self, proto_out, coeffs):
        """Generate instance mask from proto [1,32,160,160] * coeffs [32] → 640x640."""
        proto = np.squeeze(proto_out, axis=0)  # [32, 160, 160]
        coeffs = np.array(coeffs, dtype=np.float32).reshape(32, 1, 1)

        mask_proto = np.sum(proto * coeffs, axis=0)  # [160, 160]
        mask_proto = 1 / (1 + np.exp(-mask_proto))    # sigmoid
        mask_input = cv2.resize(mask_proto, (self.input_size, self.input_size),
                                interpolation=cv2.INTER_LINEAR)
        return (mask_input > 0.5).astype(np.uint8) * 255

    def _crop_and_resize_mask(self, mask, target_shape, pad, ratio, input_size):
        """Crop letterbox padding and resize mask to original frame size."""
        orig_h, orig_w = target_shape
        dw, dh = pad[0], pad[1]
        top, left = int(dh), int(dw)

        # Mask is input-sized (640x640). Crop padding and resize to original frame.
        crop_h = input_size - 2 * top
        crop_w = input_size - 2 * left
        if crop_h > 0 and crop_w > 0:
            mask = mask[top:top + crop_h, left:left + crop_w]

        mask = cv2.resize(mask, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)
        return (mask > 127).astype(np.uint8) * 255
