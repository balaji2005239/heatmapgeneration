import React from "react";
import { Routes, Route, NavLink } from "react-router-dom";
import Upload from "./pages/Upload";
import Dashboard from "./pages/Dashboard";

/**
 * App — root component with navigation and route definitions.
 */
export default function App() {
  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex flex-col">
      {/* ── Top Navigation ── */}
      <header className="bg-slate-800 border-b border-slate-700 px-6 py-4 flex items-center gap-8 shadow-lg">
        <div className="flex items-center gap-3">
          <span className="text-2xl">🔥</span>
          <span className="font-bold text-lg text-white tracking-tight">
            Movement Intelligence
          </span>
        </div>

        <nav className="flex gap-2">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? "bg-brand-600 text-white"
                  : "text-slate-400 hover:text-white hover:bg-slate-700"
              }`
            }
          >
            Upload
          </NavLink>
          <NavLink
            to="/dashboard"
            className={({ isActive }) =>
              `px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? "bg-brand-600 text-white"
                  : "text-slate-400 hover:text-white hover:bg-slate-700"
              }`
            }
          >
            Dashboard
          </NavLink>
        </nav>
      </header>

      {/* ── Page Content ── */}
      <main className="flex-1 p-6">
        <Routes>
          <Route path="/" element={<Upload />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/dashboard/:videoId" element={<Dashboard />} />
        </Routes>
      </main>

      <footer className="text-center text-slate-600 text-xs py-4">
        AI Movement Intelligence Platform · Built with Flask + React
      </footer>
    </div>
  );
}
