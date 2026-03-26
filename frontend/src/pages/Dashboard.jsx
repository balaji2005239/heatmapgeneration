import React, { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { listVideos, getStatus, getAnalytics, getAnomalies } from "../services/api";
import VideoPlayer from "../components/VideoPlayer";
import HeatmapView from "../components/HeatmapView";
import AnalyticsCharts from "../components/AnalyticsCharts";
import AnomalyList from "../components/AnomalyList";

/**
 * Dashboard page — shows all results for a processed video.
 *
 * URL param :videoId is optional; if not provided, shows a list of
 * all uploaded videos and lets the user pick one.
 */
export default function Dashboard() {
  const { videoId: paramId } = useParams();
  const navigate = useNavigate();

  const [videoId, setVideoId] = useState(paramId ? Number(paramId) : null);
  const [status, setStatus] = useState(null);       // 'uploaded' | 'processing' | 'done' | 'error'
  const [analytics, setAnalytics] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [videos, setVideos] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // ── Load video list (for selector) ─────────────────────────────────────────
  useEffect(() => {
    listVideos()
      .then((data) => setVideos(data.videos || []))
      .catch(() => {}); // silently ignore — list is just a convenience
  }, []);

  // ── Poll status until done ──────────────────────────────────────────────────
  const pollStatus = useCallback(async (id) => {
    try {
      const data = await getStatus(id);
      setStatus(data.status);
      if (data.status === "done") {
        await loadResults(id);
      } else if (data.status === "processing") {
        // Keep polling every 3 seconds
        setTimeout(() => pollStatus(id), 3000);
      }
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const loadResults = async (id) => {
    setLoading(true);
    setError(null);
    try {
      const [analyticsData, anomaliesData] = await Promise.all([
        getAnalytics(id),
        getAnomalies(id),
      ]);
      setAnalytics(analyticsData);
      setAnomalies(anomaliesData.anomalies || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!videoId) return;
    setAnalytics(null);
    setAnomalies([]);
    pollStatus(videoId);
  }, [videoId, pollStatus]);

  // ── Video selector ──────────────────────────────────────────────────────────
  const handleSelectVideo = (id) => {
    setVideoId(id);
    navigate(`/dashboard/${id}`);
  };

  // ── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-white">Analytics Dashboard</h1>
          <p className="text-slate-400 mt-1">Movement intelligence insights</p>
        </div>

        {/* Video selector */}
        {videos.length > 0 && (
          <select
            value={videoId || ""}
            onChange={(e) => e.target.value && handleSelectVideo(Number(e.target.value))}
            className="bg-slate-800 text-slate-200 border border-slate-600 rounded-xl px-4 py-2 text-sm focus:outline-none focus:border-brand-500"
          >
            <option value="">Select a video…</option>
            {videos.map((v) => (
              <option key={v.id} value={v.id}>
                #{v.id} · {v.filename} · {v.status}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* No video selected */}
      {!videoId && (
        <div className="text-center py-24 text-slate-500">
          <div className="text-6xl mb-4">📊</div>
          <p className="text-xl">No video selected</p>
          <p className="text-sm mt-2">Upload a video or select one from the dropdown above.</p>
          <button
            onClick={() => navigate("/")}
            className="mt-6 bg-brand-600 hover:bg-brand-700 text-white px-6 py-2 rounded-lg transition-colors"
          >
            Upload a Video
          </button>
        </div>
      )}

      {/* Processing state */}
      {videoId && (status === "processing" || status === "uploaded") && (
        <div className="flex flex-col items-center py-24 gap-4">
          <svg className="animate-spin w-12 h-12 text-brand-400" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <p className="text-brand-400 text-xl font-medium">Processing video…</p>
          <p className="text-slate-500 text-sm">Detecting people, tracking movement, generating heatmap</p>
        </div>
      )}

      {/* Error state */}
      {error && (
        <div className="bg-red-900/30 border border-red-700 rounded-xl p-4 text-red-400 mb-6">
          {error}
        </div>
      )}

      {/* Results */}
      {videoId && status === "done" && !loading && (
        <div className="space-y-8">

          {/* ── Row 1: Video + Heatmap ── */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <VideoPlayer videoId={videoId} />
            <HeatmapView videoId={videoId} />
          </div>

          {/* ── Row 2: Stats bar ── */}
          {analytics && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard
                icon="👥"
                label="Total People"
                value={analytics.total_people}
              />
              <StatCard
                icon="⏱"
                label="Avg Dwell Time"
                value={`${analytics.avg_dwell}s`}
              />
              <StatCard
                icon="🚨"
                label="Anomalies"
                value={anomalies.length}
                accent={anomalies.length > 0 ? "red" : "green"}
              />
              <StatCard
                icon="🗺"
                label="Zones Analysed"
                value={Object.keys(analytics.zone_data || {}).length}
              />
            </div>
          )}

          {/* ── Row 3: Charts ── */}
          {analytics && <AnalyticsCharts analytics={analytics} />}

          {/* ── Row 4: Anomalies ── */}
          <AnomalyList anomalies={anomalies} />
        </div>
      )}

      {/* Loading overlay */}
      {loading && (
        <div className="text-center py-12 text-slate-500">
          <svg className="animate-spin w-8 h-8 mx-auto mb-3" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          Loading results…
        </div>
      )}
    </div>
  );
}

// ── Small statistic card ──────────────────────────────────────────────────────

function StatCard({ icon, label, value, accent = "brand" }) {
  const accentMap = {
    brand: "text-brand-400",
    green: "text-green-400",
    red: "text-red-400",
  };
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
      <div className="text-2xl mb-2">{icon}</div>
      <div className={`text-2xl font-bold ${accentMap[accent]}`}>{value}</div>
      <div className="text-slate-400 text-sm mt-1">{label}</div>
    </div>
  );
}
