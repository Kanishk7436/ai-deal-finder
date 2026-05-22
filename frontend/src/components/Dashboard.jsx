import React, { useState, useEffect, useCallback } from "react";
import axios from "axios";
import FilterPanel from "./FilterPanel";
import LeadTable from "./LeadTable";
import StatusBar from "./StatusBar";
import DetailModal from "./DetailModal";
import LetterModal from "./LetterModal";

const DEFAULT_FILTERS = {
  min_units: 100,
  max_units: 9999,
  min_year: 1979,
  max_year: 2005,
  min_ppu: 100000,
  max_ppu: 175000,
  submarkets: [],
  market_filter: "off_market",
  min_score: 0,
};

export default function Dashboard({ analystName, api }) {
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [leads, setLeads] = useState([]);
  const [total, setTotal] = useState(0);
  const [running, setRunning] = useState(false);
  const [messages, setMessages] = useState([]);
  const [lastRun, setLastRun] = useState(null);
  const [loadingLeads, setLoadingLeads] = useState(true);
  const [detailLead, setDetailLead] = useState(null);
  const [letterLead, setLetterLead] = useState(null);
  const [modelStats, setModelStats] = useState(null);
  const [costarUploading, setCostarUploading] = useState(false);
  const [costarResult, setCostarResult] = useState(null);
  const costarInputRef = React.useRef(null);
  const [pulse, setPulse] = useState(null);
  const [pulseLoading, setPulseLoading] = useState(false);

  const loadLeads = useCallback(async () => {
    setLoadingLeads(true);
    try {
      const res = await axios.get(`${api}/api/leads`, {
        params: { limit: 200, min_score: filters.min_score },
      });
      setLeads(res.data.leads || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      console.error("Failed to load leads", err);
    } finally {
      setLoadingLeads(false);
    }
  }, [api, filters.min_score]);

  const loadModelStats = useCallback(async () => {
    try {
      const res = await axios.get(`${api}/api/model-health`);
      setModelStats(res.data);
    } catch (err) {
      // silent
    }
  }, [api]);

  useEffect(() => {
    loadLeads();
    loadModelStats();
  }, []);

  async function runPipeline() {
    setRunning(true);
    setMessages([]);
    try {
      const res = await axios.post(`${api}/api/run-pipeline`, filters);
      setLeads(res.data.leads || []);
      setTotal(res.data.count || 0);
      setMessages(res.data.messages || []);
      setLastRun(res.data.last_run);
      await loadModelStats();
    } catch (err) {
      setMessages([{ text: `Error: ${err.response?.data?.detail || err.message}` }]);
    } finally {
      setRunning(false);
    }
  }

  async function handleCostarUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setCostarUploading(true);
    setCostarResult(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await axios.post(`${api}/api/upload-costar`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setCostarResult(res.data);
      await loadLeads(); // refresh table with updated on/off-market flags
    } catch (err) {
      setCostarResult({ error: err.response?.data?.detail || err.message });
    } finally {
      setCostarUploading(false);
      e.target.value = "";
    }
  }

  async function fetchMarketPulse() {
    setPulseLoading(true);
    setPulse(null);
    const priority = leads.filter(l => l.recommended_action === "Priority Outreach").length;
    const monitor = leads.filter(l => l.recommended_action === "Monitor").length;
    const avgScore = leads.length ? leads.reduce((s, l) => s + l.fit_score, 0) / leads.length : 0;
    const longHold = leads.filter(l => (l.ownership_tenure || 0) >= 10).length;
    const avgTenure = leads.filter(l => l.ownership_tenure).length
      ? leads.filter(l => l.ownership_tenure).reduce((s, l) => s + l.ownership_tenure, 0) / leads.filter(l => l.ownership_tenure).length
      : null;
    const submarkets = leads.reduce((acc, l) => { if (l.submarket) acc[l.submarket] = (acc[l.submarket] || 0) + 1; return acc; }, {});
    try {
      const res = await axios.post(`${api}/api/market-pulse`, {
        total_leads: leads.length,
        priority_count: priority,
        monitor_count: monitor,
        avg_score: avgScore,
        long_hold_count: longHold,
        avg_tenure: avgTenure,
        submarkets,
        filters,
      });
      setPulse(res.data.pulse);
    } catch {
      setPulse("AI unavailable — add ANTHROPIC_API_KEY to backend/.env to enable Market Pulse.");
    } finally {
      setPulseLoading(false);
    }
  }

  function handleFeedbackUpdate(leadId, rating) {
    setLeads((prev) =>
      prev.map((l) => (l.id === leadId ? { ...l, _lastRating: rating } : l))
    );
    setTimeout(loadModelStats, 1000);
  }

  const formatRunTime = (ts) => {
    if (!ts) return null;
    return new Date(ts).toLocaleString("en-US", {
      month: "short", day: "numeric",
      hour: "numeric", minute: "2-digit",
    });
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Phoenix MSA Acquisition Pipeline
          </h1>
          <p className="text-slate-400 text-sm mt-0.5">
            Off-market multifamily leads · AI-powered sourcing pipeline
          </p>
        </div>
        <div className="flex items-center gap-3">
          {modelStats && (
            <div className="hidden sm:flex items-center gap-2 bg-navy-800 border border-navy-700 rounded-lg px-3 py-1.5 text-xs">
              <span className={`w-2 h-2 rounded-full ${modelStats.model_ready ? "bg-emerald-400" : "bg-amber-400"}`} />
              <span className="text-slate-300">
                {modelStats.model_ready
                  ? `Model trained · ${modelStats.total_ratings} ratings`
                  : `${modelStats.total_ratings}/20 ratings to train`}
              </span>
            </div>
          )}
          {/* CoStar upload */}
          <div className="relative">
            <input
              ref={costarInputRef}
              type="file"
              accept=".csv"
              className="hidden"
              onChange={handleCostarUpload}
            />
            <button
              onClick={() => costarInputRef.current?.click()}
              disabled={costarUploading}
              className="btn-ghost text-sm flex items-center gap-2"
              title="Upload CoStar CSV to mark on/off-market properties"
            >
              {costarUploading ? (
                <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
                </svg>
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                </svg>
              )}
              {costarUploading ? "Uploading..." : "Upload CoStar"}
            </button>
            {/* Result toast */}
            {costarResult && !costarResult.error && (
              <div className="absolute right-0 top-full mt-1 z-30 bg-navy-800 border border-emerald-700/50 rounded-lg px-3 py-2 text-xs text-emerald-300 whitespace-nowrap shadow-xl">
                ✓ {costarResult.leads_matched_on_market} on-market · {costarResult.leads_marked_off_market} off-market
              </div>
            )}
            {costarResult?.error && (
              <div className="absolute right-0 top-full mt-1 z-30 bg-navy-800 border border-red-700/50 rounded-lg px-3 py-2 text-xs text-red-300 whitespace-nowrap shadow-xl">
                ✗ {costarResult.error}
              </div>
            )}
          </div>
          {lastRun && (
            <span className="text-xs text-slate-500 hidden sm:block">
              Last run {formatRunTime(lastRun)}
            </span>
          )}
          {/* Market Pulse */}
          <button
            onClick={fetchMarketPulse}
            disabled={pulseLoading || leads.length === 0}
            className="btn-ghost text-sm flex items-center gap-2"
            title="Generate AI market pulse summary"
          >
            {pulseLoading ? (
              <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
              </svg>
            ) : (
              <span style={{ color: "#B8960C" }}>✦</span>
            )}
            Market Pulse
          </button>
          <button
            onClick={runPipeline}
            disabled={running}
            className="btn-primary flex items-center gap-2 min-w-[140px] justify-center"
          >
            {running ? (
              <>
                <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
                </svg>
                Running...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Run Pipeline
              </>
            )}
          </button>
        </div>
      </div>

      {/* Status bar */}
      {(running || messages.length > 0) && (
        <StatusBar messages={messages} running={running} total={total} />
      )}

      {/* Market Pulse */}
      {(pulse || pulseLoading) && (
        <div className="rounded-xl border px-4 py-3 flex items-start gap-3" style={{ backgroundColor: "rgba(184,150,12,0.08)", borderColor: "rgba(184,150,12,0.3)" }}>
          <span className="text-lg mt-0.5 shrink-0" style={{ color: "#B8960C" }}>✦</span>
          <div className="flex-1">
            <p className="text-xs font-semibold uppercase tracking-wider mb-1" style={{ color: "#B8960C" }}>AI Market Pulse</p>
            {pulseLoading ? (
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <span className="flex gap-1">{[0,1,2].map(i => <span key={i} className="w-1.5 h-1.5 rounded-full bg-gold-500 animate-bounce" style={{ animationDelay: `${i*0.15}s` }} />)}</span>
                Analyzing pipeline...
              </div>
            ) : (
              <p className="text-sm text-slate-200 leading-relaxed">{pulse}</p>
            )}
          </div>
          {pulse && !pulseLoading && (
            <button onClick={() => setPulse(null)} className="text-slate-500 hover:text-slate-300 shrink-0 text-lg leading-none">×</button>
          )}
        </div>
      )}

      {/* Filters + Table */}
      <div className="flex flex-col xl:flex-row gap-5">
        <aside className="xl:w-64 shrink-0">
          <FilterPanel filters={filters} onChange={setFilters} onRun={runPipeline} running={running} />
        </aside>

        <div className="flex-1 min-w-0">
          <LeadTable
            leads={leads}
            total={total}
            loading={loadingLeads}
            analystName={analystName}
            api={api}
            onViewDetail={(lead) => setDetailLead(lead)}
            onGenerateLetter={(lead) => setLetterLead(lead)}
            onFeedback={handleFeedbackUpdate}
          />
        </div>
      </div>

      {/* Modals */}
      {detailLead && (
        <DetailModal
          leadId={detailLead.id}
          api={api}
          analystName={analystName}
          onClose={() => setDetailLead(null)}
          onFeedback={handleFeedbackUpdate}
        />
      )}
      {letterLead && (
        <LetterModal
          lead={letterLead}
          api={api}
          onClose={() => setLetterLead(null)}
        />
      )}
    </div>
  );
}
