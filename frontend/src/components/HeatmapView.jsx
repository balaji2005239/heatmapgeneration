import React, { useState } from "react";
import { getHeatmapImageUrl } from "../services/api";

/**
 * HeatmapView — displays the static heatmap PNG for a processed video.
 * Shows the JET-colormap heatmap (blue=low activity, red=high activity).
 */
export default function HeatmapView({ videoId }) {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState(false);

  const imageUrl = getHeatmapImageUrl(videoId);

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-700 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">🔥</span>
          <h2 className="font-semibold text-slate-200">Movement Heatmap</h2>
        </div>

        {/* Colorbar legend */}
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <span>Low</span>
          <div
            className="w-20 h-3 rounded-full"
            style={{
              background: "linear-gradient(to right, #00008b, #0000ff, #00ffff, #00ff00, #ffff00, #ff4500, #8b0000)",
            }}
          />
          <span>High</span>
        </div>
      </div>

      <div className="p-4">
        {error ? (
          <div className="flex flex-col items-center justify-center h-48 text-slate-500 bg-slate-700/30 rounded-xl">
            <span className="text-4xl mb-3">🌡️</span>
            <p className="text-sm">Heatmap not available</p>
          </div>
        ) : (
          <div className="relative">
            {/* Loading skeleton */}
            {!loaded && (
              <div className="absolute inset-0 bg-slate-700/50 rounded-xl animate-pulse" />
            )}
            <img
              src={imageUrl}
              alt="Movement heatmap"
              className={`w-full rounded-xl transition-opacity duration-500 ${loaded ? "opacity-100" : "opacity-0"}`}
              style={{ maxHeight: "320px", objectFit: "contain", background: "#0f172a" }}
              onLoad={() => setLoaded(true)}
              onError={() => setError(true)}
            />
          </div>
        )}
      </div>

      <div className="px-5 pb-4 text-xs text-slate-500">
        Colors represent movement density · Brighter red = more activity
      </div>
    </div>
  );
}
