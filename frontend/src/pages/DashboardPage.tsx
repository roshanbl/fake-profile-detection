import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import Folder from "../components/Folder";
import type { DashboardSummary, DetectionResult } from "../types";

export function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [results, setResults] = useState<DetectionResult[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    api.dashboard().then(setData).catch(() => { });
    api.results().then(setResults).catch(() => { });
  }, []);

  const counts = data?.classification_counts || {};
  const cards = [
    { label: "ARCHIVED DOSSIERS", val: data?.total_analyses ?? 0, sub: "TOTAL RECORDS" },
    { label: "GENUINE INDICATORS", val: counts["GENUINE INDICATORS"] ?? 0, sub: "AUTHENTIC SIGNALS" },
    { label: "SUSPICIOUS", val: counts["SUSPICIOUS"] ?? 0, sub: "INAUTHENTIC RISK" },
    { label: "INCONCLUSIVE", val: counts["INCONCLUSIVE"] ?? 0, sub: "INSUFFICIENT DATA" },
  ];

  const folderItems =
    results.length > 0
      ? results.slice(0, 6).map((r) => ({
        title: `PROFILE SCAN: ${r.username}`,
        description: `${r.platform.toUpperCase()} · ${r.classification} (${(r.fraud_probability * 100).toFixed(0)}%)`,
      }))
      : (data?.recent_jobs?.length ?? 0) > 0
        ? data!.recent_jobs.slice(0, 6).map((j) => ({
          title: `${j.is_benchmark ? "BENCHMARK" : "LIVE SCAN"}: ${j.username}`,
          description: `${j.platform.toUpperCase()} · ${j.status} (${j.progress_pct}%)`,
        }))
        : [];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-5"
    >
      <div className="ivory-doc p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-[11px] font-bold uppercase tracking-widest text-[#5B5548]">
            CLASSIFIED ARCHIVE // DETECTION-ONLY INTELLIGENCE
          </div>
          <h1 className="font-typewriter text-2xl font-bold uppercase mt-1">
            01. INTELLIGENCE DASHBOARD
          </h1>
          <p className="text-xs text-[#5B5548] mt-1">
            Model: <span className="font-bold text-[#1A1916]">{data?.model_version || "v1.0.0-rf"}</span> ·
            Live Adapters Configured:{" "}
            <span className="font-bold text-[#1A1916]">
              {data?.active_platforms ?? 1} / {data?.total_platforms ?? 8}
            </span>
          </p>
        </div>
        <button
          type="button"
          onClick={() => navigate("/scanner")}
          className="archive-btn-primary px-4 py-2 text-xs"
        >
          OPEN PROFILE SCANNER →
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {cards.map((c) => (
          <div key={c.label} className="ivory-doc p-4">
            <div className="text-[10px] font-bold uppercase text-[#5B5548]">{c.label}</div>
            <div className="font-typewriter text-3xl font-bold mt-2">{c.val}</div>
            <div className="text-[10px] text-[#5B5548] mt-1">{c.sub}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 items-stretch">
        <div className="ivory-doc p-4 flex flex-col justify-between">
          <div>
            <h2 className="font-typewriter text-sm font-bold uppercase border-b border-[#B9A782] pb-2">
              PLATFORM DISTRIBUTION
            </h2>
            {Object.keys(data?.by_platform || {}).length === 0 ? (
              <p className="mt-3 text-xs text-[#5B5548]">No archived dossiers yet.</p>
            ) : (
              <div className="mt-3 space-y-2 text-xs">
                {Object.entries(data?.by_platform || {}).map(([plat, count]) => (
                  <div key={plat} className="flex items-center justify-between border-b border-[#D5C6A5] pb-1">
                    <span className="font-bold uppercase">{plat}</span>
                    <span>{count} dossier(s)</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="mt-4 mil-console p-3 text-xs">
            <div className="border-b border-[#3B5A40] pb-1.5 font-bold uppercase">
              RECENT ANALYSIS TELEMETRY
            </div>
            {!data?.recent_jobs?.length ? (
              <p className="mt-2 text-[#9CE2A9]/70">Awaiting profile submission...</p>
            ) : (
              <div className="mt-2 space-y-1">
                {data.recent_jobs.slice(0, 4).map((j) => (
                  <div key={j.analysis_id} className="flex items-center justify-between text-[11px]">
                    <span>
                      {j.analysis_id} · {j.platform.toUpperCase()} / {j.username}
                    </span>
                    <span className="font-bold">{j.status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Interactive React Bits Manila Dossier Folder */}
        <div className="ivory-doc p-4 flex flex-col items-center justify-center min-h-[240px]">
          <div className="w-full text-[10px] font-bold uppercase tracking-wider text-[#5B5548] border-b border-[#B9A782] pb-1.5 mb-4 flex justify-between">
            <span>CASE FOLDER</span>
            <span>CLICK TO OPEN / DRAG PAGES</span>
          </div>
          <Folder
            label="ARCHIVE-09"
            color="#B89D6C"
            paperColor="#FFFDF7"
            variant="matte"
            theme="light"
            size={0.95}
            items={folderItems}
            onItemClick={(_item: unknown, idx: number) => {
              const target = results[idx];
              if (target) navigate(`/results?id=${target.analysis_id}`);
            }}
          />
        </div>
      </div>
    </motion.div>
  );
}
