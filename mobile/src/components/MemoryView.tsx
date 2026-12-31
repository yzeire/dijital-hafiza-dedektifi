import React, { useEffect, useState } from "react";
import { Download, Edit3, Globe, Image as ImageIcon, Plus, ScanText, Trash2, X } from "lucide-react";
import { api, buildMediaUrl } from "../api";
import { DEMO_ITEMS } from "../demoData";
import type { ItemType, MemoryItem } from "../types";

interface MemoryViewProps {
  refreshKey: number;
  onChanged: () => void;
  initialOpenAdd?: boolean;
  isGuest?: boolean;
  onRequireAuth?: (reason: string) => void;
}

const TYPE_LABELS: Record<ItemType, string> = {
  screenshot: "Ekran Görüntüsü",
  note: "Kısa Not",
  link: "Web Bağlantısı",
  drawing: "Çizim",
};

export const MemoryView: React.FC<MemoryViewProps> = ({
  refreshKey,
  onChanged,
  initialOpenAdd,
  isGuest = false,
  onRequireAuth,
}) => {
  const [items, setItems] = useState<MemoryItem[]>([]);
  const [filterType, setFilterType] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<MemoryItem | null>(null);
  const [editing, setEditing] = useState(false);

  // Yeni kayit modal
  const [showAdd, setShowAdd] = useState(Boolean(initialOpenAdd));
  const [addKind, setAddKind] = useState<"screenshot" | "note" | "link">("screenshot");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [url, setUrl] = useState("");
  const [note, setNote] = useState("");
  const [tagsRaw, setTagsRaw] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [ocrText, setOcrText] = useState("");
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrMeta, setOcrMeta] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  // Duzenleme alanlari
  const [eTitle, setETitle] = useState("");
  const [eContent, setEContent] = useState("");
  const [eNote, setENote] = useState("");
  const [eTags, setETags] = useState("");
  const [eOcr, setEOcr] = useState("");

  async function load() {
    if (isGuest) {
      const filtered = filterType
        ? DEMO_ITEMS.filter((it) => it.item_type === filterType)
        : DEMO_ITEMS;
      setItems(filtered);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const res = await api.listItems({ item_type: filterType || undefined, limit: 100 });
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [filterType, refreshKey, isGuest]);

  async function handleFileSelect(f: File | null) {
    setFile(f);
    setOcrText("");
    setOcrMeta(null);
    if (!f) return;
    setOcrLoading(true);
    try {
      const res = await api.ocrPreview(f, "easyocr");
      setOcrText(res.ocr.text);
      setOcrMeta(
        `${res.ocr.engine.toUpperCase()} • %${Math.round(res.ocr.confidence * 100)}` +
          (res.ocr.warning ? ` • ${res.ocr.warning}` : "")
      );
    } catch (err) {
      setOcrMeta(err instanceof Error ? err.message : "OCR önizleme alınamadı.");
    } finally {
      setOcrLoading(false);
    }
  }

  async function handleFetchLink() {
    if (!url.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.linkPreview(url.trim());
      if (res.ok) {
        if (res.title) setTitle(res.title);
        if (res.description) setContent(res.description);
      } else if (res.error) {
        setMsg(res.error);
      }
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Bağlantı özeti çekilemedi.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    const tags = tagsRaw
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    try {
      if (addKind === "note") {
        await api.createNote({ title, content_text: content, user_note: note, tags });
      } else if (addKind === "link") {
        await api.createLink({
          title,
          source_url: url,
          content_text: content,
          user_note: note,
          tags,
        });
      } else {
        if (!file) throw new Error("Lütfen bir ekran görüntüsü seçin.");
        await api.createScreenshot({
          file,
          title,
          user_note: note,
          tags: tagsRaw,
          ocr_text_override: ocrText,
        });
      }
      setShowAdd(false);
      setTitle("");
      setContent("");
      setUrl("");
      setNote("");
      setTagsRaw("");
      setFile(null);
      setOcrText("");
      setOcrMeta(null);
      await load();
      onChanged();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Kayıt eklenemedi.");
    } finally {
      setBusy(false);
    }
  }

  function startEdit(item: MemoryItem) {
    setETitle(item.title);
    setEContent(item.content_text);
    setENote(item.user_note);
    setETags(item.tags.join(", "));
    setEOcr(item.ocr?.text || "");
    setEditing(true);
  }

  async function handleSaveEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setBusy(true);
    try {
      const res = await api.updateItem(selected.id, {
        title: eTitle,
        content_text: eContent,
        user_note: eNote,
        record_date: selected.record_date,
        tags: eTags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        ocr_text: selected.item_type === "screenshot" ? eOcr : null,
      });
      setSelected(res.item);
      setEditing(false);
      await load();
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(id: number) {
    if (isGuest) {
      onRequireAuth?.("Kayıtları düzenlemek veya silmek için giriş yapmalısın.");
      return;
    }
    setBusy(true);
    try {
      await api.deleteItem(id);
      setSelected(null);
      await load();
      onChanged();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 12 }}>
        <div>
          <h2 className="serif" style={{ margin: 0 }}>
            {isGuest ? "Örnek Hafıza Önizlemesi" : "Kişisel Hafızam"}
          </h2>
          <p style={{ margin: "2px 0 0 0", fontSize: 13, color: "var(--text-muted)" }}>
            {isGuest
              ? `${items.length} örnek kayıt • Kendi kayıtlarını eklemek için giriş yap`
              : `${items.length} kayıt • Yalnızca hesabınıza özel`}
          </p>
        </div>
        <button
          type="button"
          className="btn btn-primary btn-pill"
          onClick={() => {
            if (isGuest) {
              onRequireAuth?.("Kendi ekran görüntünü, notunu veya bağlantını kaydetmek için giriş yap veya hesap oluştur.");
              return;
            }
            setShowAdd(true);
          }}
        >
          <Plus size={16} /> Ekle
        </button>
      </div>

      <div className="chips-row" style={{ justifyContent: "flex-start", marginBottom: 14, marginTop: 0 }}>
        {[
          { k: "", l: "Tümü" },
          { k: "screenshot", l: "Ekran Görüntüsü" },
          { k: "note", l: "Kısa Not" },
          { k: "link", l: "Bağlantı" },
          { k: "drawing", l: "Çizim" },
        ].map((f) => (
          <button
            key={f.k}
            type="button"
            className={`chip ${filterType === f.k ? "active" : ""}`}
            onClick={() => setFilterType(f.k)}
          >
            {f.l}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card">Kayıtlar yükleniyor...</div>
      ) : items.length === 0 ? (
        <div className="card" style={{ textAlign: "center", padding: 28 }}>
          <p style={{ margin: 0, color: "var(--text-muted)" }}>
            Bu filtrede henüz kayıt yok. Sağ üstteki <strong>Ekle</strong> düğmesiyle ilk kaydını ekle.
          </p>
        </div>
      ) : (
        <div style={{ display: "grid", gap: 10 }}>
          {items.map((item) => {
            const thumb = buildMediaUrl(item.thumb_url);
            return (
              <div
                key={item.id}
                className="card"
                style={{ display: "flex", gap: 12, cursor: "pointer", alignItems: "center" }}
                onClick={() => {
                  setSelected(item);
                  setEditing(false);
                }}
              >
                {thumb && (
                  <img
                    src={thumb}
                    alt={item.title}
                    style={{
                      width: 68,
                      height: 68,
                      objectFit: "cover",
                      borderRadius: 10,
                      border: "1px solid var(--border)",
                      flexShrink: 0,
                    }}
                  />
                )}
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8, marginBottom: 4 }}>
                    <span className={`badge badge-${item.item_type}`}>{TYPE_LABELS[item.item_type]}</span>
                    <span style={{ fontSize: 11, color: "var(--text-muted)" }}>{item.record_date}</span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 15, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {item.title}
                  </div>
                  {(item.user_note || item.content_text || item.ocr?.text) && (
                    <div
                      style={{
                        fontSize: 13,
                        color: "var(--text-muted)",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                        marginTop: 2,
                      }}
                    >
                      {item.user_note || item.content_text || item.ocr?.text}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <div style={{ display: "flex", gap: 8, marginTop: 16 }}>
        <button
          type="button"
          className="btn"
          onClick={() => {
            if (isGuest) {
              onRequireAuth?.("Kişisel arşivini JSON olarak dışa aktarmak için giriş yapmalısın.");
              return;
            }
            api.downloadExport("json");
          }}
        >
          <Download size={14} /> JSON Dışa Aktar
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            if (isGuest) {
              onRequireAuth?.("Kişisel arşivini görsellerle ZIP olarak dışa aktarmak için giriş yapmalısın.");
              return;
            }
            api.downloadExport("zip");
          }}
        >
          <Download size={14} /> ZIP Dışa Aktar
        </button>
      </div>

      {/* Yeni Kayit Modal */}
      {showAdd && (
        <div className="modal-backdrop" onClick={() => setShowAdd(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 className="serif" style={{ margin: 0 }}>
                Yeni Kayıt Ekle
              </h3>
              <button type="button" className="btn" style={{ minHeight: 34 }} onClick={() => setShowAdd(false)}>
                <X size={16} />
              </button>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6, marginBottom: 12 }}>
              <button
                type="button"
                className={`btn ${addKind === "screenshot" ? "btn-primary" : ""}`}
                onClick={() => setAddKind("screenshot")}
              >
                <ImageIcon size={14} /> Görsel/OCR
              </button>
              <button
                type="button"
                className={`btn ${addKind === "note" ? "btn-primary" : ""}`}
                onClick={() => setAddKind("note")}
              >
                Not
              </button>
              <button
                type="button"
                className={`btn ${addKind === "link" ? "btn-primary" : ""}`}
                onClick={() => setAddKind("link")}
              >
                <Globe size={14} /> Bağlantı
              </button>
            </div>

            {msg && <div className="alert alert-error">{msg}</div>}

            <form onSubmit={handleCreate}>
              {addKind === "screenshot" && (
                <>
                  <div className="field">
                    <label>Ekran Görüntüsü Seç (PNG/JPG/WEBP • max 10 MB)</label>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={(e) => handleFileSelect(e.target.files?.[0] || null)}
                    />
                  </div>
                  {ocrLoading && <div className="alert alert-info">Yazılar okunuyor (OCR)...</div>}
                  {ocrMeta && (
                    <div className="alert alert-info">
                      <ScanText size={14} /> {ocrMeta}
                    </div>
                  )}
                  <div className="field">
                    <label>OCR Metni (Düzenlenebilir)</label>
                    <textarea
                      className="textarea"
                      rows={3}
                      value={ocrText}
                      onChange={(e) => setOcrText(e.target.value)}
                      placeholder="Görselden çıkarılan metin burada görünür..."
                    />
                  </div>
                </>
              )}

              {addKind === "link" && (
                <div className="field">
                  <label>Web Bağlantısı *</label>
                  <div style={{ display: "flex", gap: 6 }}>
                    <input
                      className="input"
                      value={url}
                      onChange={(e) => setUrl(e.target.value)}
                      placeholder="https://ornek.com"
                      required
                    />
                    <button type="button" className="btn" onClick={handleFetchLink} disabled={busy}>
                      Özeti Çek
                    </button>
                  </div>
                </div>
              )}

              <div className="field">
                <label>Başlık *</label>
                <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} required />
              </div>

              {addKind !== "screenshot" && (
                <div className="field">
                  <label>{addKind === "note" ? "Not İçeriği *" : "Özet / Açıklama"}</label>
                  <textarea
                    className="textarea"
                    rows={3}
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    required={addKind === "note"}
                  />
                </div>
              )}

              <div className="field">
                <label>Etiketler (virgülle)</label>
                <input className="input" value={tagsRaw} onChange={(e) => setTagsRaw(e.target.value)} placeholder="#kafe, #ders" />
              </div>

              <div className="field">
                <label>Kişisel İpucu Notu</label>
                <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
              </div>

              <button type="submit" className="btn btn-primary btn-pill" style={{ width: "100%" }} disabled={busy}>
                {busy ? "Kaydediliyor..." : "Kaydet ve İndekse Ekle"}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Kayit Detay / Duzenleme Modal */}
      {selected && (
        <div className="modal-backdrop" onClick={() => setSelected(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span className={`badge badge-${selected.item_type}`}>{TYPE_LABELS[selected.item_type]}</span>
              <button type="button" className="btn" style={{ minHeight: 34 }} onClick={() => setSelected(null)}>
                <X size={16} />
              </button>
            </div>

            {editing ? (
              <form onSubmit={handleSaveEdit}>
                <div className="field">
                  <label>Başlık</label>
                  <input className="input" value={eTitle} onChange={(e) => setETitle(e.target.value)} required />
                </div>
                {selected.item_type !== "screenshot" && selected.item_type !== "drawing" && (
                  <div className="field">
                    <label>İçerik</label>
                    <textarea className="textarea" rows={3} value={eContent} onChange={(e) => setEContent(e.target.value)} />
                  </div>
                )}
                {selected.item_type === "screenshot" && (
                  <div className="field">
                    <label>OCR Metni</label>
                    <textarea className="textarea" rows={3} value={eOcr} onChange={(e) => setEOcr(e.target.value)} />
                  </div>
                )}
                <div className="field">
                  <label>Not</label>
                  <input className="input" value={eNote} onChange={(e) => setENote(e.target.value)} />
                </div>
                <div className="field">
                  <label>Etiketler</label>
                  <input className="input" value={eTags} onChange={(e) => setETags(e.target.value)} />
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button type="submit" className="btn btn-primary" disabled={busy}>
                    Kaydet
                  </button>
                  <button type="button" className="btn" onClick={() => setEditing(false)}>
                    Vazgeç
                  </button>
                </div>
              </form>
            ) : (
              <>
                <h3 className="serif" style={{ marginTop: 0 }}>
                  {selected.title}
                </h3>
                <p style={{ fontSize: 12, color: "var(--text-muted)" }}>Tarih: {selected.record_date}</p>
                {selected.image_url && (
                  <img
                    src={buildMediaUrl(selected.image_url) || ""}
                    alt={selected.title}
                    style={{ width: "100%", borderRadius: 12, border: "1px solid var(--border)", marginBottom: 12 }}
                  />
                )}
                {selected.ocr?.text && (
                  <div className="card" style={{ marginBottom: 10 }}>
                    <strong>OCR Metni</strong>
                    <p style={{ margin: "6px 0 0 0", whiteSpace: "pre-wrap", fontSize: 13 }}>{selected.ocr.text}</p>
                  </div>
                )}
                {selected.content_text && (
                  <p style={{ whiteSpace: "pre-wrap", fontSize: 14 }}>{selected.content_text}</p>
                )}
                {selected.user_note && (
                  <p style={{ fontSize: 13, color: "var(--text-muted)" }}>Not: {selected.user_note}</p>
                )}
                {selected.source_url && (
                  <p style={{ fontSize: 13 }}>
                    <a href={selected.source_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--rose)" }}>
                      {selected.source_url}
                    </a>
                  </p>
                )}
                {selected.tags.length > 0 && (
                  <div className="chips-row" style={{ justifyContent: "flex-start", marginBottom: 14 }}>
                    {selected.tags.map((t) => (
                      <span key={t} className="chip">
                        {t}
                      </span>
                    ))}
                  </div>
                )}
                <div style={{ display: "flex", gap: 8 }}>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => {
                      if (isGuest) {
                        setSelected(null);
                        onRequireAuth?.("Kayıtları düzenlemek için giriş yapmalısın.");
                        return;
                      }
                      startEdit(selected);
                    }}
                  >
                    <Edit3 size={14} /> Düzenle
                  </button>
                  <button type="button" className="btn btn-danger" onClick={() => handleDelete(selected.id)} disabled={busy}>
                    <Trash2 size={14} /> Kalıcı Sil
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
