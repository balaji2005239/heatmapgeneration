import React, { useState } from "react";

/**
 * AnomalyList — displays detected behavioral anomalies in a filterable list.
 *
 * Anomaly types:
 *   stationary   — person standing still too long
 *   crowd_spike  — sudden increase in people count
 *   unusual_path — outlier movement pattern (Isolation Forest)
 */

const TYPE_CONFIG = {
  stationary: {
    label: "Stationary Person",
    icon: "🧍",
    color: "text-yellow-400",
    bg: "bg-yellow-900/20 border-yellow-700/50",
    badge: "bg-yellow-900 text-yellow-300",
  },
  crowd_spike: {
    label: "Crowd Spike",
    icon: "👥",
    color: "text-red-400",
    bg: "bg-red-900/20 border-red-700/50",
    badge: "bg-red-900 text-red-300",
  },
  unusual_path: {
    label: "Unusual Path",
    icon: "↗️",
    color: "text-purple-400",
    bg: "bg-purple-900/20 border-purple-700/50",
    badge: "bg-purple-900 text-purple-300",
  },
};

const DEFAULT_CONFIG = {
  label: "Anomaly",
  icon: "⚠️",
  color: "text-slate-400",
  bg: "bg-slate-700/30 border-slate-600",
  badge: "bg-slate-700 text-slate-300",
};

export default function AnomalyList({ anomalies }) {
  const [filter, setFilter] = useState("all");

  // Count by type for filter badges
  const counts = anomalies.reduce((acc, a) => {
    acc[a.anomaly_type] = (acc[a.anomaly_type] || 0) + 1;
    return acc;
  }, {});

  const filtered =
    filter === "all" ? anomalies : anomalies.filter((a) => a.anomaly_type === filter);

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-700 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">🚨</span>
          <h2 className="font-semibold text-slate-200">Anomaly Detection</h2>
          <span className="ml-2 bg-slate-700 text-slate-300 text-xs px-2 py-0.5 rounded-full">
            {anomalies.length} total
          </span>
        </div>

        {/* Filter buttons */}
        <div className="flex gap-2 text-xs">
          <FilterBtn active={filter === "all"} onClick={() => setFilter("all")}>
            All ({anomalies.length})
          </FilterBtn>
          {Object.keys(counts).map((type) => (
            <FilterBtn
              key={type}
              active={filter === type}
              onClick={() => setFilter(type)}
            >
              {TYPE_CONFIG[type]?.icon || "⚠️"} {counts[type]}
            </FilterBtn>
          ))}
        </div>
      </div>

      <div className="p-5">
        {anomalies.length === 0 ? (
          <div className="text-center py-10 text-slate-500">
            <div className="text-4xl mb-3">✅</div>
            <p className="font-medium">No anomalies detected</p>
            <p className="text-sm mt-1">All movement patterns appear normal.</p>
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-8 text-slate-500 text-sm">
            No anomalies of this type.
          </div>
        ) : (
          <div className="space-y-3">
            {filtered.map((anomaly) => {
              const cfg = TYPE_CONFIG[anomaly.anomaly_type] || DEFAULT_CONFIG;
              return (
                <div
                  key={anomaly.id}
                  className={`flex items-start gap-4 p-4 rounded-xl border ${cfg.bg}`}
                >
                  {/* Icon */}
                  <span className="text-2xl flex-shrink-0 mt-0.5">{cfg.icon}</span>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${cfg.badge}`}>
                        {cfg.label}
                      </span>
                      {anomaly.person_id > 0 && (
                        <span className="text-xs text-slate-500">
                          Person #{anomaly.person_id}
                        </span>
                      )}
                    </div>
                    <p className="text-slate-300 text-sm">{anomaly.description}</p>
                  </div>

                  {/* Timestamp */}
                  <div className="text-right flex-shrink-0 text-xs text-slate-500">
                    <div className="font-mono">{formatTime(anomaly.timestamp)}</div>
                    <div className="mt-0.5">frame {anomaly.frame_num}</div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function FilterBtn({ active, onClick, children }) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1 rounded-lg transition-colors ${
        active
          ? "bg-brand-600 text-white"
          : "bg-slate-700 text-slate-400 hover:bg-slate-600 hover:text-slate-200"
      }`}
    >
      {children}
    </button>
  );
}

/** Format seconds → MM:SS */
function formatTime(seconds) {
  if (!seconds && seconds !== 0) return "—";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}
