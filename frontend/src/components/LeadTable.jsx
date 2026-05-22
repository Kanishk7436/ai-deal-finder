import React, { useState, useMemo } from "react";
import axios from "axios";
import FeedbackWidget from "./FeedbackWidget";
import ScoreCard from "./ScoreCard";

const PAGE_SIZE = 25;

const SORT_ICONS = {
  asc: (
    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M5 15l7-7 7 7" />
    </svg>
  ),
  desc: (
    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
    </svg>
  ),
  none: (
    <svg className="w-3 h-3 opacity-30" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
    </svg>
  ),
};

function ActionBadge({ action, hasInsight }) {
  const styles = {
    "Priority Outreach": "bg-emerald-900/60 text-emerald-300 border-emerald-700/50",
    "Move Fast":         "bg-blue-900/60 text-blue-300 border-blue-700/50",
    "Negotiate Hard":    "bg-orange-900/60 text-orange-300 border-orange-700/50",
    "Monitor":           "bg-amber-900/60 text-amber-300 border-amber-700/50",
    "Low Priority":      "bg-slate-800 text-slate-400 border-slate-700/50",
    "Pass":              "bg-slate-800/60 text-slate-500 border-slate-700/30",
  };
  return (
    <span className={`badge border ${styles[action] || "bg-slate-800 text-slate-400 border-slate-700"}`}>
      {action === "Priority Outreach" && hasInsight ? "✨ " : ""}{action}
    </span>
  );
}

function StreetViewThumb({ url }) {
  if (!url) {
    return (
      <div className="w-20 h-14 rounded bg-navy-700 border border-navy-600 flex items-center justify-center shrink-0">
        <svg className="w-5 h-5 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 21h19.5m-18-18v18m10.5-18v18m6-13.5V21M6.75 6.75h.75m-.75 3h.75m-.75 3h.75m3-6h.75m-.75 3h.75m-.75 3h.75M6.75 21v-3.375c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21M3 3h12m-.75 4.5H21m-3.75 3.75h.008v.008h-.008v-.008zm0 3h.008v.008h-.008v-.008zm0 3h.008v.008h-.008v-.008z" />
        </svg>
      </div>
    );
  }
  // Swap to thumbnail-size URL (80x60)
  const thumbUrl = url.replace(/size=\d+x\d+/, "size=160x120");
  const fullUrl = url.replace(/size=\d+x\d+/, "size=400x300");
  return (
    <div className="relative group/thumb shrink-0">
      <img
        loading="lazy"
        src={thumbUrl}
        alt="Street view"
        className="w-20 h-14 rounded object-cover border border-navy-600"
        onError={(e) => { e.currentTarget.style.display = "none"; e.currentTarget.nextSibling.style.display = "flex"; }}
      />
      {/* Hidden fallback shown on error */}
      <div className="w-20 h-14 rounded bg-navy-700 border border-navy-600 items-center justify-center hidden">
        <svg className="w-5 h-5 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 21h19.5m-18-18v18m10.5-18v18m6-13.5V21M6.75 6.75h.75m-.75 3h.75m-.75 3h.75m3-6h.75m-.75 3h.75m-.75 3h.75M6.75 21v-3.375c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21M3 3h12m-.75 4.5H21m-3.75 3.75h.008v.008h-.008v-.008zm0 3h.008v.008h-.008v-.008zm0 3h.008v.008h-.008v-.008z" />
        </svg>
      </div>
      {/* Hover preview */}
      <div className="absolute left-0 top-full mt-1 z-40 hidden group-hover/thumb:block pointer-events-none">
        <img src={fullUrl} alt="Street view preview" className="w-40 h-28 rounded shadow-2xl border border-navy-500 object-cover" />
      </div>
    </div>
  );
}

