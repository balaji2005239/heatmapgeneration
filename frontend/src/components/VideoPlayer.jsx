import React, { useState } from "react";
import { getOverlayVideoUrl } from "../services/api";

/**
 * VideoPlayer — displays the heatmap-overlay video for a processed video.
 * Shows a thumbnail-style placeholder if the overlay video is not yet available.
 */
export default function VideoPlayer({ videoId }) {
  const [loadError, setLoadError] = useState(false);

  const videoUrl = getOverlayVideoUrl(videoId);

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-700 flex items-center gap-2">
        <span className="text-lg">🎥</span>
        <h2 className="font-semibold text-slate-200">Heatmap Overlay Video</h2>
      </div>

      <div className="p-4">
        {loadError ? (
          // Fallback: overlay video not generated (heatmap_only mode)
          <div className="flex flex-col items-center justify-center h-48 text-slate-500 bg-slate-700/30 rounded-xl">
            <span className="text-4xl mb-3">🎬</span>
            <p className="text-sm">Overlay video not available</p>
            <p className="text-xs mt-1 text-slate-600">
              Re-process with mode=full to generate it
            </p>
          </div>
        ) : (
          <video
            key={videoUrl}
            controls
            className="w-full rounded-xl bg-black"
            style={{ maxHeight: "320px" }}
            onError={() => setLoadError(true)}
          >
            <source src={videoUrl} type="video/mp4" />
            Your browser does not support HTML5 video.
          </video>
        )}
      </div>
    </div>
  );
}
