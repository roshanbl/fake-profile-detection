import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { ClassifiedStamp } from "../components/ClassifiedStamp";
import PageFlip from "../components/PageFlip";
import type { DetectionResult } from "../types";

function buildDossierPages(r: DetectionResult) {
  const mods = Object.entries(r.module_scores || {});
  return [
    // Cover
    <div
      key="cover"
      className="flex size-full flex-col items-center justify-center bg-[#172E28] px-[10cqw] text-center text-[#F5EEDB]"
    >
      <div className="border border-[#3B5A40] px-[4cqw] py-[1.5cqw] text-[3cqw] uppercase tracking-[0.25em] text-[#9CE2A9]">
        ARCHIVE-09 // DOSSIER
      </div>
      <p className="mt-[6cqw] font-typewriter text-[7cqw] font-bold leading-tight">
        {r.username}
      </p>
      <p className="mt-[2.5cqw] text-[3.4cqw] uppercase tracking-[0.2em] opacity-80">
        {r.platform}
      </p>
      <div className="mt-[5cqw] bg-[#F5EEDB] px-[3cqw] py-[1cqw]">
        <ClassifiedStamp verdict={r.classification} />
      </div>
      <p className="absolute bottom-[7cqw] text-[3cqw] opacity-60">
        Turn corner to open dossier
      </p>
    </div>,

    // Page 1: Verdict & Metrics
    <div key="verdict" className="flex size-full flex-col px-[9cqw] pt-[10cqw] pb-[7cqw]">
      <p className="text-[3.2cqw] uppercase tracking-[0.2em] text-[#665C4C]">
        01. ASSESSMENT SUMMARY
      </p>
      <div className="mt-[2.5cqw] h-px w-[12cqw] bg-[#1B1815]/40" />
      <div className="mt-[5cqw] space-y-[3.5cqw] text-[3.6cqw]">
        <div className="flex justify-between border-b border-dotted border-[#B9A782] pb-[1.5cqw]">
          <span className="text-[#665C4C]">FILE ID</span>
          <span className="font-bold">{r.analysis_id}</span>
        </div>
        <div className="flex justify-between border-b border-dotted border-[#B9A782] pb-[1.5cqw]">
          <span className="text-[#665C4C]">VERDICT</span>
          <span className="font-bold">{r.classification}</span>
        </div>
        <div className="flex justify-between border-b border-dotted border-[#B9A782] pb-[1.5cqw]">
          <span className="text-[#665C4C]">FRAUD PROBABILITY</span>
          <span className="font-bold">{(r.fraud_probability * 100).toFixed(1)}%</span>
        </div>
        <div className="flex justify-between border-b border-dotted border-[#B9A782] pb-[1.5cqw]">
          <span className="text-[#665C4C]">MODEL CONFIDENCE</span>
          <span className="font-bold">{(r.model_confidence * 100).toFixed(1)}%</span>
        </div>
        <div className="flex justify-between border-b border-dotted border-[#B9A782] pb-[1.5cqw]">
          <span className="text-[#665C4C]">MODEL VERSION</span>
          <span className="font-bold">{r.model_version}</span>
        </div>
      </div>
      <p className="mt-auto text-center text-[3cqw] text-[#665C4C]">1</p>
    </div>,

    // Page 2: Evidence
    <div key="evidence" className="flex size-full flex-col px-[9cqw] pt-[10cqw] pb-[7cqw]">
      <p className="text-[3.2cqw] uppercase tracking-[0.2em] text-[#665C4C]">
        02. EVIDENCE LOG
      </p>
      <div className="mt-[2.5cqw] h-px w-[12cqw] bg-[#1B1815]/40" />
      <ul className="mt-[5cqw] space-y-[2.5cqw] text-[3.3cqw] list-disc pl-[4cqw]">
        {(r.evidence.length ? r.evidence.slice(0, 6) : ["No anomaly indicators recorded."]).map(
          (ev, idx) => (
            <li key={idx} className="leading-snug">
              {ev}
            </li>
          )
        )}
      </ul>
      <p className="mt-auto text-center text-[3cqw] text-[#665C4C]">2</p>
    </div>,

    // Page 3: Module Risk Scores
    <div key="modules" className="flex size-full flex-col px-[9cqw] pt-[10cqw] pb-[7cqw]">
      <p className="text-[3.2cqw] uppercase tracking-[0.2em] text-[#665C4C]">
        03. MODULE RISK SCORES
      </p>
      <div className="mt-[2.5cqw] h-px w-[12cqw] bg-[#1B1815]/40" />
      <div className="mt-[5cqw] space-y-[2.5cqw] text-[3.4cqw]">
        {mods.length === 0 ? (
          <p className="text-[#665C4C]">Module breakdown unavailable for incomplete collection.</p>
        ) : (
          mods.map(([name, mod]) => (
            <div key={name} className="flex items-baseline gap-[2cqw]">
              <span className="uppercase font-bold">{name}</span>
              <span className="flex-1 border-b border-dotted border-[#B9A782]" />
              <span>{((Number(mod.risk_score) || 0) * 100).toFixed(0)}/100</span>
            </div>
          ))
        )}
      </div>
      <p className="mt-auto text-center text-[3cqw] text-[#665C4C]">3</p>
    </div>,

    // Page 4: Unavailable Fields
    <div key="unavailable" className="flex size-full flex-col px-[9cqw] pt-[10cqw] pb-[7cqw]">
      <p className="text-[3.2cqw] uppercase tracking-[0.2em] text-[#665C4C]">
        04. DATA AVAILABILITY
      </p>
      <div className="mt-[2.5cqw] h-px w-[12cqw] bg-[#1B1815]/40" />
      <p className="mt-[5cqw] text-[3.4cqw] leading-relaxed text-[#665C4C]">
        {r.unavailable_fields.length > 0
          ? `Fields unavailable from authorized APIs: ${r.unavailable_fields.join(", ")}.`
          : "All supported public profile fields were collected."}
      </p>
      <p className="mt-auto text-center text-[3cqw] text-[#665C4C]">4</p>
    </div>,

    // Back Cover
    <div
      key="back"
      className="flex size-full flex-col items-center justify-center bg-[#172E28] px-[10cqw] text-center text-[#F5EEDB]"
    >
      <p className="font-typewriter text-[5cqw] font-bold">END OF DOSSIER</p>
      <p className="mt-[3cqw] text-[3.2cqw] opacity-75">
        ARCHIVE-09 // PASSIVE DETECTION ONLY
      </p>
    </div>,
  ];
}

