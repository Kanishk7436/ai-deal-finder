import React, { useState } from "react";

const SUBMARKETS = [
  "Tempe", "Mesa", "Chandler", "Gilbert", "Scottsdale",
  "Phoenix", "Glendale", "Peoria", "Surprise",
];

export default function FilterPanel({ filters, onChange, onRun, running }) {
  const [open, setOpen] = useState(true);

  function update(key, value) {
    onChange((prev) => ({ ...prev, [key]: value }));
  }

  function toggleSubmarket(sub) {
    const current = filters.submarkets || [];
    if (current.includes(sub)) {
      update("submarkets", current.filter((s) => s !== sub));
    } else {
      update("submarkets", [...current, sub]);
    }
  }

  function reset() {
    onChange({
      min_units: 100, max_units: 9999,
      min_year: 1979, max_year: 2005,
      min_ppu: 100000, max_ppu: 175000,
      submarkets: [], market_filter: "off_market", min_score: 0,
    });
  }

  return (
    <div className="card overflow-hidden">
      <button
        onClick={() => setOpen((p) => !p)}
        className="w-full flex items-center justify-between px-4 py-3 border-b border-navy-700 hover:bg-navy-700/30 transition-colors"
      >
        <span className="text-sm font-semibold text-white flex items-center gap-2">
          <svg className="w-4 h-4 text-gold-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2a1 1 0 01-.293.707L13 13.414V19a1 1 0 01-.553.894l-4 2A1 1 0 017 21v-7.586L3.293 6.707A1 1 0 013 6V4z" />
          </svg>
          Buy Box Filters
        </span>
        <svg
          className={`w-4 h-4 text-slate-400 transition-transform ${open ? "rotate-180" : ""}`}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open && (
        <div className="p-4 space-y-5">
          {/* Units */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">
              Min Units
            </label>
            <div className="flex items-center gap-2 mt-2">
              <input
                type="number"
                value={filters.min_units}
                onChange={(e) => update("min_units", parseInt(e.target.value) || 0)}
                className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
              />
            </div>
          </div>

          {/* Vintage */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">
              Year Built Range
            </label>
            <div className="flex items-center gap-2 mt-2">
              <input
                type="number"
                value={filters.min_year}
                onChange={(e) => update("min_year", parseInt(e.target.value) || 1900)}
                className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
                placeholder="From"
              />
              <span className="text-slate-500 text-sm">–</span>
              <input
                type="number"
                value={filters.max_year}
                onChange={(e) => update("max_year", parseInt(e.target.value) || 2030)}
                className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
                placeholder="To"
              />
            </div>
          </div>

          {/* Price/Unit */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider">
              Price / Unit ($K)
            </label>
            <div className="flex items-center gap-2 mt-2">
              <input
                type="number"
                value={filters.min_ppu / 1000}
                onChange={(e) => update("min_ppu", (parseFloat(e.target.value) || 0) * 1000)}
                className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
                placeholder="Min"
              />
              <span className="text-slate-500 text-sm">–</span>
              <input
                type="number"
                value={filters.max_ppu / 1000}
                onChange={(e) => update("max_ppu", (parseFloat(e.target.value) || 0) * 1000)}
                className="w-full bg-navy-700 border border-navy-600 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-gold-500"
                placeholder="Max"
              />
            </div>
          </div>

          {/* Min Score */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider flex justify-between">
              Min Fit Score
              <span className="text-gold-500 font-semibold">{filters.min_score}</span>
            </label>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={filters.min_score}
              onChange={(e) => update("min_score", parseInt(e.target.value))}
              className="w-full mt-2 accent-gold-500"
            />
          </div>

          {/* Submarkets */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-2 block">
              Submarkets {filters.submarkets.length > 0 && (
                <span className="text-gold-500">({filters.submarkets.length})</span>
              )}
            </label>
            <div className="flex flex-wrap gap-1.5">
              {SUBMARKETS.map((sub) => (
                <button
                  key={sub}
                  onClick={() => toggleSubmarket(sub)}
                  className={`text-xs px-2.5 py-1 rounded-full border transition-colors ${
                    filters.submarkets.includes(sub)
                      ? "bg-gold-500 border-gold-500 text-navy-900 font-semibold"
                      : "bg-navy-700 border-navy-600 text-slate-300 hover:border-gold-500/50"
                  }`}
                >
                  {sub}
                </button>
              ))}
            </div>
            {filters.submarkets.length > 0 && (
              <button
                onClick={() => update("submarkets", [])}
                className="text-xs text-slate-500 hover:text-slate-300 mt-1.5 underline"
              >
                Clear selection
              </button>
            )}
          </div>

          {/* Market Filter — 3-way */}
          <div>
            <label className="text-xs font-medium text-slate-400 uppercase tracking-wider block mb-2">
              Deal Source
            </label>
            <div className="flex rounded-lg overflow-hidden border border-navy-600">
              {[
                { value: "off_market", label: "Off-Market" },
                { value: "all",        label: "All Deals"  },
                { value: "on_market",  label: "On-Market"  },
              ].map(({ value, label }) => (
                <button
                  key={value}
                  onClick={() => update("market_filter", value)}
                  className={`flex-1 text-xs py-1.5 font-medium transition-colors ${
                    filters.market_filter === value
                      ? "bg-gold-500 text-navy-900"
                      : "bg-navy-700 text-slate-300 hover:bg-navy-600"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Actions */}
          <div className="flex gap-2 pt-1">
            <button
              onClick={reset}
              className="flex-1 btn-ghost text-xs py-1.5"
            >
              Reset
            </button>
            <button
              onClick={onRun}
              disabled={running}
              className="flex-1 btn-primary text-sm py-1.5"
            >
              Apply & Run
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
