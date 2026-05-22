import React, { useEffect, useRef } from "react";

export default function StatusBar({ messages, running, total }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const lastMsg = messages[messages.length - 1];
  const isDone = lastMsg?.text?.includes("complete") || lastMsg?.text?.includes("Pipeline complete");

  return (
    <div className="card border-l-4 border-l-gold-500 overflow-hidden">
      <div className="px-4 py-2 flex items-center gap-3">
        {running ? (
          <svg className="animate-spin w-4 h-4 text-gold-500 shrink-0" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4z" />
          </svg>
        ) : isDone ? (
          <svg className="w-4 h-4 text-emerald-400 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        ) : (
          <svg className="w-4 h-4 text-slate-400 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M12 2a10 10 0 110 20A10 10 0 0112 2z" />
          </svg>
        )}
        <div className="flex-1 min-w-0">
          {messages.length > 0 && (
            <p className={`text-sm truncate ${isDone ? "text-emerald-300" : "text-slate-200"}`}>
              {lastMsg.text}
            </p>
          )}
        </div>
        {isDone && total > 0 && (
          <span className="badge bg-emerald-900/60 text-emerald-300 border border-emerald-700/50 shrink-0">
            {total} leads found
          </span>
        )}
      </div>

      {/* Progress trail */}
      {messages.length > 1 && (
        <div className="border-t border-navy-700 px-4 py-2 space-y-0.5 max-h-28 overflow-y-auto">
          {messages.slice(0, -1).map((msg, i) => (
            <p key={i} className="text-xs text-slate-500 flex items-center gap-1.5">
              <svg className="w-3 h-3 text-emerald-600 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
              {msg.text}
            </p>
          ))}
          <div ref={bottomRef} />
        </div>
      )}
    </div>
  );
}
