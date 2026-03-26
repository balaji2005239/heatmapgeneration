"""
heatmap.py — Generate heatmap images and overlay videos from detection data.

Approach:
  1. Accumulate all (x, y) center points into a 2-D density array.
  2. Apply Gaussian blur to smooth the density field.
  3. Normalize and apply a colormap (COLORMAP_JET) for visualization.
  4. Optionally blend the heatmap over the original frame (overlay mode).
"""

import cv2
import numpy as np
import os
import logging

logger = logging.getLogger(__name__)


def generate_heatmap_image(
    detections: list[dict],
    frame_width: int,
    frame_height: int,
    output_path: str,
    blur_sigma: int = 40,
) -> str:
    """
    Create a static heatmap PNG from a list of detection records.

    Args:
        detections:   list of dicts with keys 'x', 'y' (normalized 0-1)
        frame_width:  output image width in pixels
        frame_height: output image height in pixels
        output_path:  file path to save the PNG
        blur_sigma:   Gaussian blur kernel radius (larger = smoother)

    Returns:
        output_path on success
    """
    # Build density accumulation grid
    density = np.zeros((frame_height, frame_width), dtype=np.float32)

    for det in detections:
        # Convert normalized coords → pixel coords
        px = int(det["x"] * frame_width)
        py = int(det["y"] * frame_height)
        # Clamp to image bounds
        px = max(0, min(frame_width - 1, px))
        py = max(0, min(frame_height - 1, py))
        density[py, px] += 1.0

    if density.max() == 0:
        logger.warning("[Heatmap] No detections — generating blank heatmap.")

    # Smooth with Gaussian blur
    density = cv2.GaussianBlur(density, (0, 0), sigmaX=blur_sigma)

    # Normalize to 0-255
    density = _normalize_to_uint8(density)

    # Apply JET colormap (blue=cold, red=hot)
    heatmap_colored = cv2.applyColorMap(density, cv2.COLORMAP_JET)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cv2.imwrite(output_path, heatmap_colored)
    logger.info(f"[Heatmap] Saved heatmap image → {output_path}")
    return output_path


def generate_heatmap_video(
    video_path: str,
    detections: list[dict],
    output_path: str,
    skip: int = 1,
    blur_sigma: int = 35,
    alpha: float = 0.55,
) -> str:
    """
    Render a video with a cumulative heatmap overlay on every frame.

    The heatmap accumulates over time so it gets richer as the video progresses.

    Args:
        video_path:   source video file
        detections:   all detection records for this video (with 'frame_num')
        output_path:  path to save the output MP4
        skip:         process every N-th frame (must match processing skip)
        blur_sigma:   Gaussian blur for heatmap smoothing
        alpha:        heatmap overlay opacity (0=invisible, 1=full)

    Returns:
        output_path on success
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps / skip, (w, h))

    # Index detections by frame number for fast lookup
    frame_det_map: dict[int, list] = {}
    for d in detections:
        frame_det_map.setdefault(d["frame_num"], []).append(d)

    # Cumulative density grid
    density = np.zeros((h, w), dtype=np.float32)
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % skip == 0:
            # Add detections for this frame to the cumulative density
            for det in frame_det_map.get(frame_idx, []):
                px = int(det["x"] * w)
                py = int(det["y"] * h)
                px = max(0, min(w - 1, px))
                py = max(0, min(h - 1, py))
                density[py, px] += 1.0

            # Generate heatmap overlay
            smoothed = cv2.GaussianBlur(density, (0, 0), sigmaX=blur_sigma)
            normalized = _normalize_to_uint8(smoothed)
            heatmap_color = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)

            # Blend heatmap over original frame
            blended = cv2.addWeighted(frame, 1 - alpha, heatmap_color, alpha, 0)
            writer.write(blended)

        frame_idx += 1

    cap.release()
    writer.release()
    logger.info(f"[Heatmap] Saved overlay video → {output_path}")
    return output_path


def _normalize_to_uint8(arr: np.ndarray) -> np.ndarray:
    """Normalize float array to uint8 [0, 255]."""
    mn, mx = arr.min(), arr.max()
    if mx == mn:
        return np.zeros_like(arr, dtype=np.uint8)
    normed = (arr - mn) / (mx - mn)
    return (normed * 255).astype(np.uint8)
