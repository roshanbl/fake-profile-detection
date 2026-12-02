import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { api } from "../api";
import type { PlatformCapability } from "../types";

export function ModelPerformancePage() {
  const [data, setData] = useState<{ active_model: Record<string, unknown>; versions: Record<string, unknown>[] } | null>(null);
  useEffect(() => {
    api.modelPerformance().then(setData).catch(() => {});
  }, []);

  const m = data?.active_model || {};
  const importance = (m.feature_importance as Record<string, number>) || {};

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4 text-xs">
      <div className="ivory-doc p-4">
        <h1 className="font-typewriter text-2xl font-bold uppercase">08. MODEL PERFORMANCE</h1>
        <p className="text-[#5B5548]">Scikit-learn inference metrics, feature importance weights, and model version tracking.</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { k: "VERSION", v: String(m.version || "—") },
          { k: "ACCURACY", v: m.accuracy ? `${(Number(m.accuracy) * 100).toFixed(1)}%` : "—" },
          { k: "PRECISION", v: m.precision ? `${(Number(m.precision) * 100).toFixed(1)}%` : "—" },
          { k: "F1 SCORE", v: m.f1 ? `${(Number(m.f1) * 100).toFixed(1)}%` : "—" },
        ].map((item) => (
          <div key={item.k} className="ivory-doc p-3">
            <div className="text-[10px] font-bold text-[#5B5548]">{item.k}</div>
            <div className="font-typewriter text-xl font-bold mt-1">{item.v}</div>
          </div>
        ))}
      </div>

      <div className="ivory-doc p-4 space-y-2">
        <h2 className="font-bold uppercase border-b border-[#B9A782] pb-1">FEATURE IMPORTANCE WEIGHTS</h2>
        {Object.entries(importance).map(([feat, weight]) => (
          <div key={feat} className="space-y-1">
            <div className="flex justify-between">
              <span className="uppercase">{feat}</span>
              <span className="font-bold">{(weight * 100).toFixed(1)}%</span>
            </div>
            <div className="h-2 w-full bg-[#DFC493] border border-[#8C7349]">
              <div className="h-full bg-[#18241A]" style={{ width: `${Math.min(100, weight * 300)}%` }} />
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
}

export function PlatformIntegrationsPage() {
  const [platforms, setPlatforms] = useState<PlatformCapability[]>([]);
  useEffect(() => {
    api.platforms().then(setPlatforms).catch(() => {});
  }, []);

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4 text-xs">
      <div className="ivory-doc p-4">
        <h1 className="font-typewriter text-2xl font-bold uppercase">05. PLATFORM INTEGRATIONS</h1>
        <p className="text-[#5B5548]">
          Modular adapter status for all 8 platforms. Unavailable APIs are reported explicitly without bypassing auth or inventing data.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {platforms.map((p) => (
          <div key={p.platform} className="ivory-doc p-4 space-y-2">
            <div className="flex items-center justify-between border-b border-[#B9A782] pb-1.5">
              <span className="font-typewriter text-base font-bold uppercase">{p.display_name}</span>
              <span
                className={`border px-2 py-0.5 text-[10px] font-bold ${
                  p.live_data_available
                    ? "border-[#1F5E34] text-[#1F5E34]"
                    : "border-[#8F590A] text-[#8F590A]"
                }`}
              >
                {p.live_data_available ? "LIVE SOURCE READY" : "API KEY REQUIRED"}
              </span>
            </div>
            <p className="text-[#5B5548]">{p.notes}</p>
            <div>
              <span className="font-bold">METHODS:</span> {p.supported_methods.join("; ")}
            </div>
            {p.unsupported_fields.length > 0 && (
              <div className="text-[11px] text-[#8F590A]">
                UNAVAILABLE FIELDS: {p.unsupported_fields.join(", ")}
              </div>
            )}
          </div>
        ))}
      </div>
    </motion.div>
  );
}
