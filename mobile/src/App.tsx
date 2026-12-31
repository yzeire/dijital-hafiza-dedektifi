import React, { useEffect, useMemo, useState } from "react";
import { FolderOpen, Home, LogIn, Monitor, Moon, PenTool, PlusCircle, Search, Sun, User, UserPlus } from "lucide-react";
import { api, buildMediaUrl, getToken, setToken } from "./api";
import { AuthScreen } from "./components/AuthScreen";
import { DrawingNotebook } from "./components/DrawingNotebook";
import { MemoryView } from "./components/MemoryView";
import { PRESET_BACKGROUNDS, ProfileView } from "./components/ProfileView";
import { SearchView } from "./components/SearchView";
import { DEMO_ITEMS, DEMO_STATS } from "./demoData";
import type { BgType, MemoryItem, StatsResponse, TabKey, ThemeMode, UserProfile } from "./types";

const GUEST_PREFS_KEY = "dhd_guest_prefs";

interface GuestPrefs {
  theme_mode: ThemeMode;
  bg_type: BgType;
  bg_value: string;
}

function loadGuestPrefs(): GuestPrefs {
  try {
    const raw = localStorage.getItem(GUEST_PREFS_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<GuestPrefs>;
      return {
        theme_mode: parsed.theme_mode === "light" || parsed.theme_mode === "system" ? parsed.theme_mode : "dark",
        bg_type: parsed.bg_type ?? "default",
        bg_value: parsed.bg_value ?? "",
      };
    }
  } catch {
    // ignore
  }
  return { theme_mode: "dark", bg_type: "default", bg_value: "" };
}

function resolveTheme(mode: ThemeMode): "dark" | "light" {
  if (mode === "light" || mode === "dark") return mode;
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches
    ? "light"
    : "dark";
}

