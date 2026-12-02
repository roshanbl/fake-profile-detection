import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { ClassifiedStamp } from "../components/ClassifiedStamp";
import type { DetectionResult } from "../types";

export function HistoryPage() {
  const [results, setResults] = useState<DetectionResult[]>([]);
  const [platform, setPlatform] = useState("ALL");
  const [classification, setClassification] = useState("ALL");
  const navigate = useNavigate();

  const load = async () => {
    setResults(await api.results(platform, classification));
  };

  useEffect(() => {
    void load();
  }, [platform, classification]);

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-4 text-xs">
      <div className="ivory-doc p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-typewriter text-2xl font-bold uppercase">04. DETECTION HISTORY</h1>
          <p className="text-[#5B5548]">Archived profile authenticity assessments and dossier records.</p>
        </div>
      </div>

      <div className="ivory-doc p-3 flex flex-wrap gap-3">
        <select value={platform} onChange={(e) => setPlatform(e.target.value)} className="archive-input font-bold">
          <option value="ALL">ALL PLATFORMS</option>
          <option value="reddit">REDDIT</option>
          <option value="youtube">YOUTUBE</option>
          <option value="x">X / TWITTER</option>
          <option value="instagram">INSTAGRAM</option>
          <option value="facebook">FACEBOOK</option>
          <option value="tiktok">TIKTOK</option>
          <option value="linkedin">LINKEDIN</option>
          <option value="telegram">TELEGRAM</option>
        </select>
        <select value={classification} onChange={(e) => setClassification(e.target.value)} className="archive-input font-bold">
          <option value="ALL">ALL VERDICTS</option>
          <option value="GENUINE INDICATORS">GENUINE INDICATORS</option>
          <option value="SUSPICIOUS">SUSPICIOUS</option>
          <option value="INCONCLUSIVE">INCONCLUSIVE</option>
        </select>
      </div>

      <div className="ivory-doc overflow-x-auto p-3">
        {results.length === 0 ? (
          <p className="py-6 text-center text-[#5B5548]">No detection history records match filters.</p>
        ) : (
          <table className="w-full text-left">
            <thead className="border-b-2 border-[#1A1916] text-[#5B5548]">
              <tr>
                <th className="py-2 pr-3">ID</th>
                <th className="py-2 pr-3">PLATFORM</th>
                <th className="py-2 pr-3">USERNAME</th>
                <th className="py-2 pr-3">VERDICT</th>
                <th className="py-2 pr-3">FRAUD PROB</th>
                <th className="py-2 pr-3">CONFIDENCE</th>
                <th className="py-2">DOSSIER</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#D5C6A5]">
              {results.map((r) => (
                <tr key={r.analysis_id} className="hover:bg-[#EFE6D0]">
                  <td className="py-2 pr-3 font-bold">{r.analysis_id}</td>
                  <td className="py-2 pr-3 uppercase">{r.platform}</td>
                  <td className="py-2 pr-3">{r.username}</td>
                  <td className="py-2 pr-3"><ClassifiedStamp verdict={r.classification} /></td>
                  <td className="py-2 pr-3">{(r.fraud_probability * 100).toFixed(1)}%</td>
                  <td className="py-2 pr-3">{(r.model_confidence * 100).toFixed(1)}%</td>
                  <td className="py-2">
                    <button
                      type="button"
                      onClick={() => navigate(`/results?id=${r.analysis_id}`)}
                      className="archive-btn px-2 py-0.5 text-[10px]"
                    >
                      OPEN
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </motion.div>
  );
}
