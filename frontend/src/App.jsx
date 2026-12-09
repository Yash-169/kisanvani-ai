import React, { useEffect, useState } from "react";
import { LogOut, Sprout } from "lucide-react";
import { apiUrl } from "./config";
import { useDashboardWS } from "./hooks/useDashboardWS";
import LiveCallFeed from "./components/LiveCallFeed";
import FarmerProfileCard from "./components/FarmerProfileCard";
import PhoneSimulator from "./components/PhoneSimulator";
import LoginPage from "./components/LoginPage";

function DashboardView({ user, onLogout }) {
  const { connected, activeCall, turns, toolEvents, farmerProfile, recentCalls } =
    useDashboardWS();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/60 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center">
            <Sprout className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <h1 className="font-bold text-lg tracking-tight">KisanVani AI</h1>
            <p className="text-xs text-slate-400">
              24/7 Voice-First Agricultural Consultant · Marathi · Hindi · English
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`text-xs px-3 py-1 rounded-full border ${
              connected
                ? "bg-emerald-500/15 border-emerald-500/30 text-emerald-300"
                : "bg-rose-500/15 border-rose-500/30 text-rose-300"
            }`}
          >
            {connected ? "Dashboard Live" : "Reconnecting..."}
          </span>
          <div className="text-xs text-slate-300 hidden sm:block">
            {user.name} <span className="text-slate-500">({user.role})</span>
          </div>
          <button
            onClick={onLogout}
            className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 flex items-center gap-1.5 cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" /> Logout
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 h-[78vh]">
          <LiveCallFeed
            activeCall={activeCall}
            turns={turns}
            toolEvents={toolEvents}
          />
        </div>
        <div className="space-y-6">
          <PhoneSimulator />
          <FarmerProfileCard farmer={farmerProfile} recentCalls={recentCalls} />
        </div>
      </main>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("kisanvani_token");
    if (!token) {
      setChecking(false);
      return;
    }
    fetch(apiUrl("/api/auth/me"), {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.user) setUser(data.user);
        else localStorage.removeItem("kisanvani_token");
      })
      .catch(() => {})
      .finally(() => setChecking(false));
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("kisanvani_token");
    setUser(null);
  };

  if (checking) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-400 flex items-center justify-center text-sm">
        Checking session...
      </div>
    );
  }

  if (!user) {
    return <LoginPage onAuthenticated={setUser} />;
  }

  return <DashboardView user={user} onLogout={handleLogout} />;
}
