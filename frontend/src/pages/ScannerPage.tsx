import { motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, getWsUrl } from "../api";

const PLATFORMS = [
  { id: "", label: "Auto-detect from URL" },
  { id: "reddit", label: "Reddit" },
  { id: "youtube", label: "YouTube" },
  { id: "x", label: "X / Twitter" },
  { id: "instagram", label: "Instagram" },
  { id: "facebook", label: "Facebook" },
  { id: "tiktok", label: "TikTok" },
  { id: "linkedin", label: "LinkedIn" },
  { id: "telegram", label: "Telegram" },
];

export function ScannerPage() {
  const [target, setTarget] = useState("");
  const [platform, setPlatform] = useState("");
  const [activeId, setActiveId] = useState<string | null>(null);
  const [logs, setLogs] = useState<string[]>(["READY: Submit a profile URL or username to begin passive assessment."]);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState("IDLE");
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    return () => {
      wsRef.current?.close();
    };
  }, []);

  const attachStream = (analysisId: string) => {
    wsRef.current?.close();
    const ws = new WebSocket(getWsUrl(analysisId));
    wsRef.current = ws;
    let done = false;

    const handleUpdate = (msg: { analysis_id?: string; stage?: string; progress_pct?: number; status?: string }) => {
      if (done) return;
      setProgress(msg.progress_pct ?? 0);
      setStatus(msg.status ?? "RUNNING");
      setLogs((prev) => {
        const line = `[${new Date().toLocaleTimeString()}] ${msg.analysis_id || analysisId} :: ${msg.stage} (${msg.progress_pct}%)`;
        return prev[prev.length - 1] === line ? prev : [...prev, line];
      });
      if (msg.status === "COMPLETED") {
        done = true;
        clearInterval(poll);
        setTimeout(() => navigate(`/results?id=${analysisId}`), 450);
      } else if (msg.status === "CANCELLED" || msg.status === "FAILED") {
        done = true;
        clearInterval(poll);
      }
    };

    ws.onmessage = (evt) => {
      try {
        handleUpdate(JSON.parse(evt.data));
      } catch {
        // ignore
      }
    };

    // Real-time polling fallback in case WS handshake completes mid-stage
    const poll = setInterval(async () => {
      if (done) {
        clearInterval(poll);
        return;
      }
      try {
        const job = await api.getJob(analysisId);
        handleUpdate({
          analysis_id: job.analysis_id,
          stage: job.current_stage,
          progress_pct: job.progress_pct,
          status: job.status,
        });
      } catch {
        // ignore transient poll error
      }
    }, 500);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target.trim()) return;
    setError(null);
    setProgress(5);
    setStatus("QUEUED");
    setLogs([`[${new Date().toLocaleTimeString()}] Submitting target: ${target.trim()}`]);
    try {
      const res = await api.analyze(target.trim(), platform || undefined);
      setActiveId(res.analysis_id);
      attachStream(res.analysis_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start analysis.");
      setStatus("ERROR");
    }
  };

  const handleCancel = async () => {
    if (!activeId) return;
    await api.cancelJob(activeId);
    setLogs((prev) => [...prev, `[${new Date().toLocaleTimeString()}] Cancellation requested for ${activeId}`]);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-5"
    >
      <div className="ivory-doc p-5">
        <div className="text-[11px] font-bold uppercase text-[#5B5548]">
          AUTHORIZED PUBLIC DATA &amp; API INTAKE
        </div>
        <h1 className="font-typewriter text-2xl font-bold uppercase mt-1">
          02. PROFILE SCANNER
        </h1>

        <form
          id="profile-scanner-form"
          onSubmit={handleSubmit}
          className="mt-4 grid gap-3 sm:grid-cols-3 text-xs"
        >
          <input
            type="text"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            placeholder="https://www.reddit.com/user/spez or username"
            className="archive-input sm:col-span-2"
          />
          <select
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
            className="archive-input font-bold"
          >
            {PLATFORMS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </form>

        {activeId && status === "RUNNING" && (
          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-[#D5C6A5] pt-3 text-xs">
            <button type="button" onClick={() => void handleCancel()} className="archive-btn px-3 py-1 text-[#9E1B1B]">
              CANCEL JOB
            </button>
          </div>
        )}

        {error && (
          <div className="mt-3 border-2 border-[#9E1B1B] bg-[#FDECEC] p-2.5 text-xs font-bold text-[#9E1B1B]">
            VALIDATION ERROR: {error}
          </div>
        )}
      </div>

      {/* Military-Green Analysis Console */}
      <div className="mil-console p-4 text-xs space-y-3">
        <div className="flex items-center justify-between border-b border-[#3B5A40] pb-2">
          <span className="font-bold uppercase">
            MILITARY-GREEN ANALYSIS CONSOLE // {activeId || "STANDBY"}
          </span>
          <span>
            STATUS: <strong>{status}</strong> ({progress}%)
          </span>
        </div>
        <div className="h-2.5 w-full border border-[#3B5A40] bg-[#0F1710]">
          <div className="h-full bg-[#9CE2A9] transition-all duration-300" style={{ width: `${progress}%` }} />
        </div>
        <div className="max-h-52 overflow-y-auto space-y-1 font-mono text-[11px]">
          {logs.map((ln, i) => (
            <div key={i}>&gt; {ln}</div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}
