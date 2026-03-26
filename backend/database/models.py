"""
models.py — Data-access helpers (lightweight ORM-style functions).
All database queries live here to keep routes/services clean.
"""

import json
from .db import get_connection


# ─── Videos ──────────────────────────────────────────────────────────────────

def create_video(filename: str, filepath: str) -> int:
    """Insert a new video record and return its auto-generated id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO videos (filename, filepath) VALUES (?, ?)",
        (filename, filepath),
    )
    conn.commit()
    video_id = cur.lastrowid
    conn.close()
    return video_id


def get_video(video_id: int) -> dict | None:
    """Fetch a single video row as a dict, or None if not found."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_video_status(video_id: int, status: str):
    """Update the processing status of a video."""
    conn = get_connection()
    conn.execute("UPDATE videos SET status = ? WHERE id = ?", (status, video_id))
    conn.commit()
    conn.close()


def list_videos() -> list[dict]:
    """Return all videos ordered by newest first."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM videos ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Detections ──────────────────────────────────────────────────────────────

def insert_detections(detections: list[dict]):
    """
    Bulk-insert detection rows.
    Each dict must have: video_id, frame_num, person_id, x, y, timestamp
    """
    conn = get_connection()
    conn.executemany(
        """INSERT INTO detections (video_id, frame_num, person_id, x, y, timestamp)
           VALUES (:video_id, :frame_num, :person_id, :x, :y, :timestamp)""",
        detections,
    )
    conn.commit()
    conn.close()


def get_detections(video_id: int) -> list[dict]:
    """Return all detections for a video, ordered by frame."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM detections WHERE video_id = ? ORDER BY frame_num",
        (video_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Analytics ───────────────────────────────────────────────────────────────

def upsert_analytics(video_id: int, zone_data: dict, total_people: int, avg_dwell: float):
    """Insert or replace analytics record for a video."""
    conn = get_connection()
    conn.execute(
        """INSERT OR REPLACE INTO analytics (video_id, zone_data, total_people, avg_dwell)
           VALUES (?, ?, ?, ?)""",
        (video_id, json.dumps(zone_data), total_people, avg_dwell),
    )
    conn.commit()
    conn.close()


def get_analytics(video_id: int) -> dict | None:
    """Fetch analytics for a video; deserializes zone_data JSON."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM analytics WHERE video_id = ?", (video_id,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    data = dict(row)
    data["zone_data"] = json.loads(data["zone_data"]) if data["zone_data"] else {}
    return data


# ─── Anomalies ───────────────────────────────────────────────────────────────

def insert_anomalies(anomalies: list[dict]):
    """Bulk-insert anomaly rows."""
    conn = get_connection()
    conn.executemany(
        """INSERT INTO anomalies (video_id, person_id, frame_num, timestamp, anomaly_type, description)
           VALUES (:video_id, :person_id, :frame_num, :timestamp, :anomaly_type, :description)""",
        anomalies,
    )
    conn.commit()
    conn.close()


def get_anomalies(video_id: int) -> list[dict]:
    """Return all anomalies for a video."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM anomalies WHERE video_id = ? ORDER BY frame_num",
        (video_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
