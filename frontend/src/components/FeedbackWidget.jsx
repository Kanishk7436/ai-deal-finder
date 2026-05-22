import React, { useState, useEffect, useRef } from "react";
import axios from "axios";

const UP_REASONS = [
  { value: "great_fit", label: "Great fit" },
  { value: "strong_value_add", label: "Strong value-add potential" },
  { value: "good_location", label: "Good location" },
  { value: "other", label: "Other" },
];

const DOWN_REASONS = [
  { value: "too_small", label: "Too small" },
  { value: "wrong_submarket", label: "Wrong submarket" },
  { value: "wrong_vintage", label: "Wrong vintage" },
  { value: "master_meter", label: "Master meter concern" },
  { value: "price_too_high", label: "Price too high" },
  { value: "other", label: "Other" },
];

const OUTCOMES = [
  { value: "", label: "No outcome yet" },
  { value: "in_review", label: "In Review" },
  { value: "acquired", label: "Acquired" },
  { value: "passed", label: "Passed" },
];

export default function FeedbackWidget({ lead, initialRating, analystName, api, onSaved, onClose }) {
  const [rating, setRating] = useState(initialRating);
  const [reason, setReason] = useState("");
  const [notes, setNotes] = useState("");
  const [outcome, setOutcome] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const ref = useRef(null);

  const reasons = rating === "thumbs_up" ? UP_REASONS : DOWN_REASONS;

  useEffect(() => {
    setReason("");
  }, [rating]);

  // Close on outside click
  useEffect(() => {
    function handleClick(e) {
      if (ref.current && !ref.current.contains(e.target)) {
        onClose();
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [onClose]);

  async function submit() {
    if (!reason) { setError("Please select a reason."); return; }
    setSaving(true);
    setError("");
    try {
      await axios.post(`${api}/api/feedback`, {
        lead_id: lead.id,
        analyst_name: analystName || "Anonymous",
        rating,
        reason,
        notes: notes || null,
        outcome: outcome || null,
      });
      onSaved(rating);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to save feedback.");
      setSaving(false);
    }
  }

  return (
    <div
      ref={ref}
      className="absolute right-0 top-full mt-1 z-50 w-64 card shadow-2xl border border-navy-600 p-3 space-y-3"
      onClick={(e) => e.stopPropagation()}
    >
      {/* Rating toggle */}
      <div className="flex gap-2">
        <button
          onClick={() => setRating("thumbs_up")}
          className={`flex-1 py-1.5 rounded-lg text-sm font-medium transition-colors flex items-center justify-center gap-1.5 ${
            rating === "thumbs_up"
              ? "bg-emerald-700 text-emerald-100"
              : "bg-navy-700 text-slate-300 hover:bg-navy-600"
          }`}
        >
          👍 Good
        </button>
        <button
          onClick={() => setRating("thumbs_down")}
          className={`flex-1 py-1.5 rounded-lg text-sm font-medium transition-colors flex items-center justify-center gap-1.5 ${
            rating === "thumbs_down"
              ? "bg-red-800 text-red-100"
              : "bg-navy-700 text-slate-300 hover:bg-navy-600"
          }`}
        >
          👎 Pass
        </button>
      </div>

      {/* Reason */}
      <div className="space-y-1.5">
        <label className="text-xs text-slate-400 font-medium">Reason *</label>
        <div className="grid grid-cols-2 gap-1">
          {reasons.map((r) => (
            <button
              key={r.value}
              onClick={() => setReason(r.value)}
              className={`text-xs py-1 px-2 rounded border transition-colors text-left leading-tight ${
                reason === r.value
                  ? "bg-gold-500/20 border-gold-500/60 text-gold-300"
                  : "bg-navy-700 border-navy-600 text-slate-300 hover:border-navy-500"
              }`}
            >
              {r.label}
            </button>
          ))}
        </div>
      </div>

      {/* Outcome */}
      <div>
        <label className="text-xs text-slate-400 font-medium block mb-1">Outcome</label>
        <select
          value={outcome}
          onChange={(e) => setOutcome(e.target.value)}
          className="w-full bg-navy-700 border border-navy-600 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-gold-500"
        >
          {OUTCOMES.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
      </div>

      {/* Notes */}
      <div>
        <label className="text-xs text-slate-400 font-medium block mb-1">Notes (optional)</label>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Add context..."
          rows={2}
          className="w-full bg-navy-700 border border-navy-600 rounded-lg px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-gold-500 resize-none placeholder-slate-600"
        />
      </div>

      {error && <p className="text-red-400 text-xs">{error}</p>}

      <div className="flex gap-2">
        <button onClick={onClose} className="flex-1 btn-ghost text-xs py-1.5">
          Cancel
        </button>
        <button
          onClick={submit}
          disabled={saving || !reason}
          className="flex-1 btn-primary text-xs py-1.5"
        >
          {saving ? "Saving..." : "Save"}
        </button>
      </div>
    </div>
  );
}
