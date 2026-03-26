"""
analytics.py — Zone-based analytics: visit counts, dwell time, movement density.

The frame is divided into a configurable grid (default 3x3 = 9 zones).
For each person track we compute:
  - which zone they were in each frame
  - how many consecutive frames they spent there (dwell time)
  - total unique visitors per zone
"""

import math
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

# Default grid: 3 columns × 3 rows = 9 zones
DEFAULT_GRID_COLS = 3
DEFAULT_GRID_ROWS = 3


def compute_analytics(
    detections: list[dict],
    fps: float = 25.0,
    grid_cols: int = DEFAULT_GRID_COLS,
    grid_rows: int = DEFAULT_GRID_ROWS,
) -> dict:
    """
    Compute all analytics from raw detection records.

    Args:
        detections: list of dicts with keys:
                    video_id, frame_num, person_id, x, y, timestamp
        fps:        frames per second of source video
        grid_cols:  number of horizontal zones
        grid_rows:  number of vertical zones

    Returns:
        dict with:
          total_people    — unique person IDs seen
          avg_dwell       — average dwell time per person in seconds
          zone_data       — {zone_label: {visits, dwell_seconds, density}}
          person_paths    — {person_id: [{x,y,frame_num}]}
          timeline        — [{frame_num, count}] people per frame
    """
    if not detections:
        return _empty_analytics()

    # ── Group detections by person and by frame ───────────────────────────────
    by_person: dict[int, list] = defaultdict(list)
    by_frame: dict[int, list] = defaultdict(list)

    for d in detections:
        by_person[d["person_id"]].append(d)
        by_frame[d["frame_num"]].append(d)

    total_people = len(by_person)

    # ── Zone assignment ───────────────────────────────────────────────────────
    zone_visits: dict[str, set] = defaultdict(set)        # zone → set of person_ids
    zone_dwell_frames: dict[str, int] = defaultdict(int)  # zone → total frames spent

    for person_id, records in by_person.items():
        # Track consecutive frames in the same zone for dwell computation
        prev_zone = None
        streak = 0

        for rec in sorted(records, key=lambda r: r["frame_num"]):
            zone = _get_zone(rec["x"], rec["y"], grid_cols, grid_rows)
            zone_visits[zone].add(person_id)

            if zone == prev_zone:
                streak += 1
            else:
                # Apply the streak to the previous zone
                if prev_zone is not None:
                    zone_dwell_frames[prev_zone] += streak
                streak = 1
                prev_zone = zone

        # Flush last streak
        if prev_zone:
            zone_dwell_frames[prev_zone] += streak

    # ── Build zone_data dict ──────────────────────────────────────────────────
    all_zones = _all_zone_labels(grid_cols, grid_rows)
    zone_data = {}
    total_dwell_frames = 0

    for zone in all_zones:
        visits = len(zone_visits.get(zone, set()))
        dwell_f = zone_dwell_frames.get(zone, 0)
        dwell_s = round(dwell_f / fps, 2)
        total_dwell_frames += dwell_f

        # Density = dwell frames as a fraction of all dwell frames (normalized)
        zone_data[zone] = {
            "visits": visits,
            "dwell_seconds": dwell_s,
            "density": 0.0,  # filled in below after totals
        }

    # Normalize density values to [0, 1]
    max_dwell = max((v["dwell_seconds"] for v in zone_data.values()), default=1) or 1
    for zone in zone_data:
        zone_data[zone]["density"] = round(zone_data[zone]["dwell_seconds"] / max_dwell, 3)

    # ── Average dwell per person ──────────────────────────────────────────────
    avg_dwell = round((total_dwell_frames / fps) / total_people, 2) if total_people else 0.0

    # ── Timeline: people count per frame ─────────────────────────────────────
    timeline = [
        {"frame_num": fn, "count": len(dets)}
        for fn, dets in sorted(by_frame.items())
    ]

    # ── Person paths (for frontend trajectory rendering) ─────────────────────
    person_paths = {
        pid: [{"x": round(r["x"], 4), "y": round(r["y"], 4), "frame_num": r["frame_num"]}
              for r in sorted(recs, key=lambda r: r["frame_num"])]
        for pid, recs in by_person.items()
    }

    return {
        "total_people": total_people,
        "avg_dwell": avg_dwell,
        "zone_data": zone_data,
        "person_paths": person_paths,
        "timeline": timeline,
    }


def _get_zone(x: float, y: float, cols: int, rows: int) -> str:
    """
    Map normalized (x, y) coords to a zone label like "R1C2".
    x and y are 0-1 normalized values.
    """
    col = min(int(x * cols), cols - 1)
    row = min(int(y * rows), rows - 1)
    return f"R{row + 1}C{col + 1}"


def _all_zone_labels(cols: int, rows: int) -> list[str]:
    """Generate all zone labels in row-major order."""
    return [f"R{r + 1}C{c + 1}" for r in range(rows) for c in range(cols)]


def _empty_analytics() -> dict:
    return {
        "total_people": 0,
        "avg_dwell": 0.0,
        "zone_data": {},
        "person_paths": {},
        "timeline": [],
    }
