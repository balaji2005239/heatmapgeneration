"""
video_routes.py — All REST API endpoints for the AI Movement Intelligence Platform.

Endpoints:
  POST   /api/upload               Upload a video file
  POST   /api/process              Run full processing pipeline
  GET    /api/heatmap/<video_id>   Return heatmap image or overlay video
  GET    /api/analytics/<video_id> Return JSON analytics
  GET    /api/anomalies/<video_id> Return JSON anomaly list
  GET    /api/videos               List all uploaded videos
  GET    /api/status/<video_id>    Check processing status
"""

import os
import cv2
import logging
import threading
from flask import Blueprint, request, jsonify, send_file, current_app
from werkzeug.utils import secure_filename

from database.models import (
    create_video, get_video, update_video_status, list_videos,
    insert_detections, get_detections,
    upsert_analytics, get_analytics,
    insert_anomalies, get_anomalies,
)
from services.detector import detect_people
from services.tracker import update_tracks, reset_tracker
from services.heatmap import generate_heatmap_image, generate_heatmap_video
from services.analytics import compute_analytics
from services.anomaly import detect_anomalies

logger = logging.getLogger(__name__)
bp = Blueprint("video", __name__, url_prefix="/api")

# Allowed video file extensions
ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── POST /api/upload ──────────────────────────────────────────────────────────

@bp.route("/upload", methods=["POST"])
def upload_video():
    """
    Accept a multipart/form-data video upload.
    Returns: { video_id, filename, status }
    """
    if "file" not in request.files:
        return jsonify({"error": "No file field in request"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"Unsupported file type. Allowed: {ALLOWED_EXTENSIONS}"}), 400

    filename = secure_filename(file.filename)
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)

    filepath = os.path.join(upload_dir, filename)

    # Avoid overwriting: append (1), (2)… if file exists
    counter = 1
    base, ext = os.path.splitext(filepath)
    while os.path.exists(filepath):
        filepath = f"{base}({counter}){ext}"
        counter += 1

    file.save(filepath)
    video_id = create_video(filename=os.path.basename(filepath), filepath=filepath)

    logger.info(f"[Upload] Saved {filepath} as video_id={video_id}")
    return jsonify({"video_id": video_id, "filename": os.path.basename(filepath), "status": "uploaded"}), 201


# ── POST /api/process ─────────────────────────────────────────────────────────

@bp.route("/process", methods=["POST"])
def process_video():
    """
    Kick off the full processing pipeline (runs in a background thread).

    Body (JSON):
      {
        "video_id": 1,
        "skip":     2,     # process every N frames (default 2, higher = faster)
        "mode":     "full" # "full" | "heatmap_only"
      }

    Returns immediately with { video_id, status: "processing" }.
    Poll /api/status/<video_id> to check completion.
    """
    data = request.get_json(force=True) or {}
    video_id = data.get("video_id")
    skip = max(1, int(data.get("skip", 2)))
    mode = data.get("mode", "full")

    if not video_id:
        return jsonify({"error": "video_id is required"}), 400

    video = get_video(video_id)
    if not video:
        return jsonify({"error": "Video not found"}), 404

    if video["status"] == "processing":
        return jsonify({"error": "Video is already being processed"}), 409

    # Launch processing in background thread so API returns immediately
    update_video_status(video_id, "processing")
    thread = threading.Thread(
        target=_run_pipeline,
        args=(video_id, video["filepath"], skip, mode, current_app._get_current_object()),
        daemon=True,
    )
    thread.start()

    return jsonify({"video_id": video_id, "status": "processing"}), 202


