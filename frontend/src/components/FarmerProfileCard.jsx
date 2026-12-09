import React from "react";
import { MapPin, Phone, Sprout, UserCheck } from "lucide-react";

export default function FarmerProfileCard({ farmer, recentCalls }) {
  return (
    <div className="space-y-4">
      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5">
        <div className="flex items-center gap-2 mb-3">
          <UserCheck className="w-4 h-4 text-emerald-400" />
          <h2 className="font-semibold text-slate-100">Caller Memory Profile</h2>
        </div>

        {!farmer ? (
          <p className="text-xs text-slate-500">
            Farmer profile loads automatically by phone number when a call connects.
          </p>
        ) : (
          <div className="space-y-2.5 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Name</span>
              <span className="font-medium text-slate-100">
                {farmer.name || "New Caller"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400 flex items-center gap-1">
                <Phone className="w-3.5 h-3.5" /> Phone
              </span>
              <span className="font-mono text-xs text-slate-200">{farmer.phone_number}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400 flex items-center gap-1">
                <MapPin className="w-3.5 h-3.5" /> Location
              </span>
              <span className="text-slate-200">
                {[farmer.village, farmer.district, farmer.state].filter(Boolean).join(", ") ||
                  "Unknown"}
              </span>
            </div>
            <div className="pt-1">
              <span className="text-slate-400 text-xs flex items-center gap-1 mb-1.5">
                <Sprout className="w-3.5 h-3.5" /> Tracked Crops
              </span>
              <div className="flex flex-wrap gap-1.5">
                {(farmer.crops || []).length > 0 ? (
                  farmer.crops.map((crop) => (
                    <span
                      key={crop}
                      className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 capitalize"
                    >
                      {crop}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500">None recorded yet</span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5">
        <h3 className="font-semibold text-sm text-slate-200 mb-3">Recent Calls</h3>
        {recentCalls.length === 0 ? (
          <p className="text-xs text-slate-500">No calls recorded yet.</p>
        ) : (
          <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
            {recentCalls.slice(0, 6).map((c) => (
              <div
                key={c.id}
                className="text-xs bg-slate-950/60 border border-slate-800 rounded-lg p-2.5"
              >
                <div className="flex justify-between text-slate-400 mb-1">
                  <span className="font-mono">{c.caller_number}</span>
                  <span className="uppercase">{c.detected_language}</span>
                </div>
                <p className="text-slate-300 line-clamp-2">{c.summary || "Active / no summary"}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
