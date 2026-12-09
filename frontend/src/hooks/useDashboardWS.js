import { useEffect, useRef, useState } from "react";

export function useDashboardWS() {
  const [connected, setConnected] = useState(false);
  const [activeCall, setActiveCall] = useState(null);
  const [turns, setTurns] = useState([]);
  const [toolEvents, setToolEvents] = useState([]);
  const [farmerProfile, setFarmerProfile] = useState(null);
  const [recentCalls, setRecentCalls] = useState([]);
  const wsRef = useRef(null);

  useEffect(() => {
    fetch("/api/calls")
      .then((r) => r.json())
      .then((data) => Array.isArray(data) && setRecentCalls(data))
      .catch(() => {});

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${proto}//${window.location.host}/ws/dashboard`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);

    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.event === "call_started") {
        setActiveCall({
          call_id: msg.call_id,
          channel: msg.channel,
          caller_number: msg.caller_number,
          language: msg.farmer?.preferred_language || "mr",
          status: "live",
        });
        setFarmerProfile(msg.farmer || null);
        setTurns([]);
        setToolEvents([]);
      } else if (msg.event === "transcript_turn") {
        setTurns((prev) => [...prev, msg]);
        setActiveCall((prev) =>
          prev ? { ...prev, language: msg.language || prev.language } : prev
        );
      } else if (msg.event === "tool_called") {
        setToolEvents((prev) => [...prev, msg]);
      } else if (msg.event === "profile_updated") {
        setFarmerProfile(msg.farmer || null);
      } else if (msg.event === "call_ended") {
        setActiveCall((prev) =>
          prev ? { ...prev, status: "ended", summary: msg.summary } : null
        );
        fetch("/api/calls")
          .then((r) => r.json())
          .then((data) => Array.isArray(data) && setRecentCalls(data))
          .catch(() => {});
      }
    };

    return () => ws.close();
  }, []);

  return {
    connected,
    activeCall,
    turns,
    toolEvents,
    farmerProfile,
    recentCalls,
  };
}
