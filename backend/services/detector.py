"""
detector.py — Person detection using YOLOv8.

Falls back to synthetic dummy detections if ultralytics is not installed
or the model weights cannot be downloaded (useful for local dev without GPU).
"""

import random
import math
import logging

logger = logging.getLogger(__name__)

# ── Try loading YOLOv8 ────────────────────────────────────────────────────────
try:
    from ultralytics import YOLO
    _model = YOLO("yolov8n.pt")  # nano model — fast, ~6 MB download
    YOLO_AVAILABLE = True
    logger.info("[Detector] YOLOv8 loaded successfully.")
except Exception as e:
    YOLO_AVAILABLE = False
    logger.warning(f"[Detector] YOLOv8 not available ({e}). Using dummy detections.")


def detect_people(frame, conf_threshold: float = 0.4) -> list[dict]:
    """
    Detect people in a single BGR frame.

    Returns a list of dicts:
        { "bbox": [x1, y1, x2, y2],   # pixel coords
          "confidence": float,
          "class": "person" }
    """
    if YOLO_AVAILABLE:
        return _yolo_detect(frame, conf_threshold)
    else:
        return _dummy_detect(frame)


def _yolo_detect(frame, conf_threshold: float) -> list[dict]:
    """Run YOLOv8 inference; filter to person class (class id = 0)."""
    results = _model(frame, verbose=False)[0]
    detections = []

    for box in results.boxes:
        cls_id = int(box.cls[0])
        conf = float(box.conf[0])

        # class 0 = person in COCO
        if cls_id == 0 and conf >= conf_threshold:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            detections.append({
                "bbox": [x1, y1, x2, y2],
                "confidence": round(conf, 3),
                "class": "person",
            })

    return detections


def _dummy_detect(frame) -> list[dict]:
    """
    Generate realistic-looking dummy detections for testing without YOLO.
    Simulates 1-4 people moving in a sinusoidal pattern based on the frame array hash.
    """
    h, w = frame.shape[:2]

    # Use a simple hash of frame content to get pseudo-random but stable count
    seed = int(frame[h // 2, w // 2, 0]) + int(frame[h // 4, w // 4, 1])
    rng = random.Random(seed)

    n_people = rng.randint(1, 4)
    detections = []

    for i in range(n_people):
        # Place people at spread-out positions
        cx = int(w * (0.2 + 0.15 * i + rng.uniform(-0.05, 0.05)))
        cy = int(h * (0.3 + rng.uniform(0.1, 0.5)))
        bw = int(w * 0.06)   # typical person bounding box ~6% of frame width
        bh = int(h * 0.25)   # ~25% of frame height

        x1 = max(0, cx - bw // 2)
        y1 = max(0, cy - bh // 2)
        x2 = min(w - 1, cx + bw // 2)
        y2 = min(h - 1, cy + bh // 2)

        detections.append({
            "bbox": [x1, y1, x2, y2],
            "confidence": round(rng.uniform(0.55, 0.95), 3),
            "class": "person",
        })

    return detections
