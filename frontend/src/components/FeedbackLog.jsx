import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";

const REASONS = [
  "", "too_small", "wrong_submarket", "wrong_vintage", "master_meter",
  "price_too_high", "great_fit", "strong_value_add", "good_location", "other",
];
const OUTCOMES = ["", "acquired", "passed", "in_review"];

export default function FeedbackLog({ api }) {
  const [feedback, setFeedback] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filterRating, setFilterRating] = useState("");
  const [filterReason, setFilterReason] = useState("");
  const [filterOutcome, setFilterOutcome] = useState("");
  const [search, setSearch] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = { limit: 500 };
      if (filterRating) params.rating = filterRating;
      if (filterReason) params.reason = filterReason;
      if (filterOutcome) params.outcome = filterOutcome;
      const res = await axios.get(`${api}/api/feedback`, { params });
      setFeedback(res.data.feedback || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [api, filterRating, filterReason, filterOutcome]);

  useEffect(() => { load(); }, [load]);

  async function exportFeedback() {
    const res = await axios.get(`${api}/api/export/feedback`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "ai_deal_finder_feedback.xlsx";
    a.click();
    URL.revokeObjectURL(url);
  }

  const filtered = feedback.filter((fb) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      fb.address?.toLowerCase().includes(q) ||
      fb.analyst_name?.toLowerCase().includes(q) ||
      fb.notes?.toLowerCase().includes(q)
    );
  });

  const upCount = feedback.filter((f) => f.rating === "thumbs_up").length;
  const downCount = feedback.filter((f) => f.rating === "thumbs_down").length;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Feedback Log</h1>
          <p className="text-slate-400 text-sm mt-0.5">
            All analyst ratings · {total} total
            {total > 0 && (
              <span className="ml-2">
                <span className="text-emerald-400">👍 {upCount}</span>
                <span className="mx-1 text-slate-600">·</span>
                <span className="text-red-400">👎 {downCount}</span>
              </span>
            )}
          </p>
        </div>
        <button onClick={exportFeedback} className="btn-ghost text-sm flex items-center gap-2">
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 16v-8m0 8l-3-3m3 3l3-3M4 20h16" />
          </svg>
          Export Excel
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4 flex flex-wrap gap-3 items-center">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search address, analyst, notes..."
          className="bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500 w-60 placeholder-slate-500"
        />
        <select
          value={filterRating}
          onChange={(e) => setFilterRating(e.target.value)}
          className="bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
        >
          <option value="">All Ratings</option>
          <option value="thumbs_up">👍 Thumbs Up</option>
          <option value="thumbs_down">👎 Thumbs Down</option>
        </select>
        <select
          value={filterReason}
          onChange={(e) => setFilterReason(e.target.value)}
          className="bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
        >
          <option value="">All Reasons</option>
          {REASONS.filter(Boolean).map((r) => (
            <option key={r} value={r}>{r.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</option>
          ))}
        </select>
        <select
          value={filterOutcome}
          onChange={(e) => setFilterOutcome(e.target.value)}
          className="bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
        >
          <option value="">All Outcomes</option>
          {OUTCOMES.filter(Boolean).map((o) => (
            <option key={o} value={o}>{o.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</option>
          ))}
        </select>
        {(filterRating || filterReason || filterOutcome || search) && (
          <button
            onClick={() => { setFilterRating(""); setFilterReason(""); setFilterOutcome(""); setSearch(""); }}
            className="text-xs text-slate-400 hover:text-white underline"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-navy-900/50 border-b border-navy-700">
              <tr>
                {["Date", "Address", "Analyst", "Rating", "Reason", "Notes", "Outcome", "Score"].map((col) => (
                  <th key={col} className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/50">
              {loading && (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    <svg className="animate-spin w-6 h-6 text-gold-500 mx-auto" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
                    </svg>
                  </td>
                </tr>
              )}
              {!loading && filtered.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-500 text-sm">
                    No feedback entries yet. Rate leads from the Dashboard to build the model.
                  </td>
                </tr>
              )}
              {filtered.map((fb) => (
                <tr key={fb.id} className="hover:bg-navy-700/30 transition-colors">
                  <td className="px-3 py-2.5 text-slate-400 whitespace-nowrap text-xs">
                    {new Date(fb.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
                  </td>
                  <td className="px-3 py-2.5">
                    <p className="text-white text-sm font-medium leading-tight">{fb.address}</p>
                    <p className="text-xs text-slate-500">{fb.submarket}</p>
                  </td>
                  <td className="px-3 py-2.5 text-slate-300 whitespace-nowrap">{fb.analyst_name}</td>
                  <td className="px-3 py-2.5">
                    <span className={`badge ${fb.rating === "thumbs_up" ? "bg-emerald-900/60 text-emerald-300 border-emerald-700/50" : "bg-red-900/60 text-red-300 border-red-700/50"} border`}>
                      {fb.rating === "thumbs_up" ? "👍 Good Fit" : "👎 Pass"}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-slate-300 text-xs whitespace-nowrap">
                    {fb.reason ? fb.reason.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) : "—"}
                  </td>
                  <td className="px-3 py-2.5 text-slate-400 text-xs max-w-xs truncate">
                    {fb.notes || "—"}
                  </td>
                  <td className="px-3 py-2.5">
                    {fb.outcome ? (
                      <span className={`badge border text-xs ${
                        fb.outcome === "acquired" ? "bg-emerald-900/50 text-emerald-300 border-emerald-700/40" :
                        fb.outcome === "passed" ? "bg-slate-800 text-slate-400 border-slate-700" :
                        "bg-amber-900/50 text-amber-300 border-amber-700/40"
                      }`}>
                        {fb.outcome.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                      </span>
                    ) : (
                      <span className="text-slate-600 text-xs">—</span>
                    )}
                  </td>
                  <td className="px-3 py-2.5">
                    {fb.fit_score != null ? (
                      <span className={`text-xs font-bold tabular-nums ${
                        fb.fit_score >= 70 ? "text-emerald-400" :
                        fb.fit_score >= 40 ? "text-amber-400" : "text-red-400"
                      }`}>
                        {fb.fit_score}
                      </span>
                    ) : "—"}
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
