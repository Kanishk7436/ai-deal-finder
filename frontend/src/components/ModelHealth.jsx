import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, Legend,
} from "recharts";

const DARK_TOOLTIP = {
  contentStyle: { backgroundColor: "#112236", border: "1px solid #1d3d61", borderRadius: "8px", fontSize: "12px" },
  itemStyle: { color: "#e2e8f0" },
  labelStyle: { color: "#94a3b8", fontWeight: 600 },
};

export default function ModelHealth({ api }) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [retraining, setRetraining] = useState(false);
  const [retrainResult, setRetrainResult] = useState(null);

  const load = useCallback(async () => {
    try {
      const res = await axios.get(`${api}/api/model-health`);
      setHealth(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => { load(); }, [load]);

  async function retrain() {
    setRetraining(true);
    setRetrainResult(null);
    try {
      const res = await axios.post(`${api}/api/retrain`);
      setRetrainResult(res.data);
      await load();
    } catch (err) {
      setRetrainResult({ status: "error", reason: err.response?.data?.detail || err.message });
    } finally {
      setRetraining(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <svg className="animate-spin w-8 h-8 text-gold-500" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
        </svg>
      </div>
    );
  }

  const passData = (health?.pass_reasons || []).map((r) => ({
    name: r.reason.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
    count: r.count,
  }));
  const approveData = (health?.approve_reasons || []).map((r) => ({
    name: r.reason.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
    count: r.count,
  }));
  const trendData = (health?.accuracy_trend || []).map((r) => ({
    date: new Date(r.date).toLocaleDateString("en-US", { month: "short", day: "numeric" }),
    accuracy: Math.round(r.accuracy * 100),
    ratings: r.n,
  }));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-white">Model Health</h1>
        <p className="text-slate-400 text-sm mt-0.5">
          Adaptive scoring engine — learns from analyst feedback over time
        </p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard
          label="Total Ratings"
          value={health?.total_ratings ?? 0}
          sub={`${20 - Math.min(20, health?.total_ratings ?? 0)} more to activate ML`}
          color={health?.model_ready ? "emerald" : "amber"}
        />
        <StatCard
          label="Thumbs Up"
          value={`${health?.thumbs_up ?? 0}`}
          sub={`${health?.pct_up ?? 0}% approval rate`}
          color="emerald"
        />
        <StatCard
          label="Thumbs Down"
          value={`${health?.thumbs_down ?? 0}`}
          sub={`${health?.pct_down ?? 0}% rejection rate`}
          color="red"
        />
        <StatCard
          label="Model Accuracy"
          value={health?.last_accuracy != null ? `${Math.round(health.last_accuracy * 100)}%` : "N/A"}
          sub={health?.last_retrained ? `Trained ${new Date(health.last_retrained).toLocaleDateString()}` : "Not trained yet"}
          color={health?.last_accuracy >= 0.75 ? "emerald" : "amber"}
        />
      </div>

      {/* Retrain */}
      <div className="card p-4 flex flex-col sm:flex-row items-start sm:items-center gap-4">
        <div className="flex-1">
          <h3 className="text-sm font-semibold text-white">Adaptive Scoring Model</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            {health?.model_ready
              ? `Model is active. Blend: ${health?.total_ratings >= 100 ? "40% rule-based / 60% ML" : "60% rule-based / 40% ML"}.`
              : `Collect ${20 - (health?.total_ratings ?? 0)} more ratings to activate ML scoring.`}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {retrainResult && (
            <span className={`text-xs px-2 py-1 rounded ${
              retrainResult.status === "success"
                ? "bg-emerald-900/60 text-emerald-300"
                : retrainResult.status === "skipped"
                ? "bg-amber-900/60 text-amber-300"
                : "bg-red-900/60 text-red-300"
            }`}>
              {retrainResult.status === "success"
                ? `✓ Accuracy: ${Math.round(retrainResult.accuracy * 100)}%`
                : retrainResult.reason || retrainResult.status}
            </span>
          )}
          <button
            onClick={retrain}
            disabled={retraining || !health?.model_ready}
            className="btn-primary text-sm flex items-center gap-2"
          >
            {retraining ? (
              <>
                <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
                </svg>
                Training...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Retrain Model
              </>
            )}
          </button>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Pass reasons */}
        <div className="card p-4">
          <h3 className="text-sm font-semibold text-white mb-4">Top Pass Reasons</h3>
          {passData.length === 0 ? (
            <p className="text-slate-500 text-sm py-6 text-center">No pass feedback yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={passData} layout="vertical" barCategoryGap="25%">
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <Tooltip {...DARK_TOOLTIP} />
                <Bar dataKey="count" fill="#dc2626" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Approve reasons */}
        <div className="card p-4">
          <h3 className="text-sm font-semibold text-white mb-4">Top Approval Reasons</h3>
          {approveData.length === 0 ? (
            <p className="text-slate-500 text-sm py-6 text-center">No approval feedback yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={approveData} layout="vertical" barCategoryGap="25%">
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <Tooltip {...DARK_TOOLTIP} />
                <Bar dataKey="count" fill="#059669" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Accuracy trend */}
        {trendData.length > 0 && (
          <div className="card p-4 lg:col-span-2">
            <h3 className="text-sm font-semibold text-white mb-4">Model Accuracy Over Time</h3>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1d3d61" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <Tooltip {...DARK_TOOLTIP} formatter={(v, n) => [n === "accuracy" ? `${v}%` : v, n === "accuracy" ? "Accuracy" : "Training Samples"]} />
                <Legend wrapperStyle={{ fontSize: 12, color: "#94a3b8" }} />
                <Line type="monotone" dataKey="accuracy" stroke="#C9A84C" strokeWidth={2} dot={{ fill: "#C9A84C", r: 3 }} name="Accuracy" />
                <Line type="monotone" dataKey="ratings" stroke="#3b82f6" strokeWidth={1.5} strokeDasharray="4 2" dot={false} name="Ratings" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Not ready notice */}
      {!health?.model_ready && (
        <div className="card border-l-4 border-l-amber-500 p-4">
          <div className="flex items-start gap-3">
            <span className="text-xl">🧠</span>
            <div>
              <p className="text-sm font-semibold text-white">ML Scoring Not Yet Active</p>
              <p className="text-sm text-slate-400 mt-0.5">
                Rate {20 - (health?.total_ratings ?? 0)} more leads from the Dashboard to activate adaptive scoring.
                Once active, the model will continuously improve as you rate more deals.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, sub, color }) {
  const colors = {
    emerald: "text-emerald-400",
    amber: "text-amber-400",
    red: "text-red-400",
    blue: "text-blue-400",
  };
  return (
    <div className="card p-4">
      <p className="text-xs text-slate-400 uppercase tracking-wider font-medium">{label}</p>
      <p className={`text-3xl font-bold mt-1.5 ${colors[color] || "text-white"}`}>{value}</p>
      <p className="text-xs text-slate-500 mt-1">{sub}</p>
    </div>
  );
}