function buildBgStyle(prefs: {
  bg_type: BgType;
  bg_value: string;
  has_custom_bg?: boolean;
  updated_at?: string;
}): React.CSSProperties {
  if (prefs.bg_type === "solid" && prefs.bg_value) {
    return { backgroundColor: prefs.bg_value, backgroundImage: "none" };
  }
  if (prefs.bg_type === "gradient" && prefs.bg_value) {
    return { backgroundImage: prefs.bg_value };
  }
  if (prefs.bg_type === "preset" && prefs.bg_value) {
    const found = PRESET_BACKGROUNDS.find((p) => p.id === prefs.bg_value);
    if (found) {
      return found.preview.startsWith("url(")
        ? { backgroundImage: `var(--scrim), ${found.preview}` }
        : { backgroundImage: found.preview };
    }
  }
  if (prefs.bg_type === "custom" && prefs.has_custom_bg) {
    const url = buildMediaUrl(`/api/media/background?v=${encodeURIComponent(prefs.updated_at || "")}`);
    if (url) return { backgroundImage: `var(--scrim), url("${url}")` };
  }
  return { backgroundImage: `var(--scrim), url("./noir_bg.jpg")` };
}

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [guestPrefs, setGuestPrefs] = useState<GuestPrefs>(() => loadGuestPrefs());
  const [booting, setBooting] = useState(true);
  const [tab, setTab] = useState<TabKey>("home");
  const [pendingSearch, setPendingSearch] = useState("");
  const [homeQuery, setHomeQuery] = useState("");
  const [openAddOnMemory, setOpenAddOnMemory] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [recent, setRecent] = useState<MemoryItem[]>([]);
  const [stats, setStats] = useState<StatsResponse | null>(null);

  // Ust cubuktan veya yazma islemlerinden acilan giris/kayit penceresi
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authModalMode, setAuthModalMode] = useState<"login" | "register" | "forgot">("login");
  const [authModalReason, setAuthModalReason] = useState<string | null>(null);

  function openAuth(mode: "login" | "register" | "forgot" = "login", reason: string | null = null) {
    setAuthModalMode(mode);
    setAuthModalReason(reason);
    setAuthModalOpen(true);
  }

  function updateGuestPrefs(next: Partial<GuestPrefs>) {
    setGuestPrefs((prev) => {
      const merged = { ...prev, ...next };
      try {
        localStorage.setItem(GUEST_PREFS_KEY, JSON.stringify(merged));
      } catch {
        // ignore
      }
      return merged;
    });
  }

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
    if (!user) {
      setRecent(DEMO_ITEMS);
      setStats(DEMO_STATS);
      return;
    }
    Promise.all([api.listItems({ limit: 4 }), api.stats()])
      .then(([itemsRes, statsRes]) => {
        setRecent(itemsRes.items);
        setStats(statsRes);
      })
      .catch(() => {});
  }, [user, refreshKey]);

  const effectiveTheme = useMemo(
    () => resolveTheme(user ? user.theme_mode : guestPrefs.theme_mode),
    [user, guestPrefs.theme_mode]
  );

  if (booting) {
    return (
      <div className="app-shell" data-theme="dark" style={{ justifyContent: "center", alignItems: "center" }}>
        <p className="serif">Dijital Hafıza Dedektifi yükleniyor...</p>
      </div>
    );
  }

  const isGuest = !user;
  const activeBgStyle = buildBgStyle(user ?? guestPrefs);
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
    <div className="app-shell" data-theme={effectiveTheme} style={activeBgStyle}>
      <header className="topbar">
        <div className="brand-row" style={{ cursor: "pointer" }} onClick={() => setTab("home")}>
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
        {user ? (
          <button
            type="button"
            className="btn btn-pill"
            style={{ minHeight: 34, padding: "4px 12px", fontSize: 12 }}
            onClick={() => setTab("profile")}
          >
            <User size={14} /> {user.full_name}
          </button>
        ) : (
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <button
              type="button"
              className="btn btn-primary btn-pill"
              style={{ minHeight: 34, padding: "4px 12px", fontSize: 12 }}
              onClick={() => openAuth("login")}
            >
              <LogIn size={14} /> Giriş Yap
            </button>
            <button
              type="button"
              className="btn btn-pill"
              style={{ minHeight: 34, padding: "4px 12px", fontSize: 12 }}
              onClick={() => openAuth("register")}
            >
              <UserPlus size={14} /> Kayıt Ol
            </button>
          </div>
        )}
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
                  if (isGuest) {
                    openAuth(
                      "login",
                      "Kendi ekran görüntünü, notunu veya bağlantını kaydetmek için giriş yap veya hesap oluştur."
                    );
                    return;
                  }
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
            isGuest={isGuest}
            onRequireAuth={(reason) => openAuth("login", reason)}
            onChanged={() => {
              setOpenAddOnMemory(false);
              setRefreshKey((k) => k + 1);
            }}
          />
        )}

        {tab === "search" && <SearchView initialQuery={pendingSearch} isGuest={isGuest} />}

        {tab === "draw" && (
          <DrawingNotebook
            isGuest={isGuest}
            onRequireAuth={(reason) => openAuth("login", reason)}
            onSaved={() => setRefreshKey((k) => k + 1)}
          />
        )}

        {tab === "profile" &&
          (user ? (
            <ProfileView user={user} onUserChange={setUser} onLogout={handleLogout} />
          ) : (
            <div style={{ display: "grid", gap: 14 }}>
              <div className="card">
                <h2 className="serif" style={{ marginTop: 0, marginBottom: 6 }}>
                  Misafir Önizleme Modu
                </h2>
                <p style={{ marginTop: 0, fontSize: 13, color: "var(--text-muted)" }}>
                  Uygulamayı giriş yapmadan keşfediyorsun. Kendi kişisel hafızanı oluşturmak,
                  kayıtlarını ve çizimlerini web ile Android arasında senkronize etmek için giriş yapabilirsin.
                </p>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-primary btn-pill" onClick={() => openAuth("login")}>
                    <LogIn size={15} /> Giriş Yap
                  </button>
                  <button type="button" className="btn btn-pill" onClick={() => openAuth("register")}>
                    <UserPlus size={15} /> Yeni Hesap Oluştur
                  </button>
                </div>
              </div>

              <div className="card">
                <h3 className="serif" style={{ marginTop: 0, marginBottom: 10 }}>
                  Tema Önizlemesi
                </h3>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8 }}>
                  {(
                    [
                      { k: "dark", l: "Koyu", Icon: Moon },
                      { k: "light", l: "Açık", Icon: Sun },
                      { k: "system", l: "Sistem", Icon: Monitor },
                    ] as const
                  ).map(({ k, l, Icon }) => (
                    <button
                      key={k}
                      type="button"
                      className={`btn ${guestPrefs.theme_mode === k ? "btn-primary" : ""}`}
                      onClick={() => updateGuestPrefs({ theme_mode: k })}
                    >
                      <Icon size={15} /> {l}
                    </button>
                  ))}
                </div>
              </div>

              <div className="card">
                <h3 className="serif" style={{ marginTop: 0, marginBottom: 10 }}>
                  Arka Plan Galerisi
                </h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(130px, 1fr))", gap: 8 }}>
                  {PRESET_BACKGROUNDS.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className="btn"
                      style={{
                        flexDirection: "column",
                        alignItems: "stretch",
                        padding: 8,
                        borderColor:
                          guestPrefs.bg_type === "preset" && guestPrefs.bg_value === p.id
                            ? "var(--rose)"
                            : undefined,
                      }}
                      onClick={() => updateGuestPrefs({ bg_type: "preset", bg_value: p.id })}
                    >
                      <div
                        style={{
                          height: 44,
                          borderRadius: 8,
                          backgroundImage: p.preview,
                          backgroundSize: "cover",
                          backgroundPosition: "center",
                        }}
                      />
                      <span style={{ fontSize: 11 }}>{p.label}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ))}
      </main>

      {authModalOpen && (
        <AuthScreen
          initialMode={authModalMode}
          reason={authModalReason}
          onClose={() => {
            setAuthModalOpen(false);
            setAuthModalReason(null);
          }}
          onAuthenticated={(u) => {
            setUser(u);
            setAuthModalOpen(false);
            setAuthModalReason(null);
          }}
        />
      )}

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