export default function LeadTable({
  leads, total, loading, analystName, api, onViewDetail, onGenerateLetter, onFeedback,
}) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState({ key: "fit_score", dir: "desc" });
  const [page, setPage] = useState(1);
  const [openFeedbackId, setOpenFeedbackId] = useState(null);
  const [ratings, setRatings] = useState({});

  function toggleSort(key) {
    setSort((prev) =>
      prev.key === key
        ? { key, dir: prev.dir === "desc" ? "asc" : "desc" }
        : { key, dir: "desc" }
    );
    setPage(1);
  }

  const filtered = useMemo(() => {
    const q = search.toLowerCase();
    return leads.filter(
      (l) =>
        !q ||
        l.address?.toLowerCase().includes(q) ||
        l.submarket?.toLowerCase().includes(q) ||
        l.owner_name?.toLowerCase().includes(q) ||
        l.apn?.toLowerCase().includes(q)
    );
  }, [leads, search]);

  const sorted = useMemo(() => {
    const { key, dir } = sort;
    return [...filtered].sort((a, b) => {
      const av = a[key] ?? 0;
      const bv = b[key] ?? 0;
      if (typeof av === "string") return dir === "asc" ? av.localeCompare(bv) : bv.localeCompare(av);
      return dir === "asc" ? av - bv : bv - av;
    });
  }, [filtered, sort]);

  const pages = Math.ceil(sorted.length / PAGE_SIZE);
  const pageLeads = sorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  function SortHeader({ label, field, className = "" }) {
    const active = sort.key === field;
    return (
      <th
        onClick={() => toggleSort(field)}
        className={`px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider cursor-pointer select-none hover:text-white transition-colors ${className}`}
      >
        <span className="flex items-center gap-1">
          {label}
          {active ? SORT_ICONS[sort.dir] : SORT_ICONS.none}
        </span>
      </th>
    );
  }

  async function handleExport() {
    const res = await axios.get(`${api}/api/export`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "ai_deal_finder_leads.xlsx";
    a.click();
    URL.revokeObjectURL(url);
  }

  function handleFeedbackSaved(leadId, rating) {
    setRatings((prev) => ({ ...prev, [leadId]: rating }));
    setOpenFeedbackId(null);
    onFeedback?.(leadId, rating);
  }

  const fmt = (n) => n == null ? "—" : Number(n).toLocaleString();
  const fmtK = (n) => n == null ? "—" : `$${Math.round(n / 1000)}K`;

  if (loading) {
    return (
      <div className="card p-8 flex flex-col items-center justify-center text-slate-500 gap-3">
        <svg className="animate-spin w-8 h-8 text-gold-500" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
        </svg>
        <p className="text-sm">Loading leads...</p>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden">
      {/* Toolbar */}
      <div className="px-4 py-3 border-b border-navy-700 flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative">
            <svg className="absolute left-2.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M16.65 16.65A7.5 7.5 0 1116.65 2a7.5 7.5 0 010 14.65z" />
            </svg>
            <input
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search address, submarket, owner..."
              className="pl-8 pr-3 py-1.5 bg-navy-700 border border-navy-600 rounded-lg text-sm w-64 focus:outline-none focus:ring-2 focus:ring-gold-500 placeholder-slate-500"
            />
          </div>
          <span className="text-sm text-slate-400">
            {filtered.length !== total
              ? `${filtered.length} of ${total} leads`
              : `${total} leads`}
          </span>
        </div>
        <button
          onClick={handleExport}
          className="btn-ghost text-xs flex items-center gap-1.5"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 16v-8m0 8l-3-3m3 3l3-3M4 20h16" />
          </svg>
          Export Excel
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-navy-900/50 border-b border-navy-700">
            <tr>
              <th className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider w-24">Photo</th>
              <SortHeader label="Score" field="fit_score" className="w-20" />
              <SortHeader label="Address" field="address" className="min-w-[200px]" />
              <SortHeader label="Market" field="submarket" />
              <SortHeader label="Units" field="units" />
              <SortHeader label="Built" field="year_built" />
              <SortHeader label="$/Unit" field="price_per_unit" />
              <SortHeader label="Tenure" field="ownership_tenure" />
              <th className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider">Status</th>
              <SortHeader label="Days on Mkt" field="days_on_market" />
              <th className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider whitespace-nowrap">List vs Est</th>
              <th className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider">Action</th>
              <th className="px-3 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wider">Rate</th>
              <th className="px-3 py-2.5 text-xs font-semibold text-slate-400 uppercase tracking-wider w-20"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-navy-700/50">
            {pageLeads.length === 0 && (
              <tr>
                <td colSpan={14} className="px-4 py-12 text-center text-slate-500">
                  <div className="flex flex-col items-center gap-2">
                    <svg className="w-8 h-8 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
                    </svg>
                    <p className="text-sm">No leads yet. Run the pipeline to surface deals.</p>
                  </div>
                </td>
              </tr>
            )}
            {pageLeads.map((lead) => {
              const currentRating = ratings[lead.id] || lead._lastRating;
              return (
                <tr key={lead.id} className="hover:bg-navy-700/30 transition-colors group">
                  {/* Street View Photo */}
                  <td className="px-3 py-2.5">
                    <StreetViewThumb url={lead.street_view_url} />
                  </td>

                  {/* Score */}
                  <td className="px-3 py-2.5">
                    <ScoreCard score={lead.fit_score} />
                  </td>

                  {/* Address */}
                  <td className="px-3 py-2.5">
                    <div>
                      <p className="font-medium text-white text-sm leading-tight">{lead.address}</p>
                      <p className="text-xs text-slate-500 mt-0.5">{lead.owner_name}</p>
                      {lead.ai_insight && (
                        <p className="text-xs italic mt-1 leading-snug" style={{ color: "#B8960C" }}>
                          "{lead.ai_insight}"
                        </p>
                      )}
                    </div>
                  </td>

                  {/* Submarket */}
                  <td className="px-3 py-2.5 text-slate-300 whitespace-nowrap">{lead.submarket}</td>

                  {/* Units */}
                  <td className="px-3 py-2.5 text-slate-300 tabular-nums">{fmt(lead.units)}</td>

                  {/* Year Built */}
                  <td className="px-3 py-2.5 text-slate-300 tabular-nums">{lead.year_built || "—"}</td>

                  {/* Price/Unit */}
                  <td className="px-3 py-2.5 text-slate-300 tabular-nums whitespace-nowrap">
                    {fmtK(lead.price_per_unit)}
                  </td>

                  {/* Tenure */}
                  <td className="px-3 py-2.5 text-slate-300 tabular-nums whitespace-nowrap">
                    {lead.ownership_tenure ? `${lead.ownership_tenure}y` : "—"}
                  </td>

                  {/* Status badges */}
                  <td className="px-3 py-2.5">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className={`badge border ${lead.on_market ? "bg-amber-900/60 text-amber-300 border-amber-700/50" : "bg-emerald-900/40 text-emerald-300 border-emerald-700/50"}`}>
                        {lead.on_market ? "On-Mkt" : "Off-Mkt"}
                      </span>
                      {lead.master_meter_risk && (
                        <span className="badge bg-red-900/60 text-red-300 border border-red-700/50" title="Master meter risk">
                          ⚠ Meter
                        </span>
                      )}
                      {lead.price_reduction && (
                        <span className="badge bg-blue-900/50 text-blue-300 border border-blue-700/40" title="Price reduced">
                          ↓ Cut
                        </span>
                      )}
                    </div>
                  </td>

                  {/* Days on Market */}
                  <td className="px-3 py-2.5 tabular-nums">
                    {lead.on_market && lead.days_on_market != null
                      ? <span className={`text-sm ${lead.days_on_market >= 90 ? "text-amber-300" : "text-slate-300"}`}>{lead.days_on_market}d</span>
                      : <span className="text-slate-600">—</span>}
                  </td>

                  {/* List Price vs Est. Value */}
                  <td className="px-3 py-2.5 whitespace-nowrap">
                    {(() => {
                      if (!lead.on_market || !lead.list_price || !lead.est_value) return <span className="text-slate-600">—</span>;
                      const pct = ((lead.list_price - lead.est_value) / lead.est_value) * 100;
                      const label = pct >= 0 ? `+${pct.toFixed(0)}% over` : `${pct.toFixed(0)}% under`;
                      return (
                        <span className={`text-xs font-semibold ${pct >= 0 ? "text-red-400" : "text-emerald-400"}`}>
                          {label}
                        </span>
                      );
                    })()}
                  </td>

                  {/* Recommended Action */}
                  <td className="px-3 py-2.5 whitespace-nowrap">
                    <ActionBadge action={lead.recommended_action} hasInsight={!!lead.ai_insight} />
                  </td>

                  {/* Feedback */}
                  <td className="px-3 py-2.5 relative">
                    {currentRating ? (
                      <span className={`badge ${currentRating === "thumbs_up" ? "bg-emerald-900/60 text-emerald-300 border-emerald-700/50" : "bg-red-900/60 text-red-300 border-red-700/50"}`}>
                        {currentRating === "thumbs_up" ? "✓ Good" : "✗ Pass"}
                      </span>
                    ) : (
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => setOpenFeedbackId(openFeedbackId === `${lead.id}_up` ? null : `${lead.id}_up`)}
                          className="w-7 h-7 rounded-lg bg-emerald-900/40 hover:bg-emerald-800/60 text-emerald-300 transition-colors text-base flex items-center justify-center"
                          title="Thumbs up"
                        >
                          👍
                        </button>
                        <button
                          onClick={() => setOpenFeedbackId(openFeedbackId === `${lead.id}_down` ? null : `${lead.id}_down`)}
                          className="w-7 h-7 rounded-lg bg-red-900/40 hover:bg-red-800/60 text-red-300 transition-colors text-base flex items-center justify-center"
                          title="Thumbs down"
                        >
                          👎
                        </button>
                      </div>
                    )}

                    {/* Inline feedback dropdown */}
                    {(openFeedbackId === `${lead.id}_up` || openFeedbackId === `${lead.id}_down`) && (
                      <FeedbackWidget
                        lead={lead}
                        initialRating={openFeedbackId === `${lead.id}_up` ? "thumbs_up" : "thumbs_down"}
                        analystName={analystName}
                        api={api}
                        onSaved={(rating) => handleFeedbackSaved(lead.id, rating)}
                        onClose={() => setOpenFeedbackId(null)}
                      />
                    )}
                  </td>

                  {/* Actions */}
                  <td className="px-3 py-2.5">
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => onViewDetail(lead)}
                        className="w-7 h-7 rounded-lg bg-navy-700 hover:bg-navy-600 transition-colors flex items-center justify-center"
                        title="View details"
                      >
                        <svg className="w-3.5 h-3.5 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                        </svg>
                      </button>
                      <button
                        onClick={() => onGenerateLetter(lead)}
                        className="w-7 h-7 rounded-lg bg-navy-700 hover:bg-navy-600 transition-colors flex items-center justify-center"
                        title="Generate outreach letter"
                      >
                        <svg className="w-3.5 h-3.5 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M3 8l7.89 4.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                        </svg>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {pages > 1 && (
        <div className="px-4 py-3 border-t border-navy-700 flex items-center justify-between">
          <span className="text-xs text-slate-400">
            Page {page} of {pages} · {sorted.length} results
          </span>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-40"
            >
              ← Prev
            </button>
            {Array.from({ length: Math.min(7, pages) }, (_, i) => {
              const p = page <= 4 ? i + 1 : page + i - 3;
              if (p < 1 || p > pages) return null;
              return (
                <button
                  key={p}
                  onClick={() => setPage(p)}
                  className={`w-7 h-7 rounded text-xs font-medium transition-colors ${
                    p === page ? "bg-gold-500 text-navy-900" : "bg-navy-700 hover:bg-navy-600 text-slate-300"
                  }`}
                >
                  {p}
                </button>
              );
            })}
            <button
              onClick={() => setPage((p) => Math.min(pages, p + 1))}
              disabled={page === pages}
              className="btn-ghost text-xs px-3 py-1.5 disabled:opacity-40"
            >
              Next →
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
