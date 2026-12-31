import React, { useState } from "react";
import {
  Download,
  Image as ImageIcon,
  LogOut,
  Monitor,
  Moon,
  RotateCcw,
  Save,
  Server,
  Sun,
  Trash2,
  User,
} from "lucide-react";
import { api, getApiBase, setApiBase } from "../api";
import type { BgType, ThemeMode, UserProfile } from "../types";

interface ProfileViewProps {
  user: UserProfile;
  onUserChange: (u: UserProfile) => void;
  onLogout: () => void;
}

export const PRESET_BACKGROUNDS: Array<{ id: string; label: string; preview: string }> = [
  { id: "noir-desk", label: "Noir Dedektif Masası", preview: 'url("./noir_bg.jpg")' },
  {
    id: "midnight-library",
    label: "Gece Kütüphanesi",
    preview: "linear-gradient(145deg, #0F1324 0%, #1B1E36 55%, #12111D 100%)",
  },
  {
    id: "warm-parchment",
    label: "Sıcak Parşömen",
    preview: "linear-gradient(145deg, #F3EAE0 0%, #E7D8C5 100%)",
  },
  {
    id: "emerald-study",
    label: "Zümrüt Çalışma",
    preview: "linear-gradient(145deg, #0D1F1B 0%, #14332C 55%, #0B1412 100%)",
  },
  {
    id: "minimal-slate",
    label: "Minimalist Arduvaz",
    preview: "linear-gradient(145deg, #161922 0%, #232836 100%)",
  },
];

const SOLID_COLORS = ["#120C0D", "#151A26", "#101E1A", "#26181A", "#F6F1EA", "#EAEFF5"];

const GRADIENTS = [
  { label: "Kızıl Gece", value: "linear-gradient(135deg, #1A0E10 0%, #3E1820 55%, #120C0D 100%)" },
  { label: "Derin Okyanus", value: "linear-gradient(135deg, #0D1B2A 0%, #1B263B 55%, #0B1320 100%)" },
  { label: "Zümrüt Orman", value: "linear-gradient(135deg, #0D1F1B 0%, #184037 55%, #0A1412 100%)" },
  { label: "Sıcak Parşömen", value: "linear-gradient(135deg, #F4ECE1 0%, #E3D2BE 100%)" },
];

