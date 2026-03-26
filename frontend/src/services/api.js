/**
 * api.js — Axios-based API client for the Flask backend.
 *
 * All requests go to /api/* which Vite proxies to http://localhost:5000.
 * Each function returns the response data directly and throws on error.
 */

import axios from "axios";

const client = axios.create({
  baseURL: "/api",
  timeout: 60_000, // 60 s — processing can be slow
});

// ── Request interceptor: log outgoing requests ────────────────────────────────
client.interceptors.request.use((config) => {
  console.debug(`[API] ${config.method?.toUpperCase()} ${config.url}`);
  return config;
});

// ── Response interceptor: unwrap data, normalise errors ──────────────────────
client.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const message =
      err.response?.data?.error ||
      err.response?.data?.message ||
      err.message ||
      "Unknown error";
    return Promise.reject(new Error(message));
  }
);

// ── API functions ─────────────────────────────────────────────────────────────

/**
 * Upload a video file.
 * @param {File} file
 * @param {(pct: number) => void} onProgress
 * @returns {{ video_id, filename, status }}
 */
export async function uploadVideo(file, onProgress) {
  const form = new FormData();
  form.append("file", file);

  return client.post("/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (e) => {
      if (e.total && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    },
  });
}

/**
 * Trigger processing pipeline.
 * @param {{ video_id, skip?, mode? }} params
 * @returns {{ video_id, status }}
 */
export async function processVideo({ video_id, skip = 2, mode = "full" }) {
  return client.post("/process", { video_id, skip, mode });
}

/**
 * Poll processing status.
 * @param {number} videoId
 * @returns {{ video_id, status }}
 */
export async function getStatus(videoId) {
  return client.get(`/status/${videoId}`);
}

/**
 * Get analytics JSON.
 * @param {number} videoId
 * @returns {{ video_id, total_people, avg_dwell, zone_data }}
 */
export async function getAnalytics(videoId) {
  return client.get(`/analytics/${videoId}`);
}

/**
 * Get anomalies JSON.
 * @param {number} videoId
 * @returns {{ video_id, anomalies, count }}
 */
export async function getAnomalies(videoId) {
  return client.get(`/anomalies/${videoId}`);
}

/**
 * Get heatmap image URL (just returns a URL — not a fetch).
 * @param {number} videoId
 * @returns {string}
 */
export function getHeatmapImageUrl(videoId) {
  return `/api/heatmap/${videoId}?type=image`;
}

/**
 * Get overlay video URL.
 * @param {number} videoId
 * @returns {string}
 */
export function getOverlayVideoUrl(videoId) {
  return `/api/heatmap/${videoId}?type=overlay_video`;
}

/**
 * List all uploaded videos.
 * @returns {{ videos, count }}
 */
export async function listVideos() {
  return client.get("/videos");
}
