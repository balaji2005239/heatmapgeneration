"""
tracker.py — Multi-person tracking across frames.

Attempts to use deep_sort_realtime (pip install deep-sort-realtime).
Falls back to a simple centroid-based IoU tracker if not available.
"""

import logging
import math

logger = logging.getLogger(__name__)

# ── Try loading DeepSORT ──────────────────────────────────────────────────────
try:
    from deep_sort_realtime.deepsort_tracker import DeepSort
    _deepsort = DeepSort(max_age=30, n_init=3, nn_budget=100)
    DEEPSORT_AVAILABLE = True
    logger.info("[Tracker] DeepSORT loaded successfully.")
except Exception as e:
    DEEPSORT_AVAILABLE = False
    logger.warning(f"[Tracker] DeepSORT not available ({e}). Using centroid tracker.")


def update_tracks(frame, detections: list[dict]) -> list[dict]:
    """
    Update tracker with new detections for the current frame.

    Args:
        frame:      BGR numpy array
        detections: list from detector.detect_people()

    Returns:
        list of track dicts:
            { "track_id": int,
              "bbox":     [x1, y1, x2, y2],
              "cx": float,   # center x (pixel)
              "cy": float }  # center y (pixel)
    """
    if DEEPSORT_AVAILABLE:
        return _deepsort_update(frame, detections)
    else:
        return _centroid_update(detections)


# ── DeepSORT wrapper ──────────────────────────────────────────────────────────

def _deepsort_update(frame, detections: list[dict]) -> list[dict]:
    """Convert our detection format → DeepSORT format → back."""
    # DeepSORT expects: [[x1, y1, w, h], confidence, "person"]
    ds_input = []
    for d in detections:
        x1, y1, x2, y2 = d["bbox"]
        w = x2 - x1
        h = y2 - y1
        ds_input.append(([x1, y1, w, h], d["confidence"], "person"))

    tracks = _deepsort.update_tracks(ds_input, frame=frame)

    results = []
    for t in tracks:
        if not t.is_confirmed():
            continue
        x1, y1, x2, y2 = map(int, t.to_ltrb())
        results.append({
            "track_id": int(t.track_id),
            "bbox": [x1, y1, x2, y2],
            "cx": (x1 + x2) / 2,
            "cy": (y1 + y2) / 2,
        })
    return results


# ── Centroid tracker (fallback) ───────────────────────────────────────────────

class _CentroidTracker:
    """
    Minimal IoU-based centroid tracker.
    Assigns stable IDs to detections across frames using IoU matching.
    """

    def __init__(self, max_lost: int = 20):
        self.next_id = 1
        self.tracks: dict[int, dict] = {}   # track_id → {bbox, lost_count}
        self.max_lost = max_lost

    def update(self, detections: list[dict]) -> list[dict]:
        """Match detections to existing tracks; create/remove as needed."""
        if not detections:
            # Age out all tracks
            for tid in list(self.tracks.keys()):
                self.tracks[tid]["lost"] += 1
                if self.tracks[tid]["lost"] > self.max_lost:
                    del self.tracks[tid]
            return []

        # Build cost matrix (1 - IoU)
        track_ids = list(self.tracks.keys())
        matched_tracks = set()
        matched_dets = set()

        if track_ids:
            for di, det in enumerate(detections):
                best_iou = 0.2  # minimum IoU to consider a match
                best_tid = None
                for tid in track_ids:
                    if tid in matched_tracks:
                        continue
                    iou = _iou(det["bbox"], self.tracks[tid]["bbox"])
                    if iou > best_iou:
                        best_iou = iou
                        best_tid = tid

                if best_tid is not None:
                    self.tracks[best_tid]["bbox"] = det["bbox"]
                    self.tracks[best_tid]["lost"] = 0
                    matched_tracks.add(best_tid)
                    matched_dets.add(di)

        # Unmatched detections → new tracks
        for di, det in enumerate(detections):
            if di not in matched_dets:
                self.tracks[self.next_id] = {"bbox": det["bbox"], "lost": 0}
                self.next_id += 1

        # Age out unmatched existing tracks
        for tid in list(self.tracks.keys()):
            if tid not in matched_tracks:
                self.tracks[tid]["lost"] += 1
                if self.tracks[tid]["lost"] > self.max_lost:
                    del self.tracks[tid]

        # Build output
        results = []
        for tid, t in self.tracks.items():
            if t["lost"] == 0:
                x1, y1, x2, y2 = t["bbox"]
                results.append({
                    "track_id": tid,
                    "bbox": [x1, y1, x2, y2],
                    "cx": (x1 + x2) / 2,
                    "cy": (y1 + y2) / 2,
                })
        return results


def _iou(a: list, b: list) -> float:
    """Compute Intersection-over-Union of two bounding boxes [x1,y1,x2,y2]."""
    ix1 = max(a[0], b[0])
    iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2])
    iy2 = min(a[3], b[3])

    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0

    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter)


# Singleton fallback tracker instance
_centroid_tracker = _CentroidTracker()


def _centroid_update(detections: list[dict]) -> list[dict]:
    return _centroid_tracker.update(detections)


def reset_tracker():
    """Reset tracker state between videos."""
    global _centroid_tracker, _deepsort
    _centroid_tracker = _CentroidTracker()
    if DEEPSORT_AVAILABLE:
        _deepsort = DeepSort(max_age=30, n_init=3, nn_budget=100)