export const ProfileView: React.FC<ProfileViewProps> = ({ user, onUserChange, onLogout }) => {
  const [fullName, setFullName] = useState(user.full_name);
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [newPw2, setNewPw2] = useState("");
  const [delPw, setDelPw] = useState("");
  const [serverUrl, setServerUrl] = useState(getApiBase());
  const [bgTab, setBgTab] = useState<BgType>(user.bg_type);
  const [solidColor, setSolidColor] = useState(
    user.bg_type === "solid" && user.bg_value ? user.bg_value : "#120C0D"
  );
  const [msg, setMsg] = useState<{ kind: "success" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function saveTheme(mode: ThemeMode) {
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.updatePreferences({
        theme_mode: mode,
        bg_type: user.bg_type,
        bg_value: user.bg_value,
      });
      onUserChange(res.user);
      setMsg({ kind: "success", text: "Tema tercihiniz hesabınıza kaydedildi." });
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Kaydedilemedi." });
    } finally {
      setBusy(false);
    }
  }

  async function saveBg(bg_type: BgType, bg_value: string) {
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.updatePreferences({
        theme_mode: user.theme_mode,
        bg_type,
        bg_value,
      });
      onUserChange(res.user);
      setMsg({ kind: "success", text: "Arka plan tercihiniz güncellendi." });
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Kaydedilemedi." });
    } finally {
      setBusy(false);
    }
  }

  async function handleCustomPhoto(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.uploadBackground(file);
      onUserChange(res.user);
      setBgTab("custom");
      setMsg({ kind: "success", text: "Özel fotoğraf arka plan olarak ayarlandı." });
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Yüklenemedi." });
    } finally {
      setBusy(false);
    }
  }

  async function handleNameSave(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.updateProfile(fullName);
      onUserChange(res.user);
      setMsg({ kind: "success", text: "Profil adınız güncellendi." });
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Güncellenemedi." });
    } finally {
      setBusy(false);
    }
  }

  async function handlePwChange(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.changePassword({
        current_password: curPw,
        new_password: newPw,
        new_password_confirm: newPw2,
      });
      setMsg({ kind: "success", text: res.message });
      onLogout();
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Şifre değiştirilemedi." });
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteAccount() {
    if (!delPw) return;
    setBusy(true);
    setMsg(null);
    try {
      await api.deleteAccount(delPw);
      onLogout();
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Hesap silinemedi." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div>
        <h2 className="serif" style={{ margin: 0 }}>
          Profilim & Hesap Ayarları
        </h2>
        <p style={{ margin: "4px 0 0 0", fontSize: 13, color: "var(--text-muted)" }}>
          {user.full_name} • {user.email}
        </p>
      </div>

      {msg && (
        <div className={`alert ${msg.kind === "success" ? "alert-success" : "alert-error"}`}>
          {msg.text}
        </div>
      )}

      {/* Tema secimi */}
      <div className="card">
        <h3 className="serif" style={{ marginTop: 0, marginBottom: 10 }}>
          Tema Seçimi
        </h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8 }}>
          <button
            type="button"
            className={`btn ${user.theme_mode === "dark" ? "btn-primary" : ""}`}
            onClick={() => saveTheme("dark")}
            disabled={busy}
          >
            <Moon size={15} /> Koyu
          </button>
          <button
            type="button"
            className={`btn ${user.theme_mode === "light" ? "btn-primary" : ""}`}
            onClick={() => saveTheme("light")}
            disabled={busy}
          >
            <Sun size={15} /> Açık
          </button>
          <button
            type="button"
            className={`btn ${user.theme_mode === "system" ? "btn-primary" : ""}`}
            onClick={() => saveTheme("system")}
            disabled={busy}
          >
            <Monitor size={15} /> Sistem
          </button>
        </div>
      </div>

      {/* Ozel Arka Plan */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <h3 className="serif" style={{ margin: 0 }}>
            Özel Arka Plan
          </h3>
          <button
            type="button"
            className="btn"
            style={{ minHeight: 34, fontSize: 12 }}
            onClick={() => {
              setBgTab("default");
              saveBg("default", "");
            }}
            disabled={busy}
          >
            <RotateCcw size={13} /> Varsayılan
          </button>
        </div>

        <div className="chips-row" style={{ justifyContent: "flex-start", marginBottom: 12, marginTop: 0 }}>
          {(["preset", "solid", "gradient", "custom"] as BgType[]).map((t) => (
            <button
              key={t}
              type="button"
              className={`chip ${bgTab === t ? "active" : ""}`}
              onClick={() => setBgTab(t)}
            >
              {t === "preset"
                ? "Hazır Galeri"
                : t === "solid"
                  ? "Düz Renk"
                  : t === "gradient"
                    ? "Gradient"
                    : "Fotoğraf Seç"}
            </button>
          ))}
        </div>

        {bgTab === "preset" && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(120px, 1fr))", gap: 8 }}>
            {PRESET_BACKGROUNDS.map((p) => (
              <button
                key={p.id}
                type="button"
                className="btn"
                style={{
                  flexDirection: "column",
                  padding: 8,
                  borderColor: user.bg_value === p.id ? "var(--rose)" : undefined,
                }}
                onClick={() => saveBg("preset", p.id)}
              >
                <div
                  style={{
                    width: "100%",
                    height: 44,
                    borderRadius: 8,
                    background: p.preview,
                    backgroundSize: "cover",
                  }}
                />
                <span style={{ fontSize: 11 }}>{p.label}</span>
              </button>
            ))}
          </div>
        )}

        {bgTab === "solid" && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
            {SOLID_COLORS.map((hex) => (
              <button
                key={hex}
                type="button"
                className={`swatch ${user.bg_value === hex ? "active" : ""}`}
                style={{ background: hex, width: 34, height: 34 }}
                onClick={() => {
                  setSolidColor(hex);
                  saveBg("solid", hex);
                }}
              />
            ))}
            <input
              type="color"
              value={solidColor}
              onChange={(e) => setSolidColor(e.target.value)}
              style={{ width: 36, height: 36, border: "none", background: "none" }}
            />
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => saveBg("solid", solidColor)}
            >
              Rengi Uygula
            </button>
          </div>
        )}

        {bgTab === "gradient" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            {GRADIENTS.map((g) => (
              <button
                key={g.label}
                type="button"
                className="btn"
                style={{ flexDirection: "column", padding: 8 }}
                onClick={() => saveBg("gradient", g.value)}
              >
                <div style={{ width: "100%", height: 38, borderRadius: 8, background: g.value }} />
                <span style={{ fontSize: 12 }}>{g.label}</span>
              </button>
            ))}
          </div>
        )}

        {bgTab === "custom" && (
          <div>
            <label className="btn btn-primary" style={{ width: "100%" }}>
              <ImageIcon size={16} /> Telefondan / Bilgisayardan Fotoğraf Seç
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleCustomPhoto}
                style={{ display: "none" }}
              />
            </label>
          </div>
        )}
      </div>

      {/* Profil & Sifre */}
      <form className="card" onSubmit={handleNameSave}>
        <h3 className="serif" style={{ marginTop: 0 }}>
          <User size={16} /> Profil Bilgileri
        </h3>
        <div className="field">
          <label>Ad Soyad</label>
          <input className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          <Save size={15} /> Adı Güncelle
        </button>
      </form>

      <form className="card" onSubmit={handlePwChange}>
        <h3 className="serif" style={{ marginTop: 0 }}>
          Şifre Değiştir
        </h3>
        <div className="field">
          <label>Mevcut Şifre</label>
          <input className="input" type="password" value={curPw} onChange={(e) => setCurPw(e.target.value)} required />
        </div>
        <div className="field">
          <label>Yeni Şifre (en az 8 karakter)</label>
          <input className="input" type="password" value={newPw} onChange={(e) => setNewPw(e.target.value)} required minLength={8} />
        </div>
        <div className="field">
          <label>Yeni Şifre Tekrar</label>
          <input className="input" type="password" value={newPw2} onChange={(e) => setNewPw2(e.target.value)} required minLength={8} />
        </div>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          Şifremi Güncelle
        </button>
      </form>

      {/* Veri Disa Aktarma & Sunucu */}
      <div className="card">
        <h3 className="serif" style={{ marginTop: 0 }}>
          Gizlilik, Dışa Aktarma ve Sunucu
        </h3>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 12 }}>
          <button type="button" className="btn" onClick={() => api.downloadExport("json")}>
            <Download size={15} /> JSON İndir
          </button>
          <button type="button" className="btn" onClick={() => api.downloadExport("zip")}>
            <Download size={15} /> ZIP İndir
          </button>
        </div>

        <div className="field">
          <label>
            <Server size={13} /> Backend Sunucu Adresi (HTTPS)
          </label>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              className="input"
              value={serverUrl}
              onChange={(e) => setServerUrl(e.target.value)}
              placeholder="https://sunucunuz.com"
            />
            <button
              type="button"
              className="btn"
              onClick={() => {
                setApiBase(serverUrl);
                setMsg({ kind: "success", text: "Sunucu adresi kaydedildi." });
              }}
            >
              Kaydet
            </button>
          </div>
        </div>

        <button type="button" className="btn" style={{ width: "100%", marginTop: 6 }} onClick={onLogout}>
          <LogOut size={15} /> Çıkış Yap
        </button>
      </div>

      {/* Tehlike bolgesi */}
      <div className="card" style={{ borderColor: "rgba(217, 83, 79, 0.5)" }}>
        <h3 className="serif" style={{ marginTop: 0, color: "var(--danger)" }}>
          Hesabı Kalıcı Olarak Sil
        </h3>
        <p style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 0 }}>
          Tüm kayıtlarınız, çizimleriniz ve yüklediğiniz görseller geri döndürülemez biçimde silinir.
        </p>
        <div className="field">
          <label>Onay için mevcut şifrenizi girin</label>
          <input
            className="input"
            type="password"
            value={delPw}
            onChange={(e) => setDelPw(e.target.value)}
            placeholder="Şifreniz"
          />
        </div>
        <button
          type="button"
          className="btn btn-danger"
          disabled={!delPw || busy}
          onClick={handleDeleteAccount}
        >
          <Trash2 size={15} /> Hesabımı Kalıcı Sil
        </button>
      </div>
    </div>
  );
};
