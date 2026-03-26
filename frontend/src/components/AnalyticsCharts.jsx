import React, { useMemo } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  Radar,
  Legend,
} from "recharts";

/**
 * AnalyticsCharts — three charts from analytics data:
 *   1. Zone Visit Count (bar chart)
 *   2. Zone Dwell Time (bar chart)
 *   3. Zone Density Radar
 */
export default function AnalyticsCharts({ analytics }) {
  const { zone_data = {} } = analytics;

  // Convert zone_data object to sorted array for charts
  const zoneArray = useMemo(() => {
    return Object.entries(zone_data)
      .map(([zone, data]) => ({
        zone,
        visits: data.visits,
        dwell: data.dwell_seconds,
        density: Math.round(data.density * 100),
      }))
      .sort((a, b) => a.zone.localeCompare(b.zone));
  }, [zone_data]);

  // Color gradient based on visits
  const maxVisits = Math.max(...zoneArray.map((z) => z.visits), 1);
  const getBarColor = (visits) => {
    const ratio = visits / maxVisits;
    if (ratio > 0.75) return "#ef4444"; // red
    if (ratio > 0.5)  return "#f97316"; // orange
    if (ratio > 0.25) return "#eab308"; // yellow
    return "#22c55e";                   // green
  };

  if (zoneArray.length === 0) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-2xl p-8 text-center text-slate-500">
        No analytics data available.
      </div>
    );
  }

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-2xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-700 flex items-center gap-2">
        <span className="text-lg">📊</span>
        <h2 className="font-semibold text-slate-200">Zone Analytics</h2>
        <span className="ml-auto text-xs text-slate-500">
          {zoneArray.length} zones · {analytics.total_people} people tracked
        </span>
      </div>

      <div className="p-5 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-8">

        {/* ── Chart 1: Zone Visits ── */}
        <div>
          <h3 className="text-slate-400 text-sm font-medium mb-3">Zone Visit Count</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={zoneArray} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="zone" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} allowDecimals={false} />
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #475569", borderRadius: "8px" }}
                labelStyle={{ color: "#e2e8f0" }}
                itemStyle={{ color: "#94a3b8" }}
              />
              <Bar dataKey="visits" radius={[4, 4, 0, 0]}>
                {zoneArray.map((entry) => (
                  <Cell key={entry.zone} fill={getBarColor(entry.visits)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* ── Chart 2: Dwell Time ── */}
        <div>
          <h3 className="text-slate-400 text-sm font-medium mb-3">Dwell Time (seconds)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={zoneArray} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="zone" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #475569", borderRadius: "8px" }}
                labelStyle={{ color: "#e2e8f0" }}
                itemStyle={{ color: "#94a3b8" }}
                formatter={(v) => [`${v}s`, "Dwell"]}
              />
              <Bar dataKey="dwell" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* ── Chart 3: Density Radar ── */}
        <div>
          <h3 className="text-slate-400 text-sm font-medium mb-3">Movement Density (%)</h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={zoneArray}>
              <PolarGrid stroke="#334155" />
              <PolarAngleAxis dataKey="zone" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Radar
                name="Density"
                dataKey="density"
                stroke="#f97316"
                fill="#f97316"
                fillOpacity={0.25}
              />
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #475569", borderRadius: "8px" }}
                labelStyle={{ color: "#e2e8f0" }}
                formatter={(v) => [`${v}%`, "Density"]}
              />
              <Legend wrapperStyle={{ color: "#94a3b8", fontSize: "12px" }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

      </div>

      {/* ── Zone table ── */}
      <div className="px-5 pb-5">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-slate-500 border-b border-slate-700">
                <th className="text-left py-2 pr-4 font-medium">Zone</th>
                <th className="text-right py-2 pr-4 font-medium">Visits</th>
                <th className="text-right py-2 pr-4 font-medium">Dwell (s)</th>
                <th className="text-right py-2 font-medium">Density</th>
              </tr>
            </thead>
            <tbody>
              {zoneArray.map((z) => (
                <tr key={z.zone} className="border-b border-slate-700/50 hover:bg-slate-700/30">
                  <td className="py-2 pr-4 font-mono text-slate-300">{z.zone}</td>
                  <td className="text-right py-2 pr-4 text-slate-400">{z.visits}</td>
                  <td className="text-right py-2 pr-4 text-slate-400">{z.dwell}s</td>
                  <td className="text-right py-2">
                    <span
                      className="inline-block px-2 py-0.5 rounded text-xs font-medium"
                      style={{ background: `${getBarColor(z.visits)}22`, color: getBarColor(z.visits) }}
                    >
                      {z.density}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