export function ResultsPage() {
  const [params] = useSearchParams();
  const [results, setResults] = useState<DetectionResult[]>([]);
  const [selected, setSelected] = useState<DetectionResult | null>(null);

  useEffect(() => {
    const idParam = params.get("id");
    api
      .results()
      .then((list) => {
        setResults(list);
        if (idParam) {
          const match = list.find((r) => r.analysis_id === idParam);
          setSelected(match || list[0] || null);
        } else {
          setSelected(list[0] || null);
        }
      })
      .catch(() => {});
  }, [params]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-4 text-xs"
    >
      <div className="ivory-doc p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-typewriter text-2xl font-bold uppercase">
            03. DETECTION RESULTS DOSSIER
          </h1>
          <p className="text-[#5B5548]">
            Flip or drag the dossier page corners to inspect assessment findings.
          </p>
        </div>
        {selected && (
          <a
            href={api.exportDossierUrl(selected.analysis_id)}
            target="_blank"
            rel="noreferrer"
            className="archive-btn-primary px-3 py-1.5"
          >
            EXPORT DOSSIER JSON
          </a>
        )}
      </div>

      {!selected ? (
        <div className="ivory-doc p-6 text-center text-[#5B5548]">
          No detection dossiers found. Run a profile scan first.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
          <div className="ivory-doc p-3 space-y-1.5 max-h-[520px] overflow-y-auto">
            <div className="font-bold uppercase border-b border-[#B9A782] pb-1.5">
              ARCHIVED FILES ({results.length})
            </div>
            {results.map((r) => (
              <button
                key={r.analysis_id}
                type="button"
                onClick={() => setSelected(r)}
                className={`w-full text-left p-2 border ${
                  selected.analysis_id === r.analysis_id
                    ? "border-[#1A1916] bg-[#DFC493]"
                    : "border-[#D5C6A5] bg-[#FFFDF7] hover:bg-[#EFE6D0]"
                }`}
              >
                <div className="font-bold">{r.analysis_id}</div>
                <div className="text-[11px] text-[#5B5548]">
                  {r.platform.toUpperCase()} // {r.username}
                </div>
              </button>
            ))}
          </div>

          <div className="ivory-doc p-4 lg:col-span-3 flex items-center justify-center">
            <PageFlip key={selected.analysis_id} pages={buildDossierPages(selected)} />
          </div>
        </div>
      )}
    </motion.div>
  );
}
