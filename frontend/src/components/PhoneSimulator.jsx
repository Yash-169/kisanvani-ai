import React, { useRef, useState } from "react";
import { Mic, MicOff, PhoneCall, PhoneOff, Send } from "lucide-react";

function float32ToInt16Base64(float32Array) {
  const int16 = new Int16Array(float32Array.length);
  for (let i = 0; i < float32Array.length; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]));
    int16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  const bytes = new Uint8Array(int16.buffer);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

export default function PhoneSimulator() {
  const [phoneNumber, setPhoneNumber] = useState("+919876543210");
  const [inCall, setInCall] = useState(false);
  const [micActive, setMicActive] = useState(false);
  const [quickText, setQuickText] = useState("");
  const [quickLang, setQuickLang] = useState("mr");

  const wsRef = useRef(null);
  const audioCtxRef = useRef(null);
  const streamRef = useRef(null);
  const procRef = useRef(null);
  const nextPlayTimeRef = useRef(0);

  const playPcm16Base64 = (b64) => {
    const ctx = audioCtxRef.current;
    if (!ctx) return;
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const int16 = new Int16Array(bytes.buffer);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768.0;

    const buffer = ctx.createBuffer(1, float32.length, 16000);
    buffer.copyToChannel(float32, 0);
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);

    const startAt = Math.max(ctx.currentTime, nextPlayTimeRef.current);
    source.start(startAt);
    nextPlayTimeRef.current = startAt + buffer.duration;
  };

  const startCall = async () => {
    const ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
    audioCtxRef.current = ctx;
    nextPlayTimeRef.current = ctx.currentTime;

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${window.location.host}/ws/simulator`);
    wsRef.current = ws;

    ws.onopen = async () => {
      setInCall(true);
      ws.send(JSON.stringify({ type: "start", phone_number: phoneNumber }));
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        const src = ctx.createMediaStreamSource(stream);
        const proc = ctx.createScriptProcessor(4096, 1, 1);
        proc.onaudioprocess = (e) => {
          if (ws.readyState === WebSocket.OPEN) {
            const b64 = float32ToInt16Base64(e.inputBuffer.getChannelData(0));
            ws.send(JSON.stringify({ type: "audio", data: b64 }));
          }
        };
        src.connect(proc);
        proc.connect(ctx.destination);
        procRef.current = proc;
        setMicActive(true);
      } catch {
        setMicActive(false);
      }
    };

    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.type === "audio" && msg.data) {
        playPcm16Base64(msg.data);
      } else if (msg.type === "clear_audio" && audioCtxRef.current) {
        nextPlayTimeRef.current = audioCtxRef.current.currentTime;
      } else if (msg.type === "call_ended") {
        cleanup();
      }
    };

    ws.onclose = () => cleanup();
  };

  const cleanup = () => {
    setInCall(false);
    setMicActive(false);
    procRef.current?.disconnect();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    audioCtxRef.current?.close().catch(() => {});
    audioCtxRef.current = null;
  };

  const endCall = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "stop" }));
      wsRef.current.close();
    }
    cleanup();
  };

  const sendQuickText = (e) => {
    e.preventDefault();
    if (!quickText.trim() || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(
      JSON.stringify({ type: "text", text: quickText.trim(), language: quickLang })
    );
    setQuickText("");
  };

  return (
    <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-slate-100">Keypad Phone Simulator</h2>
        <span
          className={`text-xs px-2 py-0.5 rounded-full ${
            micActive
              ? "bg-emerald-500/20 text-emerald-300"
              : "bg-slate-800 text-slate-400"
          }`}
        >
          {micActive ? (
            <span className="flex items-center gap-1">
              <Mic className="w-3 h-3" /> Mic Live
            </span>
          ) : (
            <span className="flex items-center gap-1">
              <MicOff className="w-3 h-3" /> Mic Off
            </span>
          )}
        </span>
      </div>

      <div>
        <label className="text-xs text-slate-400 block mb-1">Simulated Caller Number</label>
        <input
          type="text"
          value={phoneNumber}
          disabled={inCall}
          onChange={(e) => setPhoneNumber(e.target.value)}
          className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-sm font-mono text-slate-100 disabled:opacity-60"
        />
      </div>

      <button
        onClick={inCall ? endCall : startCall}
        className={`w-full py-2.5 rounded-xl font-medium text-sm flex items-center justify-center gap-2 transition cursor-pointer ${
          inCall
            ? "bg-rose-600 hover:bg-rose-500 text-white"
            : "bg-emerald-600 hover:bg-emerald-500 text-white"
        }`}
      >
        {inCall ? (
          <>
            <PhoneOff className="w-4 h-4" /> Hang Up Call
          </>
        ) : (
          <>
            <PhoneCall className="w-4 h-4" /> Dial KisanVani Helpline
          </>
        )}
      </button>

      {inCall && (
        <form onSubmit={sendQuickText} className="pt-2 border-t border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Silent Demo Fallback (Text → Voice)</span>
            <select
              value={quickLang}
              onChange={(e) => setQuickLang(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded px-1.5 py-0.5 text-slate-200"
            >
              <option value="mr">Marathi</option>
              <option value="hi">Hindi</option>
              <option value="en">English</option>
            </select>
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={quickText}
              onChange={(e) => setQuickText(e.target.value)}
              placeholder="Type farmer query..."
              className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-sm text-slate-100"
            />
            <button
              type="submit"
              className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
