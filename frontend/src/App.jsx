import React, { useState, useEffect } from "react";
import { Routes, Route, NavLink, useNavigate } from "react-router-dom";
import Dashboard from "./components/Dashboard";
import FeedbackLog from "./components/FeedbackLog";
import ModelHealth from "./components/ModelHealth";
import axios from "axios";

const API = import.meta.env.VITE_API_URL || "";

export default function App() {
  const [analystName, setAnalystName] = useState(
    () => localStorage.getItem("analystName") || ""
  );
  const [showNameModal, setShowNameModal] = useState(!localStorage.getItem("analystName"));
  const [nameInput, setNameInput] = useState("");

  function saveAnalyst() {
    if (!nameInput.trim()) return;
    localStorage.setItem("analystName", nameInput.trim());
    setAnalystName(nameInput.trim());
    setShowNameModal(false);
  }

  return (
    <div className="min-h-screen bg-navy-950 flex flex-col">
      {/* Top Nav */}
      <header className="bg-navy-900 border-b border-navy-700 sticky top-0 z-50">
        <div className="max-w-screen-2xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">✦</span>
            <span className="font-bold text-lg tracking-tight text-white">
              AI <span className="text-gold-500">Deal Finder</span>
            </span>
          </div>
          <nav className="flex items-center gap-1">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                `px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-navy-700 text-white"
                    : "text-slate-400 hover:text-white hover:bg-navy-800"
                }`
              }
            >
              Dashboard
            </NavLink>
            <NavLink
              to="/feedback"
              className={({ isActive }) =>
                `px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-navy-700 text-white"
                    : "text-slate-400 hover:text-white hover:bg-navy-800"
                }`
              }
            >
              Feedback Log
            </NavLink>
            <NavLink
              to="/model"
              className={({ isActive }) =>
                `px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-navy-700 text-white"
                    : "text-slate-400 hover:text-white hover:bg-navy-800"
                }`
              }
            >
              Model Health
            </NavLink>
          </nav>
          <button
            onClick={() => setShowNameModal(true)}
            className="text-sm text-slate-400 hover:text-white transition-colors flex items-center gap-2"
          >
            <span className="w-7 h-7 rounded-full bg-gold-500 text-navy-900 font-bold text-xs flex items-center justify-center">
              {analystName ? analystName[0].toUpperCase() : "?"}
            </span>
            <span className="hidden sm:inline">{analystName || "Set Name"}</span>
          </button>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-screen-2xl w-full mx-auto px-4 sm:px-6 py-6">
        <Routes>
          <Route path="/" element={<Dashboard analystName={analystName} api={API} />} />
          <Route path="/feedback" element={<FeedbackLog api={API} />} />
          <Route path="/model" element={<ModelHealth api={API} />} />
        </Routes>
      </main>

      {/* Analyst name modal */}
      {showNameModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
          <div className="card p-6 w-full max-w-sm shadow-2xl">
            <h2 className="text-lg font-semibold mb-1">Who are you?</h2>
            <p className="text-slate-400 text-sm mb-4">
              Your name will be attached to all feedback ratings.
            </p>
            <input
              autoFocus
              value={nameInput}
              onChange={(e) => setNameInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && saveAnalyst()}
              placeholder="e.g. Kanishk"
              className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500 mb-4"
            />
            <button onClick={saveAnalyst} className="btn-primary w-full">
              Continue
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
