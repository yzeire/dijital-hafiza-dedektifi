import React, { useState } from "react";
import { Capacitor } from "@capacitor/core";
import { Lock, Mail, Server, UserPlus, LogIn, HelpCircle } from "lucide-react";
import { api, getApiBase, setApiBase, setToken } from "../api";
import type { UserProfile } from "../types";

interface AuthScreenProps {
  onAuthenticated: (user: UserProfile) => void;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [serverUrl, setServerUrl] = useState(getApiBase());
  const [showServer, setShowServer] = useState(Capacitor.isNativePlatform());
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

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

        <div className="card">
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
                <label>Backend API Adresi (Örn: https://sunucunuz.com veya http://10.0.2.2:8000)</label>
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
      </div>
    </div>
  );
};
