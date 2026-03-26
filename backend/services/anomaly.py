"""
anomaly.py — Detect behavioral anomalies from tracking data.

Two detection strategies:
  1. Rule-based (always available):
     - Stationary person: track barely moves for N frames
     - Crowd spike: sudden jump in people count within a short window

  2. ML-based (optional): Isolation Forest on per-person motion features.
     Requires scikit-learn. Falls back to rule-based if not installed.
"""

import math
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

# ── Try loading scikit-learn Isolation Forest ─────────────────────────────────
try:
    from sklearn.ensemble import IsolationForest
    import numpy as np
    SKLEARN_AVAILABLE = True
    logger.info("[Anomaly] scikit-learn available — using Isolation Forest.")
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("[Anomaly] scikit-learn not found — using rule-based detection only.")

# ── Thresholds (tune per use-case) ────────────────────────────────────────────
STATIONARY_FRAMES = 60       # frames with movement < threshold → stationary anomaly
STATIONARY_PIXEL_DIST = 0.02 # normalized distance below which person is "not moving"
CROWD_SPIKE_WINDOW = 10      # frames to check for sudden crowd increase
CROWD_SPIKE_FACTOR = 2.0     # crowd count must increase by this factor


def detect_anomalies(
    detections: list[dict],
    fps: float = 25.0,
    video_id: int = 0,
) -> list[dict]:
    """
    Run all anomaly detection methods and merge results.

    Args:
        detections: all detection records for the video
        fps:        frames per second
        video_id:   for tagging anomaly records

    Returns:
        list of anomaly dicts:
        { video_id, person_id, frame_num, timestamp, anomaly_type, description }
    """
    anomalies = []
    anomalies.extend(_detect_stationary(detections, fps, video_id))
    anomalies.extend(_detect_crowd_spikes(detections, fps, video_id))

    if SKLEARN_AVAILABLE and len(detections) > 50:
        anomalies.extend(_detect_isolation_forest(detections, fps, video_id))

    # Deduplicate by (person_id, anomaly_type) to avoid flooding
    seen = set()
    unique = []
    for a in anomalies:
        key = (a["person_id"], a["anomaly_type"], a["frame_num"] // 30)
        if key not in seen:
            seen.add(key)
            unique.append(a)

    logger.info(f"[Anomaly] Detected {len(unique)} anomalies for video {video_id}.")
    return unique


# ── Rule-based: Stationary detection ─────────────────────────────────────────

def _detect_stationary(detections, fps, video_id) -> list[dict]:
    """
    Flag persons who remain nearly still for STATIONARY_FRAMES consecutive frames.
    """
    by_person: dict[int, list] = defaultdict(list)
    for d in detections:
        by_person[d["person_id"]].append(d)

    results = []

    for pid, records in by_person.items():
        records = sorted(records, key=lambda r: r["frame_num"])
        stationary_streak = 0
        reported_at = -STATIONARY_FRAMES  # avoid duplicate reports

        for i in range(1, len(records)):
            dx = records[i]["x"] - records[i - 1]["x"]
            dy = records[i]["y"] - records[i - 1]["y"]
            dist = math.sqrt(dx * dx + dy * dy)

            if dist < STATIONARY_PIXEL_DIST:
                stationary_streak += 1
            else:
                stationary_streak = 0

            if (stationary_streak >= STATIONARY_FRAMES and
                    records[i]["frame_num"] - reported_at >= STATIONARY_FRAMES):
                reported_at = records[i]["frame_num"]
                ts = records[i].get("timestamp") or records[i]["frame_num"] / fps
                results.append({
                    "video_id": video_id,
                    "person_id": pid,
                    "frame_num": records[i]["frame_num"],
                    "timestamp": round(ts, 2),
                    "anomaly_type": "stationary",
                    "description": (
                        f"Person {pid} has been stationary for "
                        f"{round(stationary_streak / fps, 1)}s "
                        f"at ({records[i]['x']:.2f}, {records[i]['y']:.2f})."
                    ),
                })

    return results


# ── Rule-based: Crowd spike detection ────────────────────────────────────────

def _detect_crowd_spikes(detections, fps, video_id) -> list[dict]:
    """
    Flag frames where the number of people increases sharply over a short window.
    """
    by_frame: dict[int, int] = defaultdict(int)
    frame_timestamps: dict[int, float] = {}

    for d in detections:
        by_frame[d["frame_num"]] += 1
        frame_timestamps[d["frame_num"]] = d.get("timestamp") or d["frame_num"] / fps

    if not by_frame:
        return []

    sorted_frames = sorted(by_frame.keys())
    results = []
    last_reported = -CROWD_SPIKE_WINDOW

    for i in range(len(sorted_frames) - CROWD_SPIKE_WINDOW):
        fn_start = sorted_frames[i]
        fn_end = sorted_frames[i + CROWD_SPIKE_WINDOW]

        count_start = by_frame[fn_start]
        count_end = by_frame[fn_end]

        # Spike: count multiplied by factor within window
        if count_start > 0 and count_end / count_start >= CROWD_SPIKE_FACTOR:
            if fn_end - last_reported >= CROWD_SPIKE_WINDOW:
                last_reported = fn_end
                results.append({
                    "video_id": video_id,
                    "person_id": -1,  # not tied to a specific person
                    "frame_num": fn_end,
                    "timestamp": round(frame_timestamps.get(fn_end, fn_end / fps), 2),
                    "anomaly_type": "crowd_spike",
                    "description": (
                        f"Crowd count jumped from {count_start} to {count_end} "
                        f"within {CROWD_SPIKE_WINDOW} frames."
                    ),
                })

    return results


# ── ML-based: Isolation Forest on motion features ────────────────────────────

def _detect_isolation_forest(detections, fps, video_id) -> list[dict]:
    """
    Use Isolation Forest on per-person features to find outlier behavior.
    Features per person: [avg_speed, path_length, time_in_scene, x_range, y_range]
    """
    by_person: dict[int, list] = defaultdict(list)
    for d in detections:
        by_person[d["person_id"]].append(d)

    person_ids = []
    feature_rows = []

    for pid, records in by_person.items():
        records = sorted(records, key=lambda r: r["frame_num"])
        if len(records) < 5:
            continue

        xs = [r["x"] for r in records]
        ys = [r["y"] for r in records]

        # Total path length (sum of step distances)
        path_len = sum(
            math.sqrt((xs[i] - xs[i - 1]) ** 2 + (ys[i] - ys[i - 1]) ** 2)
            for i in range(1, len(records))
        )
        frames_in_scene = records[-1]["frame_num"] - records[0]["frame_num"] + 1
        time_in_scene = frames_in_scene / fps
        avg_speed = path_len / time_in_scene if time_in_scene > 0 else 0

        person_ids.append(pid)
        feature_rows.append([
            avg_speed,
            path_len,
            time_in_scene,
            max(xs) - min(xs),   # x range
            max(ys) - min(ys),   # y range
        ])

    if len(feature_rows) < 4:
        return []

    X = np.array(feature_rows)
    clf = IsolationForest(contamination=0.15, random_state=42)
    labels = clf.fit_predict(X)  # -1 = outlier, 1 = normal

    results = []
    for idx, label in enumerate(labels):
        if label == -1:
            pid = person_ids[idx]
            records = sorted(by_person[pid], key=lambda r: r["frame_num"])
            fn = records[len(records) // 2]["frame_num"]  # mid-point frame
            ts = fn / fps

            results.append({
                "video_id": video_id,
                "person_id": pid,
                "frame_num": fn,
                "timestamp": round(ts, 2),
                "anomaly_type": "unusual_path",
                "description": (
                    f"Person {pid} shows unusual movement pattern "
                    f"(avg speed={feature_rows[idx][0]:.3f}, "
                    f"path={feature_rows[idx][1]:.3f})."
                ),
            })

    return results
