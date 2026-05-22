import React, { useEffect, useRef, useState } from "react";
import axios from "axios";
import ScoreCard from "./ScoreCard";
import FeedbackWidget from "./FeedbackWidget";

const WEIGHT_LABELS = {
  units_large: "Units 150+",
  units_medium: "Units 100–149",
  vintage_core: "Vintage 1979–1990",
  vintage_extended: "Vintage 1991–2005",
  tenure_long: "Ownership Tenure 10y+",
  price_sweet_spot: "Price/Unit Sweet Spot",
  price_acceptable: "Price/Unit In Range",
  off_market: "Off-Market",
  phoenix_msa: "Phoenix MSA",
  master_meter_penalty: "Master Meter Risk",
  on_market_staleness: "On-Market Staleness",
  price_reduction_bonus: "Price Reduction Bonus",
  ml_score: "ML Prediction",
};

export default function DetailModal({ leadId, api, analystName, onClose, onFeedback }) {
  const [lead, setLead] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showFeedback, setShowFeedback] = useState(false);
  const [savedRating, setSavedRating] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  const SUGGESTED = [
    "What makes this a strong lead?",
    "What are the main risks?",
    "How does tenure compare to top deals?",
    "Draft a cold call opener for this owner.",
  ];

  useEffect(() => {
    axios.get(`${api}/api/leads/${leadId}`).then((res) => {
      setLead(res.data);
    }).finally(() => setLoading(false));
  }, [leadId, api]);

  // Trap focus / close on Escape
  useEffect(() => {
    function onKey(e) { if (e.key === "Escape") onClose(); }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  function handleFeedbackSaved(rating) {
    setSavedRating(rating);
    setShowFeedback(false);
    onFeedback?.(leadId, rating);
  }

  async function sendChat(msg) {
    const text = msg || chatInput.trim();
    if (!text || chatLoading) return;
    setChatInput("");
    setChatMessages((prev) => [...prev, { role: "user", text }]);
    setChatLoading(true);
    try {
      const res = await axios.post(`${api}/api/leads/chat`, { lead_id: leadId, message: text });
      setChatMessages((prev) => [...prev, { role: "ai", text: res.data.reply }]);
    } catch {
      setChatMessages((prev) => [...prev, { role: "ai", text: "AI unavailable — add ANTHROPIC_API_KEY to .env" }]);
    } finally {
      setChatLoading(false);
      setTimeout(() => chatEndRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    }
  }

  const fmt = (n) => n == null ? "—" : Number(n).toLocaleString();
  const fmtDollar = (n) => n == null ? "—" : `$${Number(n).toLocaleString()}`;

  const mapsUrl = lead
    ? `https://maps.google.com/maps?q=${encodeURIComponent(lead.address)}&output=embed`
    : "";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="card w-full max-w-3xl max-h-[90vh] overflow-y-auto shadow-2xl">
        {/* Header */}
        <div className="sticky top-0 bg-navy-800 border-b border-navy-700 px-5 py-4 flex items-start justify-between">
          <div className="flex items-start gap-4">
            {lead && <ScoreCard score={lead.fit_score} size="lg" />}
            <div>
              <h2 className="text-lg font-bold text-white leading-tight">
                {loading ? "Loading..." : lead?.address}
              </h2>
              {lead && (
                <p className="text-sm text-slate-400 mt-0.5">
                  {lead.submarket} · {lead.units} units · {lead.year_built}
                </p>
              )}
            </div>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white p-1 -mr-1">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {loading && (
          <div className="p-8 flex justify-center">
            <svg className="animate-spin w-8 h-8 text-gold-500" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
            </svg>
          </div>
        )}

        {lead && (
          <div className="p-5 space-y-5">
            {/* Street View Photo */}
            {lead.street_view_url ? (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Street View — verify condition on site
                  </h3>
                  <a
                    href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(lead.address)}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-gold-400 hover:text-gold-300 flex items-center gap-1 transition-colors"
                  >
                    <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                    </svg>
                    Open in Google Maps
                  </a>
                </div>
                <div className="rounded-xl overflow-hidden bg-navy-700 border border-navy-600">
                  <img
                    src={lead.street_view_url}
                    alt={`Street view of ${lead.address}`}
                    className="w-full h-48 object-cover"
                    onError={(e) => { e.currentTarget.parentElement.style.display = "none"; }}
                  />
                </div>
              </div>
            ) : (
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-600">No Street View available</span>
                <a
                  href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(lead.address)}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-gold-400 hover:text-gold-300 flex items-center gap-1 transition-colors"
                >
                  <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                  Open in Google Maps
                </a>
              </div>
            )}

            {/* Property Info */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {[
                { label: "APN", value: lead.apn },
                { label: "Units", value: fmt(lead.units) },
                { label: "Year Built", value: lead.year_built },
                { label: "Est. Value", value: fmtDollar(lead.est_value) },
                { label: "Price / Unit", value: fmtDollar(lead.price_per_unit) },
                { label: "Ownership Tenure", value: lead.ownership_tenure ? `${lead.ownership_tenure} years` : "—" },
                { label: "On Market", value: lead.on_market ? "Yes" : "No" },
                { label: "Master Meter Risk", value: lead.master_meter_risk ? "Yes ⚠️" : "No" },
                { label: "Recommended Action", value: lead.recommended_action },
                ...(lead.on_market ? [
                  { label: "Days on Market", value: lead.days_on_market != null ? `${lead.days_on_market} days` : "—" },
                  { label: "List Price", value: lead.list_price ? `$${Number(lead.list_price).toLocaleString()}` : "—" },
                  {
                    label: "List vs Est Value",
                    value: (lead.list_price && lead.est_value)
                      ? (() => {
                          const pct = ((lead.list_price - lead.est_value) / lead.est_value * 100).toFixed(1);
                          return pct >= 0 ? `+${pct}% over est.` : `${pct}% under est.`;
                        })()
                      : "—",
                  },
                  { label: "Price Reduction", value: lead.price_reduction ? "Yes ↓" : "No" },
                ] : []),
              ].map(({ label, value }) => (
                <div key={label} className="bg-navy-700/50 rounded-lg px-3 py-2.5">
                  <p className="text-xs text-slate-500 mb-0.5">{label}</p>
                  <p className="text-sm font-medium text-white">{value || "—"}</p>
                </div>
              ))}
            </div>

            {/* Owner info */}
            <div>
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Owner Information</h3>
              <div className="bg-navy-700/50 rounded-lg px-4 py-3 grid sm:grid-cols-2 gap-2">
                <div>
                  <p className="text-xs text-slate-500">Name</p>
                  <p className="text-sm text-white font-medium">{lead.owner_name || "—"}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Mailing Address</p>
                  <p className="text-sm text-white">{lead.owner_address || "—"}</p>
                </div>
              </div>
            </div>

            {/* Score breakdown */}
            {lead.score_breakdown && Object.keys(lead.score_breakdown).length > 0 && (
              <div>
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Score Breakdown</h3>
                <div className="space-y-1.5">
                  {Object.entries(lead.score_breakdown).map(([key, val]) => {
                    if (key === "ml_weight") return null;
                    const label = WEIGHT_LABELS[key] || key.replace(/_/g, " ");
                    const isNeg = val < 0;
                    const isML = key === "ml_score";
                    return (
                      <div key={key} className="flex items-center gap-2">
                        <span className="text-xs text-slate-400 w-40 shrink-0">{label}</span>
                        <div className="flex-1 bg-navy-700 rounded-full h-1.5 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isNeg ? "bg-red-500" : isML ? "bg-blue-500" : "bg-gold-500"}`}
                            style={{ width: `${Math.abs(val)}%`, maxWidth: "100%" }}
                          />
                        </div>
                        <span className={`text-xs font-medium tabular-nums w-8 text-right ${isNeg ? "text-red-400" : "text-gold-400"}`}>
                          {isNeg ? val : `+${val}`}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Google Maps */}
            <div>
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Location</h3>
              <div className="rounded-lg overflow-hidden bg-navy-700 h-48">
                <iframe
                  title="Property location"
                  width="100%"
                  height="100%"
                  frameBorder="0"
                  src={mapsUrl}
                  allowFullScreen
                  loading="lazy"
                  className="opacity-90"
                />
              </div>
            </div>

            {/* Feedback history */}
            {lead.feedback_history && lead.feedback_history.length > 0 && (
              <div>
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                  Feedback History ({lead.feedback_history.length})
                </h3>
                <div className="space-y-2">
                  {lead.feedback_history.map((fb) => (
                    <div key={fb.id} className="bg-navy-700/50 rounded-lg px-3 py-2.5 flex items-start gap-3">
                      <span className="text-base leading-none mt-0.5">
                        {fb.rating === "thumbs_up" ? "👍" : "👎"}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-medium text-white">{fb.analyst_name}</span>
                          {fb.reason && (
                            <span className="text-xs text-slate-400 bg-navy-700 px-1.5 py-0.5 rounded">
                              {fb.reason.replace(/_/g, " ")}
                            </span>
                          )}
                          {fb.outcome && (
                            <span className="text-xs text-gold-400">{fb.outcome.replace(/_/g, " ")}</span>
                          )}
                          <span className="text-xs text-slate-600 ml-auto">
                            {new Date(fb.created_at).toLocaleDateString()}
                          </span>
                        </div>
                        {fb.notes && <p className="text-xs text-slate-400 mt-0.5">{fb.notes}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* AI Deal Chat */}
            <div>
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <span style={{ color: "#B8960C" }}>✦</span> Ask AI About This Deal
              </h3>
              {/* Suggested prompts */}
              {chatMessages.length === 0 && (
                <div className="flex flex-wrap gap-2 mb-3">
                  {SUGGESTED.map((s) => (
                    <button
                      key={s}
                      onClick={() => sendChat(s)}
                      className="text-xs px-2.5 py-1.5 rounded-lg bg-navy-700 hover:bg-navy-600 text-slate-300 border border-navy-600 transition-colors"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              )}
              {/* Messages */}
              {chatMessages.length > 0 && (
                <div className="space-y-2 mb-3 max-h-48 overflow-y-auto">
                  {chatMessages.map((m, i) => (
                    <div key={i} className={`rounded-lg px-3 py-2 text-sm ${m.role === "user" ? "bg-navy-700 text-slate-200 ml-6" : "bg-navy-800 border border-navy-600 text-slate-100 mr-6"}`}>
                      {m.role === "ai" && <span className="text-xs font-semibold mr-1" style={{ color: "#B8960C" }}>✦ AI</span>}
                      {m.text}
                    </div>
                  ))}
                  {chatLoading && (
                    <div className="bg-navy-800 border border-navy-600 rounded-lg px-3 py-2 mr-6 flex items-center gap-2">
                      <span className="text-xs font-semibold" style={{ color: "#B8960C" }}>✦ AI</span>
                      <span className="flex gap-1">
                        {[0,1,2].map(i => <span key={i} className="w-1.5 h-1.5 rounded-full bg-gold-500 animate-bounce" style={{ animationDelay: `${i*0.15}s` }} />)}
                      </span>
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>
              )}
              {/* Input */}
              <div className="flex gap-2">
                <input
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && sendChat()}
                  placeholder="Ask anything about this deal..."
                  className="flex-1 bg-navy-700 border border-navy-600 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:border-transparent placeholder-slate-500"
                  style={{ "--tw-ring-color": "#B8960C" }}
                />
                <button
                  onClick={() => sendChat()}
                  disabled={!chatInput.trim() || chatLoading}
                  className="px-3 py-2 rounded-lg text-navy-900 text-sm font-semibold disabled:opacity-40 transition-colors"
                  style={{ backgroundColor: "#B8960C" }}
                >
                  Ask
                </button>
              </div>
            </div>

            {/* Feedback action */}
            <div className="pt-1 relative">
              {savedRating ? (
                <div className={`rounded-lg px-4 py-2.5 text-sm font-medium ${savedRating === "thumbs_up" ? "bg-emerald-900/60 text-emerald-300" : "bg-red-900/60 text-red-300"}`}>
                  {savedRating === "thumbs_up" ? "✓ Marked as Good Fit" : "✗ Marked as Pass"}
                </div>
              ) : (
                <div className="flex gap-2">
                  <button
                    onClick={() => setShowFeedback(showFeedback === "up" ? null : "up")}
                    className="flex-1 py-2 rounded-lg bg-emerald-900/40 hover:bg-emerald-800/60 text-emerald-300 text-sm font-medium transition-colors"
                  >
                    👍 Good Fit
                  </button>
                  <button
                    onClick={() => setShowFeedback(showFeedback === "down" ? null : "down")}
                    className="flex-1 py-2 rounded-lg bg-red-900/40 hover:bg-red-800/60 text-red-300 text-sm font-medium transition-colors"
                  >
                    👎 Pass
                  </button>
                </div>
              )}
              {showFeedback && (
                <FeedbackWidget
                  lead={lead}
                  initialRating={showFeedback === "up" ? "thumbs_up" : "thumbs_down"}
                  analystName={analystName}
                  api={api}
                  onSaved={handleFeedbackSaved}
                  onClose={() => setShowFeedback(null)}
                />
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
