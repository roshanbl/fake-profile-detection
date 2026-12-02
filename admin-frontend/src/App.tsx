import { useEffect, useState } from "react";

interface Dossier {
  analysis_id: string;
  platform: string;
  username: string;
  classification: string;
  fraud_probability: number;
  model_confidence: number;
}

interface PlatformCapability {
  platform: string;
  display_name: string;
  supported_methods: string[];
  api_configured: boolean;
  live_data_available: boolean;
  notes: string;
  unsupported_fields: string[];
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) throw new Error(await res.text());
  return (await res.json()) as T;
}

export default function App() {
  const [results, setResults] = useState<Dossier[]>([]);
  const [platforms, setPlatforms] = useState<PlatformCapability[]>([]);
  const [cfg, setCfg] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);

  // Custom mock profile form
  const [platform, setPlatform] = useState("instagram");
  const [username, setUsername] = useState("bot_promo_9921");
  const [bio, setBio] = useState("free crypto guaranteed profit click link in bio");
  const [followers, setFollowers] = useState(14);
  const [following, setFollowing] = useState(1920);
  const [posts, setPosts] = useState(140);
  const [ageDays, setAgeDays] = useState(4);

  const load = async () => {
    try {
      const [r, p, s] = await Promise.all([
        req<Dossier[]>("/api/results"),
        req<PlatformCapability[]>("/api/platforms"),
        req<Record<string, string>>("/api/settings"),
      ]);
      setResults(r);
      setPlatforms(p);
      setCfg(s);
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Backend unreachable.");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const runPreset = async (scenario: "genuine" | "suspicious") => {
    const res = await req<{ analysis_id: string }>("/api/analyze/benchmark", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario }),
    });
    setMsg(`Generated ${scenario.toUpperCase()} demo dossier (${res.analysis_id}).`);
    await load();
  };

  const injectCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await req<{ analysis_id: string }>("/api/admin/mock-profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        platform,
        username,
        bio,
        followers_count: followers,
        following_count: following,
        posts_count: posts,
        account_age_days: ageDays,
      }),
    });
    setMsg(`Injected custom mock profile (${res.analysis_id}).`);
    await load();
  };

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    const updated = await req<Record<string, string>>("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        retention_days: Number(cfg.retention_days || 90),
        rate_limit_per_minute: Number(cfg.rate_limit_per_minute || 30),
        request_timeout_sec: Number(cfg.request_timeout_sec || 10),
        max_retries: Number(cfg.max_retries || 2),
        enable_image_hashing: cfg.enable_image_hashing === "true",
        enable_network_cluster_check: cfg.enable_network_cluster_check === "true",
      }),
    });
    setCfg(updated);
    setMsg("System configuration saved.");
  };

  const purgeAll = async () => {
    const r = await req<{ deleted_results: number }>("/api/history/purge", { method: "DELETE" });
    setMsg(`Purged ${r.deleted_results} archive dossier(s).`);
    await load();
  };

  const factoryReset = async () => {
    const r = await req<{ deleted_results: number; deleted_jobs: number }>("/api/admin/factory-reset", {
      method: "POST",
    });
    setMsg(`Factory reset complete: cleared ${r.deleted_results} dossier(s), ${r.deleted_jobs} job(s), and restored default settings.`);
    await load();
  };

  return (
    <div className="min-h-screen w-full p-4 lg:p-6 text-xs">
      <div className="mx-auto max-w-7xl space-y-5">
        <header className="mil-console p-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[10px] uppercase tracking-widest text-[#8DA99F]">
              SEPARATE ADMIN CONSOLE (PORT 5174)
            </div>
            <h1 className="text-xl font-bold uppercase">
              ARCHIVE-09 // DATA, MOCK DEMO &amp; API KEY MANAGER
            </h1>
          </div>
          <button type="button" onClick={() => void load()} className="archive-btn px-3 py-1.5">
            REFRESH
          </button>
        </header>

        {msg && <div className="mil-console p-3 font-bold">&gt; {msg}</div>}

        {/* 1. Mock / Demo Data Generator + Data Purge */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="ivory-doc p-4 space-y-3">
            <h2 className="font-bold uppercase border-b border-[#B9A782] pb-1.5">
              1. DEMO &amp; MOCK PROFILE GENERATOR
            </h2>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => void runPreset("suspicious")} className="archive-btn-primary px-3 py-1.5">
                + GENERATE SUSPICIOUS DEMO
              </button>
              <button type="button" onClick={() => void runPreset("genuine")} className="archive-btn px-3 py-1.5">
                + GENERATE GENUINE DEMO
              </button>
            </div>

            <form onSubmit={injectCustom} className="space-y-2 border-t border-[#D5C6A5] pt-3">
              <div className="font-bold uppercase">INJECT CUSTOM MOCK PROFILE</div>
              <div className="grid grid-cols-2 gap-2">
                <select value={platform} onChange={(e) => setPlatform(e.target.value)} className="archive-input font-bold">
                  <option value="instagram">Instagram</option>
                  <option value="reddit">Reddit</option>
                  <option value="x">X / Twitter</option>
                  <option value="youtube">YouTube</option>
                  <option value="tiktok">TikTok</option>
                  <option value="facebook">Facebook</option>
                  <option value="linkedin">LinkedIn</option>
                  <option value="telegram">Telegram</option>
                </select>
                <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" className="archive-input" />
              </div>
              <input value={bio} onChange={(e) => setBio(e.target.value)} placeholder="Profile bio" className="archive-input w-full" />
              <div className="grid grid-cols-4 gap-2">
                <label>
                  <span className="text-[10px]">FOLLOWERS</span>
                  <input type="number" value={followers} onChange={(e) => setFollowers(Number(e.target.value))} className="archive-input w-full" />
                </label>
                <label>
                  <span className="text-[10px]">FOLLOWING</span>
                  <input type="number" value={following} onChange={(e) => setFollowing(Number(e.target.value))} className="archive-input w-full" />
                </label>
                <label>
                  <span className="text-[10px]">POSTS</span>
                  <input type="number" value={posts} onChange={(e) => setPosts(Number(e.target.value))} className="archive-input w-full" />
                </label>
                <label>
                  <span className="text-[10px]">AGE (DAYS)</span>
                  <input type="number" value={ageDays} onChange={(e) => setAgeDays(Number(e.target.value))} className="archive-input w-full" />
                </label>
              </div>
              <button type="submit" className="archive-btn-primary px-4 py-1.5">
                + INJECT MOCK PROFILE
              </button>
            </form>
          </div>

          {/* 2. System Configuration */}
          <div className="ivory-doc p-4 space-y-3">
            <h2 className="font-bold uppercase border-b border-[#B9A782] pb-1.5">
              2. SYSTEM CONFIGURATION &amp; RETENTION
            </h2>
            <form onSubmit={saveConfig} className="grid grid-cols-2 gap-2.5">
              <label>
                <span className="text-[10px] font-bold">RETENTION (DAYS)</span>
                <input type="number" className="archive-input w-full mt-0.5" value={cfg.retention_days || "90"} onChange={(e) => setCfg({ ...cfg, retention_days: e.target.value })} />
              </label>
              <label>
                <span className="text-[10px] font-bold">RATE LIMIT (/MIN)</span>
                <input type="number" className="archive-input w-full mt-0.5" value={cfg.rate_limit_per_minute || "30"} onChange={(e) => setCfg({ ...cfg, rate_limit_per_minute: e.target.value })} />
              </label>
              <label>
                <span className="text-[10px] font-bold">TIMEOUT (SEC)</span>
                <input type="number" className="archive-input w-full mt-0.5" value={cfg.request_timeout_sec || "10"} onChange={(e) => setCfg({ ...cfg, request_timeout_sec: e.target.value })} />
              </label>
              <label>
                <span className="text-[10px] font-bold">MAX RETRIES</span>
                <input type="number" className="archive-input w-full mt-0.5" value={cfg.max_retries || "2"} onChange={(e) => setCfg({ ...cfg, max_retries: e.target.value })} />
              </label>
              <label className="flex items-center gap-2 col-span-2">
                <input type="checkbox" checked={cfg.enable_image_hashing === "true"} onChange={(e) => setCfg({ ...cfg, enable_image_hashing: e.target.checked ? "true" : "false" })} />
                <span>ENABLE PERCEPTUAL IMAGE HASHING</span>
              </label>
              <label className="flex items-center gap-2 col-span-2">
                <input type="checkbox" checked={cfg.enable_network_cluster_check === "true"} onChange={(e) => setCfg({ ...cfg, enable_network_cluster_check: e.target.checked ? "true" : "false" })} />
                <span>ENABLE NETWORK CLUSTER CORRELATION</span>
              </label>
              <div className="col-span-2 flex flex-wrap justify-between gap-2 pt-1">
                <div className="flex flex-wrap gap-2">
                  <button type="button" onClick={() => void purgeAll()} className="archive-btn px-3 py-1.5 text-[#9E1B1B]">
                    PURGE ALL ARCHIVE DATA
                  </button>
                  <button type="button" onClick={() => void factoryReset()} className="border border-[#1B1815] bg-[#9E1B1B] px-3 py-1.5 font-bold uppercase text-white hover:bg-[#7A1414] cursor-pointer">
                    FACTORY RESET
                  </button>
                </div>
                <button type="submit" className="archive-btn-primary px-4 py-1.5">
                  SAVE CONFIG
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* 3. Stored Dossiers Manager */}
        <div className="ivory-doc p-4 space-y-2">
          <h2 className="font-bold uppercase border-b border-[#B9A782] pb-1.5">
            3. STORED DETECTION DOSSIERS ({results.length})
          </h2>
          {results.length === 0 ? (
            <p className="text-[#5B5548] py-3">No dossiers stored.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="border-b border-[#1B1815] text-[#5B5548]">
                  <tr>
                    <th className="py-1.5 pr-3">ID</th>
                    <th className="py-1.5 pr-3">PLATFORM</th>
                    <th className="py-1.5 pr-3">USERNAME</th>
                    <th className="py-1.5 pr-3">VERDICT</th>
                    <th className="py-1.5 pr-3">PROB</th>
                    <th className="py-1.5">DELETE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#D5C6A5]">
                  {results.map((r) => (
                    <tr key={r.analysis_id}>
                      <td className="py-1.5 pr-3 font-bold">{r.analysis_id}</td>
                      <td className="py-1.5 pr-3 uppercase">{r.platform}</td>
                      <td className="py-1.5 pr-3">{r.username}</td>
                      <td className="py-1.5 pr-3 font-bold">{r.classification}</td>
                      <td className="py-1.5 pr-3">{(r.fraud_probability * 100).toFixed(1)}%</td>
                      <td className="py-1.5">
                        <button
                          type="button"
                          onClick={() =>
                            void req(`/api/results/${encodeURIComponent(r.analysis_id)}`, {
                              method: "DELETE",
                            }).then(load)
                          }
                          className="archive-btn px-2 py-0.5 text-[10px]"
                        >
                          DEL
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
        {/* 4. Platform Integrations */}
        <div className="ivory-doc p-4 space-y-3">
          <h2 className="font-bold uppercase border-b border-[#B9A782] pb-1.5">
            4. PLATFORM INTEGRATIONS ({platforms.length} ADAPTERS)
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
            {platforms.map((p) => (
              <div key={p.platform} className="border border-[#B9A782] bg-[#FBF7EC] p-2.5 space-y-1">
                <div className="flex items-center justify-between font-bold">
                  <span className="uppercase">{p.display_name}</span>
                  <span className={p.live_data_available ? "text-[#1F5E34]" : "text-[#8F590A]"}>
                    {p.live_data_available ? "READY" : "KEY REQ"}
                  </span>
                </div>
                <div className="text-[11px] text-[#5B5548]">{p.notes}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
