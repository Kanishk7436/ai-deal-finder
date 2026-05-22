import React from "react";

export default function ScoreCard({ score, size = "sm" }) {
  if (score == null) return <span className="text-slate-500 text-xs">—</span>;

  const s = Number(score);
  const colorClass =
    s >= 70 ? "score-green" : s >= 40 ? "score-yellow" : "score-red";

  if (size === "lg") {
    return (
      <div className={`inline-flex flex-col items-center justify-center w-20 h-20 rounded-xl ${colorClass} font-bold`}>
        <span className="text-3xl leading-none">{s}</span>
        <span className="text-[10px] opacity-70 mt-0.5">FIT SCORE</span>
      </div>
    );
  }

  return (
    <span className={`inline-flex items-center justify-center w-10 h-6 rounded text-xs font-bold tabular-nums ${colorClass}`}>
      {s}
    </span>
  );
}
