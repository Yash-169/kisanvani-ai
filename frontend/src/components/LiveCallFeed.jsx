import React from "react";
import { Bot, CloudSun, IndianRupee, Sprout, User, Radio } from "lucide-react";

const LANG_BADGE = {
  mr: { label: "MR · मराठी", cls: "bg-amber-500/20 text-amber-300 border-amber-500/40" },
  hi: { label: "HI · हिन्दी", cls: "bg-sky-500/20 text-sky-300 border-sky-500/40" },
  en: { label: "EN · English", cls: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40" },
};

const TOOL_ICON = {
  get_weather_forecast: CloudSun,
  get_mandi_prices: IndianRupee,
  search_agri_knowledge: Sprout,
};

export default function LiveCallFeed({ activeCall, turns, toolEvents }) {
  const badge = LANG_BADGE[activeCall?.language || "mr"] || LANG_BADGE.mr;

  return (
    <div className="flex flex-col h-full bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden">
      <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-800 bg-slate-900">
        <div className="flex items-center gap-2.5">
          <Radio
            className={`w-4 h-4 ${
              activeCall?.status === "live" ? "text-emerald-400 animate-pulse" : "text-slate-500"
            }`}
          />
          <h2 className="font-semibold text-slate-100">Live Call Transcript</h2>
          {activeCall && (
            <span className="text-xs text-slate-400">
              ({activeCall.channel === "twilio" ? "PSTN Phone" : "Simulator"} ·{" "}
              {activeCall.caller_number})
            </span>
          )}
        </div>
        {activeCall && (
          <span className={`text-xs font-medium px-2.5 py-1 rounded-full border ${badge.cls}`}>
            {badge.label}
          </span>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-3">
        {turns.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 py-12">
            <Bot className="w-10 h-10 mb-2 text-slate-600" />
            <p className="text-sm">Waiting for a farmer call...</p>
            <p className="text-xs text-slate-600 mt-1">
              Dial your Twilio number or press Call on the Keypad Simulator.
            </p>
          </div>
        ) : (
          turns.map((t, idx) => {
            const isFarmer = t.speaker === "farmer";
            return (
              <div
                key={idx}
                className={`flex gap-3 ${isFarmer ? "justify-end" : "justify-start"}`}
              >
                {!isFarmer && (
                  <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center shrink-0">
                    <Bot className="w-4 h-4 text-emerald-300" />
                  </div>
                )}
                <div
                  className={`max-w-[78%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                    isFarmer
                      ? "bg-indigo-600/30 border border-indigo-500/40 text-indigo-100"
                      : "bg-slate-800 border border-slate-700 text-slate-100"
                  }`}
                >
                  <div className="text-[11px] uppercase tracking-wider text-slate-400 mb-0.5">
                    {isFarmer ? "Farmer" : "KisanVani AI"} · {t.language?.toUpperCase()}
                  </div>
                  {t.text}
                </div>
                {isFarmer && (
                  <div className="w-8 h-8 rounded-full bg-indigo-500/20 border border-indigo-500/40 flex items-center justify-center shrink-0">
                    <User className="w-4 h-4 text-indigo-300" />
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {toolEvents.length > 0 && (
        <div className="border-t border-slate-800 bg-slate-950/60 px-5 py-3">
          <div className="text-xs font-medium text-slate-400 mb-2">Live AI Tool Calls</div>
          <div className="flex flex-wrap gap-2">
            {toolEvents.map((ev, i) => {
              const Icon = TOOL_ICON[ev.tool] || Sprout;
              return (
                <div
                  key={i}
                  className="flex items-center gap-2 text-xs bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5"
                >
                  <Icon className="w-3.5 h-3.5 text-emerald-400" />
                  <span className="font-mono text-emerald-300">{ev.tool}</span>
                  <span className="text-slate-400">→ {ev.result_summary}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
