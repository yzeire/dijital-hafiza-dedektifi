import React, { useEffect, useMemo, useState } from "react";
import { FolderOpen, Home, PenTool, PlusCircle, Search, User } from "lucide-react";
import { api, buildMediaUrl, getToken, setToken } from "./api";
import { AuthScreen } from "./components/AuthScreen";
import { DrawingNotebook } from "./components/DrawingNotebook";
import { MemoryView } from "./components/MemoryView";
import { PRESET_BACKGROUNDS, ProfileView } from "./components/ProfileView";
import { SearchView } from "./components/SearchView";
import type { MemoryItem, StatsResponse, TabKey, UserProfile } from "./types";

function resolveTheme(mode: UserProfile["theme_mode"]): "dark" | "light" {
  if (mode === "light" || mode === "dark") return mode;
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches
    ? "light"
    : "dark";
}

function buildBgStyle(user: UserProfile): React.CSSProperties {
  if (user.bg_type === "solid" && user.bg_value) {
    return { backgroundColor: user.bg_value, backgroundImage: "none" };
  }
  if (user.bg_type === "gradient" && user.bg_value) {
    return { backgroundImage: user.bg_value };
  }
  if (user.bg_type === "preset" && user.bg_value) {
    const found = PRESET_BACKGROUNDS.find((p) => p.id === user.bg_value);
    if (found) {
      return found.preview.startsWith("url(")
        ? { backgroundImage: `var(--scrim), ${found.preview}` }
        : { backgroundImage: found.preview };
    }
  }
  if (user.bg_type === "custom" && user.has_custom_bg) {
    const url = buildMediaUrl(`/api/media/background?v=${encodeURIComponent(user.updated_at)}`);
    if (url) return { backgroundImage: `var(--scrim), url("${url}")` };
  }
  return { backgroundImage: `var(--scrim), url("./noir_bg.jpg")` };
}

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [booting, setBooting] = useState(true);
  const [tab, setTab] = useState<TabKey>("home");
  const [pendingSearch, setPendingSearch] = useState("");
  const [homeQuery, setHomeQuery] = useState("");
  const [openAddOnMemory, setOpenAddOnMemory] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [recent, setRecent] = useState<MemoryItem[]>([]);
  const [stats, setStats] = useState<StatsResponse | null>(null);

  useEffect(() => {
    async function boot() {
      if (!getToken()) {
        setBooting(false);
        return;
      }
      try {
        const res = await api.me();
        setUser(res.user);
      } catch {
        setToken(null);
      } finally {
        setBooting(false);
      }
    }
    boot();
  }, []);

  useEffect(() => {
    if (!user) return;
    Promise.all([api.listItems({ limit: 4 }), api.stats()])
      .then(([itemsRes, statsRes]) => {
        setRecent(itemsRes.items);
        setStats(statsRes);
      })
      .catch(() => {});
  }, [user, refreshKey]);

  const effectiveTheme = useMemo(
    () => (user ? resolveTheme(user.theme_mode) : "dark"),
    [user]
  );

  if (booting) {
    return (
      <div className="app-shell" data-theme="dark" style={{ justifyContent: "center", alignItems: "center" }}>
        <p className="serif">Dijital Hafıza Dedektifi yükleniyor...</p>
      </div>
    );
  }

  if (!user) {
    return <AuthScreen onAuthenticated={(u) => setUser(u)} />;
  }

  const totalCount = stats?.total_items ?? 0;
  const counts = stats?.counts ?? { screenshot: 0, note: 0, link: 0, drawing: 0 };

  async function handleLogout() {
    try {
      await api.logout();
    } catch {
      // ignore
    }
    setToken(null);
    setUser(null);
    setTab("home");
  }

  return (
    <div className="app-shell" data-theme={effectiveTheme} style={buildBgStyle(user)}>
      <header className="topbar">
        <div className="brand-row">
          <svg width="28" height="19" viewBox="0 0 64 40" fill="none" aria-hidden="true">
            <path
              d="M4 10 C18 2, 27 14, 32 16 C37 14, 46 2, 60 10 C58 26, 46 36, 36 30 C33 28, 31 28, 28 30 C18 36, 6 26, 4 10 Z"
              fill="#C98A86"
              fillOpacity="0.25"
              stroke="currentColor"
              strokeWidth="2.5"
            />
            <ellipse cx="20" cy="19" rx="7" ry="4" fill="currentColor" />
            <ellipse cx="44" cy="19" rx="7" ry="4" fill="currentColor" />
          </svg>
          <h1 className="brand-title">Dijital Hafıza Dedektifi</h1>
        </div>
        <span style={{ fontSize: 12, color: "var(--text-muted)" }}>{user.full_name}</span>
      </header>

      <main className="main-container">
        {tab === "home" && (
          <div>
            <div className="hero">
              <h1>
                Dijital Hafıza <span className="accent-word">Dedektifi</span>
              </h1>
              <p>Notlarının izini sür, kaybolan bilgileri yeniden bul.</p>
            </div>

            <form
              className="pill-search"
              onSubmit={(e) => {
                e.preventDefault();
                if (!homeQuery.trim()) return;
                setPendingSearch(homeQuery.trim());
                setTab("search");
              }}
            >
              <Search size={18} color="var(--rose)" />
              <input
                value={homeQuery}
                onChange={(e) => setHomeQuery(e.target.value)}
                placeholder="Hatırladığın bir ipucunu yaz..."
              />
              <button type="submit" className="btn btn-primary btn-pill">
                Ara →
              </button>
            </form>

            <div className="chips-row">
              {["uygun fiyatlı kafe", "vize çalışma notu", "sqlite arama", "proje fikri"].map((ex) => (
                <button
                  key={ex}
                  type="button"
                  className="chip"
                  onClick={() => {
                    setPendingSearch(ex);
                    setTab("search");
                  }}
                >
                  {ex}
                </button>
              ))}
            </div>

            <div className="grid-3">
              <div className="card" style={{ cursor: "pointer" }} onClick={() => setTab("search")}>
                <div style={{ fontWeight: 700, marginBottom: 4 }}>🔍 Akıllı Arama</div>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  Doğal dil ile notlarında anlamsal eşleşmeler bul.
                </div>
              </div>
              <div
                className="card"
                style={{ cursor: "pointer" }}
                onClick={() => {
                  setOpenAddOnMemory(true);
                  setTab("memory");
                }}
              >
                <div style={{ fontWeight: 700, marginBottom: 4 }}>
                  <PlusCircle size={15} style={{ verticalAlign: "middle" }} /> İçerik Ekle
                </div>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  Ekran görüntüsü (OCR), not veya web bağlantısı kaydet.
                </div>
              </div>
              <div className="card" style={{ cursor: "pointer" }} onClick={() => setTab("draw")}>
                <div style={{ fontWeight: 700, marginBottom: 4 }}>🎨 Çizim Defterim</div>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                  Boş sayfada çiz, PNG indir ve hafızana ekle.
                </div>
              </div>
            </div>

            <div className="grid-2">
              <div className="notebook">
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                  <strong className="serif" style={{ fontSize: 18 }}>
                    📌 Son Eklenenler
                  </strong>
                  <button
                    type="button"
                    style={{ background: "none", border: "none", color: "#7A2B34", fontWeight: 700, cursor: "pointer" }}
                    onClick={() => setTab("memory")}
                  >
                    Tümünü Gör →
                  </button>
                </div>
                {recent.length === 0 ? (
                  <p style={{ fontSize: 13, color: "var(--ink-muted)" }}>
                    Henüz kayıt yok. İçerik Ekle veya Çizim Defterim ile başla!
                  </p>
                ) : (
                  recent.map((it) => (
                    <div key={it.id} className="notebook-row" onClick={() => setTab("memory")}>
                      <span style={{ fontWeight: 600, fontSize: 14, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {it.title}
                      </span>
                      <span style={{ fontSize: 12, color: "var(--ink-muted)", whiteSpace: "nowrap" }}>
                        {it.record_date} ↗
                      </span>
                    </div>
                  ))
                )}
              </div>

              <div className="card">
                <h3 className="serif" style={{ marginTop: 0, marginBottom: 12 }}>
                  📊 Kayıt İstatistikleri
                </h3>
                <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                  <svg width="106" height="106" viewBox="0 0 118 118">
                    <circle cx="59" cy="59" r="44" fill="none" stroke="rgba(160,120,120,0.18)" strokeWidth="11" />
                    <circle
                      cx="59"
                      cy="59"
                      r="44"
                      fill="none"
                      stroke="#9B3D47"
                      strokeWidth="11"
                      strokeLinecap="round"
                      strokeDasharray={totalCount > 0 ? "210 66" : "36 240"}
                      transform="rotate(-90 59 59)"
                    />
                    <text x="59" y="56" textAnchor="middle" fill="currentColor" fontSize="24" fontWeight="700">
                      {totalCount}
                    </text>
                    <text x="59" y="74" textAnchor="middle" fill="var(--text-muted)" fontSize="11">
                      Toplam
                    </text>
                  </svg>
                  <div style={{ flex: 1, fontSize: 13, display: "grid", gap: 6 }}>
                    <div>🖼️ Ekran Görüntüsü: <strong>{counts.screenshot}</strong></div>
                    <div>📝 Kısa Not: <strong>{counts.note}</strong></div>
                    <div>🔗 Web Bağlantısı: <strong>{counts.link}</strong></div>
                    <div>🎨 Çizim: <strong>{counts.drawing}</strong></div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {tab === "memory" && (
          <MemoryView
            refreshKey={refreshKey}
            initialOpenAdd={openAddOnMemory}
            onChanged={() => {
              setOpenAddOnMemory(false);
              setRefreshKey((k) => k + 1);
            }}
          />
        )}

        {tab === "search" && <SearchView initialQuery={pendingSearch} />}

        {tab === "draw" && <DrawingNotebook onSaved={() => setRefreshKey((k) => k + 1)} />}

        {tab === "profile" && (
          <ProfileView user={user} onUserChange={setUser} onLogout={handleLogout} />
        )}
      </main>

      <nav className="bottom-nav" aria-label="Ana menü">
        <button
          type="button"
          className={`nav-btn ${tab === "home" ? "active" : ""}`}
          onClick={() => setTab("home")}
        >
          <Home size={20} />
          <span>Ana Sayfa</span>
        </button>
        <button
          type="button"
          className={`nav-btn ${tab === "memory" ? "active" : ""}`}
          onClick={() => {
            setOpenAddOnMemory(false);
            setTab("memory");
          }}
        >
          <FolderOpen size={20} />
          <span>Hafızam</span>
        </button>
        <button
          type="button"
          className={`nav-btn ${tab === "search" ? "active" : ""}`}
          onClick={() => setTab("search")}
        >
          <Search size={20} />
          <span>Ara</span>
        </button>
        <button
          type="button"
          className={`nav-btn ${tab === "draw" ? "active" : ""}`}
          onClick={() => setTab("draw")}
        >
          <PenTool size={20} />
          <span>Çizim</span>
        </button>
        <button
          type="button"
          className={`nav-btn ${tab === "profile" ? "active" : ""}`}
          onClick={() => setTab("profile")}
        >
          <User size={20} />
          <span>Profilim</span>
        </button>
      </nav>
    </div>
  );
};
