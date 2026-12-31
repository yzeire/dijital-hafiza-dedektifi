import React, { useEffect, useState } from "react";
import { Capacitor } from "@capacitor/core";
import { HelpCircle, Lock, LogIn, Mail, Server, Sparkles, UserPlus, X } from "lucide-react";
import { api, getApiBase, setApiBase, setToken } from "../api";
import type { UserProfile } from "../types";

interface AuthScreenProps {
  onAuthenticated: (user: UserProfile) => void;
  initialMode?: "login" | "register" | "forgot";
  reason?: string | null;
  onClose?: () => void;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({
  onAuthenticated,
  initialMode = "login",
  reason = null,
  onClose,
}) => {
  const [mode, setMode] = useState<"login" | "register" | "forgot">(initialMode);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [serverUrl, setServerUrl] = useState(getApiBase());
  const [showServer, setShowServer] = useState(Capacitor.isNativePlatform());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  useEffect(() => {
    setMode(initialMode);
  }, [initialMode]);

  const deviceLabel = Capacitor.isNativePlatform() ? "android-app" : "web-app";

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setApiBase(serverUrl);
    setLoading(true);
    try {
      if (mode === "login") {
        const res = await api.login({ email, password, device_label: deviceLabel });
        setToken(res.token);
        onAuthenticated(res.user);
      } else if (mode === "register") {
        const res = await api.register({
          full_name: fullName,
          email,
          password,
          password_confirm: passwordConfirm,
          device_label: deviceLabel,
        });
        setToken(res.token);
        onAuthenticated(res.user);
      } else {
        const res = await api.forgotPassword(email || "kullanici@ornek.com");
        setInfo(res.message);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "İşlem tamamlanamadı.");
    } finally {
      setLoading(false);
    }
  }

  function fillDemoAccount() {
    setMode("login");
    setEmail("demo@dijitalhafiza.com");
    setPassword("Dedektif2026!");
    setError(null);
    setInfo("Hazır demo hesabı dolduruldu. Giriş Yap düğmesine tıklayabilirsiniz.");
  }

  const cardContent = (
    <div className="card" style={onClose ? { border: "none", boxShadow: "none", padding: 0, background: "transparent" } : undefined}>
      {onClose && (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <div>
            <h2 className="serif" style={{ margin: 0, fontSize: 20 }}>
              Hesabına Giriş Yap
            </h2>
            <p style={{ margin: "2px 0 0 0", fontSize: 12, color: "var(--text-muted)" }}>
              Kişisel hafızana web ve Android üzerinden güvenle eriş.
            </p>
          </div>
          <button type="button" className="btn" onClick={onClose} aria-label="Kapat">
            <X size={16} />
          </button>
        </div>
      )}

      {reason && <div className="alert alert-info">{reason}</div>}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6, marginBottom: 16 }}>
        <button
          type="button"
          className={`btn ${mode === "login" ? "btn-primary" : ""}`}
          onClick={() => {
            setMode("login");
            setError(null);
            setInfo(null);
          }}
        >
          <LogIn size={15} /> Giriş
        </button>
        <button
          type="button"
          className={`btn ${mode === "register" ? "btn-primary" : ""}`}
          onClick={() => {
            setMode("register");
            setError(null);
            setInfo(null);
          }}
        >
          <UserPlus size={15} /> Kayıt
        </button>
        <button
          type="button"
          className={`btn ${mode === "forgot" ? "btn-primary" : ""}`}
          onClick={() => {
            setMode("forgot");
            setError(null);
            setInfo(null);
          }}
        >
          <HelpCircle size={15} /> Şifremi Unuttum
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {info && <div className="alert alert-info">{info}</div>}

      <form onSubmit={handleSubmit}>
        {mode === "register" && (
          <div className="field">
            <label>Ad Soyad</label>
            <input
              className="input"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Beyza Betül Demir"
              required
            />
          </div>
        )}

        <div className="field">
          <label>
            <Mail size={13} style={{ verticalAlign: "middle" }} /> E-posta
          </label>
          <input
            className="input"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="ornek@eposta.com"
            required
          />
        </div>

        {mode !== "forgot" && (
          <div className="field">
            <label>
              <Lock size={13} style={{ verticalAlign: "middle" }} /> Şifre
            </label>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "En az 8 karakter" : "Şifreniz"}
              required
              minLength={mode === "register" ? 8 : 1}
            />
          </div>
        )}

        {mode === "register" && (
          <div className="field">
            <label>Şifre Tekrar</label>
            <input
              className="input"
              type="password"
              value={passwordConfirm}
              onChange={(e) => setPasswordConfirm(e.target.value)}
              placeholder="Şifrenizi tekrar girin"
              required
              minLength={8}
            />
          </div>
        )}

        <button
          type="submit"
          className="btn btn-primary btn-pill"
          style={{ width: "100%", marginTop: 6 }}
          disabled={loading}
        >
          {loading
            ? "İşleniyor..."
            : mode === "login"
              ? "Giriş Yap"
              : mode === "register"
                ? "Yeni Hesap Oluştur"
                : "Durumu Sorgula"}
        </button>
      </form>

      {mode === "login" && (
        <button
          type="button"
          className="btn"
          style={{ width: "100%", marginTop: 8, fontSize: 12 }}
          onClick={fillDemoAccount}
        >
          <Sparkles size={14} /> Hazır Demo Hesabını Doldur (demo@dijitalhafiza.com)
        </button>
      )}

      <div style={{ marginTop: 14, borderTop: "1px solid var(--border)", paddingTop: 10 }}>
        <button
          type="button"
          className="btn"
          style={{ width: "100%", fontSize: 12 }}
          onClick={() => setShowServer((v) => !v)}
        >
          <Server size={14} /> Sunucu Bağlantı Ayarı (HTTPS)
        </button>
        {showServer && (
          <div className="field" style={{ marginTop: 10 }}>
            <label>Backend API Adresi (Örn: https://dijital-hafiza-dedektifi.vercel.app)</label>
            <input
              className="input"
              value={serverUrl}
              onChange={(e) => {
                setServerUrl(e.target.value);
                setApiBase(e.target.value);
              }}
              placeholder="Boş bırakırsanız mevcut sunucu kullanılır"
            />
          </div>
        )}
      </div>
    </div>
  );

  if (onClose) {
    return (
      <div className="modal-backdrop" onClick={onClose}>
        <div className="modal-card" style={{ maxWidth: 460 }} onClick={(e) => e.stopPropagation()}>
          {cardContent}
        </div>
      </div>
    );
  }

  return (
    <div
      className="app-shell"
      data-theme="dark"
      style={{
        backgroundImage: `var(--scrim), url("./noir_bg.jpg")`,
        paddingBottom: 24,
        justifyContent: "center",
      }}
    >
      <div className="main-container" style={{ maxWidth: 460 }}>
        <div className="hero">
          <h1>
            Dijital Hafıza <span className="accent-word">Dedektifi</span>
          </h1>
          <p>Kişisel dijital hafızanıza web ve Android üzerinden güvenle erişin.</p>
        </div>
        {cardContent}
      </div>
    </div>
  );
};
