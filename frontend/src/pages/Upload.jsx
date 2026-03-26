import React, { useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { uploadVideo, processVideo } from "../services/api";

/**
 * Upload page — drag-and-drop or click-to-select video upload,
 * followed by kicking off the processing pipeline.
 */
export default function Upload() {
  const [file, setFile] = useState(null);
  const [uploadPct, setUploadPct] = useState(0);
  const [phase, setPhase] = useState("idle"); // idle | uploading | processing | done | error
  const [error, setError] = useState(null);
  const [videoId, setVideoId] = useState(null);
  const [dragOver, setDragOver] = useState(false);

  // Processing options
  const [skip, setSkip] = useState(2);
  const [mode, setMode] = useState("full");

  const inputRef = useRef(null);
  const navigate = useNavigate();

  // ── File selection ──────────────────────────────────────────────────────────

  const handleFileSelect = (selectedFile) => {
    if (!selectedFile) return;
    const validTypes = ["video/mp4", "video/avi", "video/quicktime", "video/x-matroska", "video/webm"];
    if (!validTypes.includes(selectedFile.type) && !selectedFile.name.match(/\.(mp4|avi|mov|mkv|webm)$/i)) {
      setError("Please select a valid video file (MP4, AVI, MOV, MKV, or WebM).");
      return;
    }
    setError(null);
    setFile(selectedFile);
    setPhase("idle");
    setUploadPct(0);
  };

  // ── Drag & drop handlers ────────────────────────────────────────────────────

  const onDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files[0];
    handleFileSelect(dropped);
  }, []);

  const onDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  // ── Upload + Process ────────────────────────────────────────────────────────

  const handleSubmit = async () => {
    if (!file) return;
    setError(null);

    try {
      // Step 1: Upload
      setPhase("uploading");
      const uploaded = await uploadVideo(file, setUploadPct);
      const id = uploaded.video_id;
      setVideoId(id);

      // Step 2: Trigger processing
      setPhase("processing");
      await processVideo({ video_id: id, skip, mode });

      setPhase("done");
    } catch (err) {
      setError(err.message);
      setPhase("error");
    }
  };

  // ── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-2">Upload Video</h1>
      <p className="text-slate-400 mb-8">
        Upload a video to generate heatmaps, track people, and analyze movement patterns.
      </p>

      {/* Drop zone */}
      <div
        className={`relative border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-colors ${
          dragOver
            ? "border-brand-500 bg-brand-900/20"
            : file
            ? "border-green-500 bg-green-900/10"
            : "border-slate-600 hover:border-slate-500 bg-slate-800/50"
        }`}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={() => setDragOver(false)}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept="video/mp4,video/avi,video/quicktime,.mov,.mkv,.webm"
          className="hidden"
          onChange={(e) => handleFileSelect(e.target.files[0])}
        />

        {file ? (
          <div>
            <div className="text-4xl mb-3">🎬</div>
            <p className="text-green-400 font-semibold text-lg">{file.name}</p>
            <p className="text-slate-500 text-sm mt-1">
              {(file.size / 1024 / 1024).toFixed(1)} MB · Click to change
            </p>
          </div>
        ) : (
          <div>
            <div className="text-5xl mb-4">📁</div>
            <p className="text-slate-300 text-lg font-medium">
              Drop your video here, or click to browse
            </p>
            <p className="text-slate-500 text-sm mt-2">MP4, AVI, MOV, MKV, WebM · up to 500 MB</p>
          </div>
        )}
      </div>

      {/* Processing options */}
      {file && phase === "idle" && (
        <div className="mt-6 bg-slate-800 rounded-xl p-5 border border-slate-700">
          <h3 className="text-slate-200 font-semibold mb-4">Processing Options</h3>
          <div className="grid grid-cols-2 gap-4">
            {/* Frame skip */}
            <div>
              <label className="block text-sm text-slate-400 mb-2">
                Frame Skip
                <span className="ml-2 text-slate-500 font-normal">(higher = faster)</span>
              </label>
              <select
                value={skip}
                onChange={(e) => setSkip(Number(e.target.value))}
                className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 border border-slate-600 focus:outline-none focus:border-brand-500"
              >
                <option value={1}>Every frame (slowest, best quality)</option>
                <option value={2}>Every 2nd frame (recommended)</option>
                <option value={4}>Every 4th frame (fast)</option>
                <option value={8}>Every 8th frame (fastest)</option>
              </select>
            </div>

            {/* Mode */}
            <div>
              <label className="block text-sm text-slate-400 mb-2">Output Mode</label>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                className="w-full bg-slate-700 text-white rounded-lg px-3 py-2 border border-slate-600 focus:outline-none focus:border-brand-500"
              >
                <option value="full">Full (heatmap + overlay video)</option>
                <option value="heatmap_only">Heatmap only (faster)</option>
              </select>
            </div>
          </div>
        </div>
      )}

      {/* Error message */}
      {error && (
        <div className="mt-4 bg-red-900/30 border border-red-700 rounded-xl p-4 text-red-400">
          {error}
        </div>
      )}

      {/* Upload progress */}
      {phase === "uploading" && (
        <div className="mt-6">
          <div className="flex justify-between text-sm text-slate-400 mb-2">
            <span>Uploading…</span>
            <span>{uploadPct}%</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-2">
            <div
              className="bg-brand-500 h-2 rounded-full transition-all duration-300"
              style={{ width: `${uploadPct}%` }}
            />
          </div>
        </div>
      )}

      {/* Processing state */}
      {phase === "processing" && (
        <div className="mt-6 flex items-center gap-3 text-brand-400 bg-brand-900/20 border border-brand-700 rounded-xl p-4">
          <svg className="animate-spin w-5 h-5" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
          </svg>
          <span>Processing started — detection, tracking, and heatmap generation in progress…</span>
        </div>
      )}

      {/* Done state */}
      {phase === "done" && (
        <div className="mt-6 bg-green-900/30 border border-green-700 rounded-xl p-5">
          <p className="text-green-400 font-semibold text-lg mb-1">Upload & processing started!</p>
          <p className="text-slate-400 text-sm mb-4">
            Video ID: <span className="text-white font-mono">{videoId}</span>. Processing runs in the
            background — the dashboard will show results once complete.
          </p>
          <button
            onClick={() => navigate(`/dashboard/${videoId}`)}
            className="bg-brand-600 hover:bg-brand-700 text-white px-5 py-2 rounded-lg font-medium transition-colors"
          >
            Go to Dashboard →
          </button>
        </div>
      )}

      {/* Submit button */}
      {file && phase === "idle" && (
        <button
          onClick={handleSubmit}
          className="mt-6 w-full bg-brand-600 hover:bg-brand-700 text-white font-semibold py-3 rounded-xl transition-colors text-lg"
        >
          Generate Heatmap
        </button>
      )}
    </div>
  );
}
