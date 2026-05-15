"""
ByteTrack-style multi-object tracker. Lightweight numpy implementation.
"""

import numpy as np


def _bbox_iou(box1, box2):
    """Compute IoU between two boxes [x1, y1, x2, y2]."""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
    area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0


def _iou_matrix(bboxes1, bboxes2):
    """Compute IoU matrix between two sets of boxes."""
    if len(bboxes1) == 0 or len(bboxes2) == 0:
        return np.zeros((len(bboxes1), len(bboxes2)))
    ious = np.zeros((len(bboxes1), len(bboxes2)))
    for i, b1 in enumerate(bboxes1):
        for j, b2 in enumerate(bboxes2):
            ious[i, j] = _bbox_iou(b1, b2)
    return ious


def _greedy_assignment(cost_matrix, threshold=0.3):
    """Greedy matching based on cost (higher = better for IoU)."""
    if cost_matrix.size == 0:
        return [], list(range(cost_matrix.shape[0])), list(range(cost_matrix.shape[1]))

    matches = []
    unmatched_a = list(range(cost_matrix.shape[0]))
    unmatched_b = list(range(cost_matrix.shape[1]))
    cost = cost_matrix.copy()

    for _ in range(min(cost_matrix.shape[0], cost_matrix.shape[1])):
        if cost.size == 0:
            break
        i, j = np.unravel_index(cost.argmax(), cost.shape)
        if cost[i, j] < threshold:
            break
        matches.append((unmatched_a[i], unmatched_b[j]))
        cost = np.delete(cost, i, axis=0)
        cost = np.delete(cost, j, axis=1)
        del unmatched_a[i]
        del unmatched_b[j]

    return matches, unmatched_a, unmatched_b


class KalmanBoxTracker:
    """Simple Kalman filter tracking a bounding box in [x1, y1, x2, y2] format."""

    count = 0

    def __init__(self, bbox, score, class_id, class_name):
        x1, y1, x2, y2 = map(float, bbox)
        self.state = np.array([x1, y1, x2 - x1, y2 - y1], dtype=np.float64)
        self.covariance = np.eye(4) * 10.0
        self.velocity = np.zeros(4)
        self._id = KalmanBoxTracker.count
        KalmanBoxTracker.count += 1
        self.score = score
        self.class_id = class_id
        self.class_name = class_name
        self.hits = 1
        self.age = 0
        self.time_since_update = 0
        self.length_cm = 0.0

    @property
    def track_id(self):
        return self._id

    @property
    def bbox(self):
        x, y, w, h = self.state
        return [int(x), int(y), int(x + w), int(y + h)]

    def predict(self):
        """Predict next state using velocity model."""
        self.state = self.state + self.velocity
        # Slow down velocity (damping)
        self.velocity = self.velocity * 0.8
        self.age += 1
        self.time_since_update += 1

    def update(self, bbox, score, class_id, class_name):
        """Kalman update with new measurement."""
        x1, y1, x2, y2 = map(float, bbox)
        measurement = np.array([x1, y1, x2 - x1, y2 - y1])

        # Process noise (Q) and measurement noise (R)
        Q = np.eye(4) * 0.1
        R = np.eye(4) * 1.0

        # Prediction covariance
        P_pred = self.covariance + Q

        # Kalman gain
        K = P_pred @ np.linalg.inv(P_pred + R)

        # State update
        innovation = measurement - self.state
        self.state = self.state + K @ innovation

        # Velocity update
        self.velocity = 0.7 * self.velocity + 0.3 * innovation

        # Covariance update
        self.covariance = (np.eye(4) - K) @ P_pred

        self.score = score
        self.class_id = class_id
        self.class_name = class_name
        self.hits += 1
        self.time_since_update = 0


class ByteTracker:
    """ByteTrack-style multi-object tracker."""

    def __init__(self, track_high_thresh=0.5, track_low_thresh=0.1,
                 match_thresh=0.3, max_time_lost=30):
        self.track_high_thresh = track_high_thresh
        self.track_low_thresh = track_low_thresh
        self.match_thresh = match_thresh
        self.max_time_lost = max_time_lost
        self.tracked: list[KalmanBoxTracker] = []
        self.lost: list[KalmanBoxTracker] = []
        self.frame_id = 0

    def update(self, detections):
        """
        Update tracker with new detections.

        Args:
            detections: list of dicts with keys: bbox, score, class_id, class_name

        Returns:
            list of dicts with track_id added
        """
        self.frame_id += 1

        # Predict all existing tracks
        for track in self.tracked + self.lost:
            track.predict()

        # Separate high and low score detections
        high_dets = [d for d in detections if d["score"] >= self.track_high_thresh]
        low_dets = [d for d in detections if self.track_low_thresh <= d["score"] < self.track_high_thresh]

        # Step 1: Match high-score detections with all tracks
        all_tracks = self.tracked + self.lost
        if high_dets and all_tracks:
            iou = _iou_matrix([t.bbox for t in all_tracks],
                              [d["bbox"] for d in high_dets])
            matches, unmatched_t, unmatched_d = _greedy_assignment(iou, self.match_thresh)

            for ti, di in matches:
                track = all_tracks[ti]
                det = high_dets[di]
                track.update(det["bbox"], det["score"], det.get("class_id", 0),
                            det.get("class_name", "fish"))
                if track.time_since_update == 0:
                    if track in self.lost:
                        self.lost.remove(track)
                        self.tracked.append(track)

            matched_t_indices = {ti for ti, _ in matches}
            unmatched_high_dets = [high_dets[di] for di in unmatched_d]
        else:
            matched_t_indices = set()
            unmatched_high_dets = high_dets

        # Step 2: Match low-score detections with remaining unmatched tracks
        unmatched_tracks = [t for i, t in enumerate(all_tracks) if i not in matched_t_indices and t in self.tracked]
        if low_dets and unmatched_tracks:
            iou2 = _iou_matrix([t.bbox for t in unmatched_tracks],
                               [d["bbox"] for d in low_dets])
            matches2, _, _ = _greedy_assignment(iou2, self.match_thresh)

            for ti, di in matches2:
                track = unmatched_tracks[ti]
                det = low_dets[di]
                track.update(det["bbox"], det["score"], det.get("class_id", 0),
                            det.get("class_name", "fish"))

        # Step 3: Create new tracks for remaining unmatched high-score detections
        for det in unmatched_high_dets:
            new_track = KalmanBoxTracker(det["bbox"], det["score"],
                                        det.get("class_id", 0),
                                        det.get("class_name", "fish"))
            self.tracked.append(new_track)

        # Step 4: Move lost tracks
        for track in self.tracked[:]:
            if track.time_since_update > 1:
                self.tracked.remove(track)
                self.lost.append(track)

        # Step 5: Remove tracks lost for too long
        for track in self.lost[:]:
            if track.time_since_update > self.max_time_lost:
                self.lost.remove(track)

        # Return active tracked detections with track_id
        results = []
        for track in self.tracked:
            if track.time_since_update == 0:
                results.append({
                    "bbox": track.bbox,
                    "score": track.score,
                    "class_id": track.class_id,
                    "class_name": track.class_name,
                    "track_id": track.track_id,
                    "hits": track.hits,
                    "age": track.age,
                })

        return results

    def reset(self):
        self.tracked.clear()
        self.lost.clear()
        KalmanBoxTracker.count = 0
