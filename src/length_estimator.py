"""
Fish body length estimation from bounding box.
Converts pixel measurements to centimeters using calibration coefficient.

Formula: L_cm = L_pixel / pixel_per_cm
"""

import numpy as np


class LengthEstimator:
    """Estimate fish body length from detection bounding boxes."""

    def __init__(self, pixel_per_cm=12.0):
        """
        Args:
            pixel_per_cm: Calibration coefficient (default 12 px/cm).
                          Should be obtained by placing a reference object
                          of known size at the camera's focal plane.
        """
        self.pixel_per_cm = float(pixel_per_cm)

    def set_calibration(self, pixel_per_cm):
        """Update calibration coefficient."""
        self.pixel_per_cm = float(pixel_per_cm)

    def estimate(self, bbox):
        """
        Estimate fish length from bounding box.

        Uses the bounding box diagonal as a proxy for fish body length,
        adjusted by an aspect ratio correction factor for elongated fish.

        Args:
            bbox: [x1, y1, x2, y2] in pixels

        Returns:
            length_cm: Estimated length in centimeters
        """
        x1, y1, x2, y2 = map(float, bbox)
        w = x2 - x1
        h = y2 - y1

        # Use the longer dimension as primary length estimate
        # (fish are typically oriented along the longer axis)
        pixel_length = max(w, h)

        # Apply diagonal correction for tilted fish
        # When fish is diagonal in bbox, max(w,h) underestimates length
        aspect = max(w, h) / (min(w, h) + 1e-6)
        if aspect < 2.0:
            # Nearly square bbox -> fish likely diagonal, use diagonal
            pixel_length = np.sqrt(w**2 + h**2)

        length_cm = pixel_length / self.pixel_per_cm
        return round(float(length_cm), 1)

    def estimate_batch(self, detections):
        """
        Estimate lengths for all detections.

        Args:
            detections: list of dicts with "bbox" key

        Returns:
            detections with "length_cm" added
        """
        for det in detections:
            det["length_cm"] = self.estimate(det["bbox"])
        return detections
