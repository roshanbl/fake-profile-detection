import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api } from "./api";
import { DashboardPage } from "./pages/DashboardPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ResultsPage } from "./pages/ResultsPage";
import { ScannerPage } from "./pages/ScannerPage";
import type { DashboardSummary } from "./types";

const FOLDERS = [
  { to: "/", label: "01. Intelligence Dashboard" },
  { to: "/scanner", label: "02. Profile Scanner" },
  { to: "/results", label: "03. Detection Results" },
  { to: "/history", label: "04. Detection History" },
];

function ArchiveDeskShell() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [pageDir, setPageDir] = useState<1 | -1>(1);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    api.dashboard().then(setSummary).catch(() => {});
  }, [location.pathname]);

  const curIdx = Math.max(0, FOLDERS.findIndex((f) => f.to === location.pathname));
  const prevFolder = FOLDERS[(curIdx - 1 + FOLDERS.length) % FOLDERS.length];
  const nextFolder = FOLDERS[(curIdx + 1) % FOLDERS.length];
  const counts = summary?.classification_counts || {};

  return (
    <div className="min-h-screen w-full flex flex-col lg:flex-row gap-5 p-3 lg:p-5 items-stretch">
      {/* Open Physical Manila Folder (Left + Center) */}
      <div className="flex-1 flex flex-col lg:flex-row manila-folder relative min-w-0">
        {/* Protruding Top-Right Manila Tab */}
        <div className="hidden lg:flex items-center justify-center absolute -right-10 top-8 h-10 w-10 rotate-90 origin-bottom-left bg-[#B89D6C] border border-[#7D6741] text-[9px] font-bold tracking-widest uppercase text-[#3D311F] shadow">
          CLASSIFIED
        </div>

        {/* Left Open Folder Flap (Physical Index Navigation) */}
        <aside className="w-full lg:w-60 shrink-0 manila-flap p-4 flex flex-col justify-between border-b lg:border-b-0 lg:border-r border-[#7D6741]">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-widest text-[#3D311F]/80">
              ARCHIVE-09 // FILE INDEX
            </div>
            <nav className="mt-3 flex flex-wrap lg:flex-col gap-1">
              {FOLDERS.map((f) => (
                <NavLink
                  key={f.to}
                  to={f.to}
                  end={f.to === "/"}
                  className={({ isActive }) =>
                    isActive
                      ? "bg-[#F5EEDB] border border-[#1B1815] px-2.5 py-1.5 text-[11px] font-bold text-[#1B1815] shadow-[2px_2px_0px_rgba(0,0,0,0.3)]"
                      : "px-2.5 py-1.5 text-[11px] text-[#2D2417] hover:bg-[#DFC493]/50"
                  }
                >
                  {f.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="hidden lg:block pt-4 text-[10px] text-[#3D311F]/80 font-typewriter">
            ← close folder
          </div>
        </aside>

        {/* Aged Ivory Document Page inside Folder */}
        <main className="flex-1 p-3 lg:p-5 flex flex-col min-w-0 relative">
          <div className="ivory-doc flex-1 p-5 lg:p-7 relative flex flex-col justify-between">
            {/* Metallic Paperclip at top-left */}
            <svg
              aria-hidden="true"
              viewBox="0 0 28 70"
              className="hidden sm:block pointer-events-none absolute -top-3 left-10 h-14 w-6 text-[#9B978F] drop-shadow"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.4"
            >
              <path d="M8 58 V16 a6 6 0 0 1 12 0 V50 a4 4 0 0 1 -8 0 V20" />
            </svg>

            {/* Document Metadata Top Strip */}
            <div>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#C7B690] pb-3 mb-4 text-[10px] uppercase tracking-wider text-[#665C4C]">
                <div className="grid grid-cols-2 gap-x-4 gap-y-0.5">
                  <span>FILE NO.</span>
                  <span className="font-bold text-[#1B1815]">ARC-00{curIdx + 1}</span>
                  <span>DATE</span>
                  <span className="font-bold text-[#1B1815]">
                    {new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }).toUpperCase()}
                  </span>
                  <span>CLASS.</span>
                  <span className="font-bold text-[#1B1815]">DETECTION ONLY</span>
                </div>

                <div className="font-stamp border-2 border-[#8D2B24] px-3 py-1 text-xs font-bold uppercase text-[#8D2B24] -rotate-2">
                  CLASSIFIED
                </div>
              </div>

              <AnimatePresence mode="wait" initial={false}>
                <motion.div
                  key={location.pathname}
                  initial={{ opacity: 0, x: pageDir * 36, rotateY: pageDir * -3 }}
                  animate={{ opacity: 1, x: 0, rotateY: 0 }}
                  exit={{ opacity: 0, x: pageDir * -36, rotateY: pageDir * 3 }}
                  transition={{ duration: 0.24, ease: "easeOut" }}
                >
                  <Routes location={location}>
                    <Route path="/" element={<DashboardPage />} />
                    <Route path="/scanner" element={<ScannerPage />} />
                    <Route path="/results" element={<ResultsPage />} />
                    <Route path="/history" element={<HistoryPage />} />
                  </Routes>
                </motion.div>
              </AnimatePresence>
            </div>

            {/* Bottom Signature Line + Page Turn Arrows */}
            <div className="mt-6 flex items-center justify-between border-t border-[#C7B690] pt-3 text-[11px] text-[#665C4C]">
              <button
                type="button"
                onClick={() => {
                  setPageDir(-1);
                  navigate(prevFolder.to);
                }}
                className="bg-[#23201E] text-[#F5EEDB] px-2.5 py-1 text-xs font-bold hover:bg-[#3A3430] cursor-pointer"
                title={`Previous: ${prevFolder.label}`}
              >
                &lt; PREV
              </button>
              <span className="font-typewriter italic">Reviewing Officer // ARCHIVE-09</span>
              <button
                type="button"
                onClick={() => {
                  setPageDir(1);
                  navigate(nextFolder.to);
                }}
                className="bg-[#23201E] text-[#F5EEDB] px-2.5 py-1 text-xs font-bold hover:bg-[#3A3430] cursor-pointer"
                title={`Next: ${nextFolder.label}`}
              >
                NEXT &gt;
              </button>
            </div>
          </div>
        </main>
      </div>

      {/* Right Military-Green Hardware Console (Matches Reference Console) */}
      <aside className="w-full lg:w-72 shrink-0 flex items-center">
        <div className="mil-console w-full rounded-lg p-5 flex flex-col justify-between gap-5">
          <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#9EB8AF]">
            ANALYSIS CONSOLE
          </div>

          {/* Big Tactile Circular Push-Button */}
          <div className="flex flex-col items-center gap-2 py-2">
            <button
              type="button"
              onClick={() => {
                if (location.pathname === "/scanner") {
                  const form = document.getElementById("profile-scanner-form") as HTMLFormElement | null;
                  form?.requestSubmit();
                } else {
                  navigate("/scanner");
                }
              }}
              className="console-big-btn h-32 w-32 rounded-full flex flex-col items-center justify-center text-center cursor-pointer"
            >
              <span className="text-[9px] tracking-[0.2em] text-white/60 uppercase">INITIATE</span>
              <span className="text-sm font-bold tracking-[0.16em] text-white uppercase mt-0.5">
                SCAN
              </span>
              <span className="text-[9px] tracking-[0.2em] text-white/60 uppercase mt-0.5">PROFILE</span>
            </button>
            <span className="text-[11px] text-[#8DA99F] mt-1">
              {summary ? `${summary.total_analyses} archived` : "console ready"}
            </span>
          </div>

          {/* Telemetry Breakdown List */}
          <div className="space-y-2 text-xs">
            <div className="flex justify-between text-[10px] uppercase tracking-wider text-[#8DA99F] border-b border-[#2A4940] pb-1">
              <span>CLASSIFICATION</span>
              <span>{summary?.total_analyses ?? 0} total</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-xs bg-[#3A8F5E]" /> Genuine
              </span>
              <span>{counts["GENUINE INDICATORS"] ?? 0}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-xs bg-[#A23B32]" /> Suspicious
              </span>
              <span>{counts["SUSPICIOUS"] ?? 0}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-xs bg-[#A57A34]" /> Inconclusive
              </span>
              <span>{counts["INCONCLUSIVE"] ?? 0}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-xs bg-[#4D7A8A]" /> Live APIs
              </span>
              <span>
                {summary?.active_platforms ?? 1}/{summary?.total_platforms ?? 8}
              </span>
            </div>
          </div>

          {/* Dashed Hardware Action Buttons */}
          <div className="space-y-2 pt-1">
            <button
              type="button"
              onClick={() => navigate("/results")}
              className="w-full border border-dashed border-[#446B60] py-2 text-xs text-[#9EB8AF] hover:bg-[#1E3B33] cursor-pointer"
            >
              ← view dossiers
            </button>
          </div>
        </div>
      </aside>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ArchiveDeskShell />
    </BrowserRouter>
  );
}