def _run_pipeline(video_id: int, video_path: str, skip: int, mode: str, app):
    """Background worker: detection → tracking → DB → heatmap → analytics → anomalies."""
    with app.app_context():
        try:
            logger.info(f"[Pipeline] Starting for video_id={video_id}, skip={skip}")
            reset_tracker()  # fresh tracker for each video

            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise RuntimeError(f"Cannot open video file: {video_path}")

            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

            logger.info(f"[Pipeline] {width}x{height} @ {fps:.1f}fps, {total_frames} frames")

            all_detections = []
            frame_idx = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_idx % skip == 0:
                    timestamp = frame_idx / fps

                    # 1. Detect people
                    raw_dets = detect_people(frame)

                    # 2. Track across frames
                    tracks = update_tracks(frame, raw_dets)

                    # 3. Build detection records
                    for t in tracks:
                        cx_norm = t["cx"] / width
                        cy_norm = t["cy"] / height
                        all_detections.append({
                            "video_id":  video_id,
                            "frame_num": frame_idx,
                            "person_id": t["track_id"],
                            "x":         round(cx_norm, 4),
                            "y":         round(cy_norm, 4),
                            "timestamp": round(timestamp, 3),
                        })

                frame_idx += 1
                if frame_idx % 100 == 0:
                    logger.debug(f"[Pipeline] Processed frame {frame_idx}/{total_frames}")

            cap.release()

            # 4. Store detections in database
            if all_detections:
                insert_detections(all_detections)
            logger.info(f"[Pipeline] Stored {len(all_detections)} detections.")

            # 5. Generate heatmap image
            output_dir = app.config["OUTPUT_FOLDER"]
            heatmap_img_path = os.path.join(output_dir, f"{video_id}_heatmap.png")
            generate_heatmap_image(all_detections, width, height, heatmap_img_path)

            # 6. Generate overlay video (skip for heatmap_only mode to save time)
            if mode == "full":
                overlay_path = os.path.join(output_dir, f"{video_id}_overlay.mp4")
                generate_heatmap_video(video_path, all_detections, overlay_path, skip=skip)

            # 7. Compute analytics
            analytics = compute_analytics(all_detections, fps=fps)
            upsert_analytics(
                video_id,
                analytics["zone_data"],
                analytics["total_people"],
                analytics["avg_dwell"],
            )

            # 8. Detect anomalies
            anomalies = detect_anomalies(all_detections, fps=fps, video_id=video_id)
            if anomalies:
                insert_anomalies(anomalies)

            update_video_status(video_id, "done")
            logger.info(f"[Pipeline] video_id={video_id} processing complete.")

        except Exception as e:
            logger.exception(f"[Pipeline] Error for video_id={video_id}: {e}")
            update_video_status(video_id, "error")


# ── GET /api/status/<video_id> ────────────────────────────────────────────────

@bp.route("/status/<int:video_id>", methods=["GET"])
def get_status(video_id: int):
    """Return current processing status of a video."""
    video = get_video(video_id)
    if not video:
        return jsonify({"error": "Video not found"}), 404
    return jsonify({"video_id": video_id, "status": video["status"]}), 200


# ── GET /api/heatmap/<video_id> ───────────────────────────────────────────────

@bp.route("/heatmap/<int:video_id>", methods=["GET"])
def get_heatmap(video_id: int):
    """
    Return heatmap media for a video.
    Query param: ?type=image (default) | overlay_video
    """
    video = get_video(video_id)
    if not video:
        return jsonify({"error": "Video not found"}), 404
    if video["status"] != "done":
        return jsonify({"error": f"Video not ready (status: {video['status']})"}), 202

    output_dir = current_app.config["OUTPUT_FOLDER"]
    media_type = request.args.get("type", "image")

    if media_type == "overlay_video":
        path = os.path.join(output_dir, f"{video_id}_overlay.mp4")
        if not os.path.exists(path):
            return jsonify({"error": "Overlay video not found (was mode=heatmap_only?)"}), 404
        return send_file(path, mimetype="video/mp4")
    else:
        path = os.path.join(output_dir, f"{video_id}_heatmap.png")
        if not os.path.exists(path):
            return jsonify({"error": "Heatmap image not found"}), 404
        return send_file(path, mimetype="image/png")


# ── GET /api/analytics/<video_id> ────────────────────────────────────────────

@bp.route("/analytics/<int:video_id>", methods=["GET"])
def get_analytics_endpoint(video_id: int):
    """
    Return JSON analytics for a processed video.
    Includes zone visit counts, dwell times, and density.
    """
    video = get_video(video_id)
    if not video:
        return jsonify({"error": "Video not found"}), 404
    if video["status"] not in ("done", "processing"):
        return jsonify({"error": f"Video not ready (status: {video['status']})"}), 202

    analytics = get_analytics(video_id)
    if not analytics:
        # Compute on-the-fly if DB record missing (e.g. after restart)
        detections = get_detections(video_id)
        if not detections:
            return jsonify({"error": "No detections found for this video"}), 404
        result = compute_analytics(detections)
        return jsonify(result), 200

    return jsonify({
        "video_id": video_id,
        "total_people": analytics["total_people"],
        "avg_dwell": analytics["avg_dwell"],
        "zone_data": analytics["zone_data"],
    }), 200


# ── GET /api/anomalies/<video_id> ─────────────────────────────────────────────

@bp.route("/anomalies/<int:video_id>", methods=["GET"])
def get_anomalies_endpoint(video_id: int):
    """Return list of detected anomalies for a video."""
    video = get_video(video_id)
    if not video:
        return jsonify({"error": "Video not found"}), 404

    anomalies = get_anomalies(video_id)
    return jsonify({"video_id": video_id, "anomalies": anomalies, "count": len(anomalies)}), 200


# ── GET /api/videos ───────────────────────────────────────────────────────────

@bp.route("/videos", methods=["GET"])
def list_all_videos():
    """Return all uploaded videos with their metadata."""
    videos = list_videos()
    return jsonify({"videos": videos, "count": len(videos)}), 200
