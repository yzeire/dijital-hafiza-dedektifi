import React, { useEffect, useRef, useState } from "react";
import { Download, Eraser, FilePlus2, Pen, Redo2, Save, Trash2, Undo2 } from "lucide-react";
import { api } from "../api";

interface DrawingNotebookProps {
  onSaved: () => void;
  isGuest?: boolean;
  onRequireAuth?: (reason: string) => void;
}

const SWATCHES = ["#1E1415", "#8A2D37", "#1D7A5F", "#2D4A9E", "#D96B27", "#6B21A8"];

export const DrawingNotebook: React.FC<DrawingNotebookProps> = ({
  onSaved,
  isGuest = false,
  onRequireAuth,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const drawingRef = useRef(false);
  const undoStackRef = useRef<string[]>([]);
  const redoStackRef = useRef<string[]>([]);

  const [color, setColor] = useState("#1E1415");
  const [size, setSize] = useState(4);
  const [erasing, setErasing] = useState(false);
  const [canUndo, setCanUndo] = useState(false);
  const [canRedo, setCanRedo] = useState(false);

  const [title, setTitle] = useState("");
  const [tagsRaw, setTagsRaw] = useState("#çizim, #taslak");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<{ kind: "success" | "error"; text: string } | null>(null);

  function syncFlags() {
    setCanUndo(undoStackRef.current.length > 1);
    setCanRedo(redoStackRef.current.length > 0);
  }

  function fillWhite(ctx: CanvasRenderingContext2D, canvas: HTMLCanvasElement) {
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }

  function pushSnapshot() {
    const canvas = canvasRef.current;
    if (!canvas) return;
    undoStackRef.current.push(canvas.toDataURL("image/png"));
    if (undoStackRef.current.length > 30) undoStackRef.current.shift();
    redoStackRef.current = [];
    syncFlags();
  }

  function restoreSnapshot(dataUrl: string) {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const img = new Image();
    img.onload = () => {
      fillWhite(ctx, canvas);
      ctx.drawImage(img, 0, 0);
    };
    img.src = dataUrl;
  }

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    fillWhite(ctx, canvas);
    undoStackRef.current = [canvas.toDataURL("image/png")];
    redoStackRef.current = [];
    syncFlags();
  }, []);

  function getPoint(e: React.PointerEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) * canvas.width) / rect.width,
      y: ((e.clientY - rect.top) * canvas.height) / rect.height,
    };
  }

  function handlePointerDown(e: React.PointerEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    canvas.setPointerCapture(e.pointerId);
    drawingRef.current = true;
    const pt = getPoint(e);
    ctx.beginPath();
    ctx.moveTo(pt.x, pt.y);
  }

  function handlePointerMove(e: React.PointerEvent<HTMLCanvasElement>) {
    if (!drawingRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const pt = getPoint(e);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = erasing ? "#FFFFFF" : color;
    ctx.lineWidth = erasing ? size * 3 : size;
    ctx.lineTo(pt.x, pt.y);
    ctx.stroke();
  }

  function handlePointerUp() {
    if (!drawingRef.current) return;
    drawingRef.current = false;
    const ctx = canvasRef.current?.getContext("2d");
    ctx?.closePath();
    pushSnapshot();
  }

  function handleUndo() {
    if (undoStackRef.current.length <= 1) return;
    const popped = undoStackRef.current.pop()!;
    redoStackRef.current.push(popped);
    restoreSnapshot(undoStackRef.current[undoStackRef.current.length - 1]);
    syncFlags();
  }

  function handleRedo() {
    if (!redoStackRef.current.length) return;
    const next = redoStackRef.current.pop()!;
    undoStackRef.current.push(next);
    restoreSnapshot(next);
    syncFlags();
  }

  function handleClear() {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    fillWhite(ctx, canvas);
    pushSnapshot();
  }

  function handleNewPage() {
    handleClear();
    setTitle("");
    setNote("");
    setMsg(null);
  }

  function handleExportPng() {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dataUrl = canvas.toDataURL("image/png");
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = `cizim-${new Date().toISOString().slice(0, 10)}.png`;
    a.click();
    setMsg({ kind: "success", text: "Çizim PNG olarak cihazınıza indirildi." });
  }

  async function handleSaveToMemory(e: React.FormEvent) {
    e.preventDefault();
    if (isGuest) {
      onRequireAuth?.("Çizimini kişisel dijital hafızana kaydetmek için giriş yap veya hesap oluştur (PNG olarak giriş yapmadan da indirebilirsin).");
      return;
    }
    const canvas = canvasRef.current;
    if (!canvas) return;
    setMsg(null);
    if (!title.trim()) {
      setMsg({ kind: "error", text: "Lütfen çizim için bir başlık girin." });
      return;
    }
    setSaving(true);
    try {
      const tags = tagsRaw
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      await api.createDrawing({
        title: title.trim(),
        image_data_url: canvas.toDataURL("image/png"),
        user_note: note.trim(),
        tags,
      });
      setMsg({ kind: "success", text: "Çizim kişisel dijital hafızanıza kaydedildi!" });
      onSaved();
    } catch (err) {
      setMsg({ kind: "error", text: err instanceof Error ? err.message : "Kaydedilemedi." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <div style={{ marginBottom: 12 }}>
        <h2 className="serif" style={{ margin: 0 }}>
          Çizim Defterim
        </h2>
        <p style={{ margin: "4px 0 0 0", fontSize: 13, color: "var(--text-muted)" }}>
          Parmakla veya fareyle özgürce çizin, PNG dışa aktarın veya hafızanıza kaydedin.
        </p>
      </div>

      <div className="card" style={{ marginBottom: 12, padding: 12 }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          {SWATCHES.map((sw) => (
            <button
              key={sw}
              type="button"
              className={`swatch ${!erasing && color === sw ? "active" : ""}`}
              style={{ background: sw }}
              onClick={() => {
                setColor(sw);
                setErasing(false);
              }}
              aria-label={`Renk ${sw}`}
            />
          ))}
          <input
            type="color"
            value={color}
            onChange={(e) => {
              setColor(e.target.value);
              setErasing(false);
            }}
            title="Özel renk"
            style={{ width: 30, height: 30, border: "none", background: "none", cursor: "pointer" }}
          />
          <label style={{ fontSize: 12, display: "flex", alignItems: "center", gap: 6 }}>
            Kalınlık ({size}px)
            <input
              type="range"
              min={1}
              max={28}
              value={size}
              onChange={(e) => setSize(Number(e.target.value))}
              style={{ width: 84 }}
            />
          </label>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 10 }}>
          <button
            type="button"
            className={`btn ${!erasing ? "btn-primary" : ""}`}
            onClick={() => setErasing(false)}
          >
            <Pen size={15} /> Kalem
          </button>
          <button
            type="button"
            className={`btn ${erasing ? "btn-primary" : ""}`}
            onClick={() => setErasing(true)}
          >
            <Eraser size={15} /> Silgi
          </button>
          <button type="button" className="btn" onClick={handleUndo} disabled={!canUndo}>
            <Undo2 size={15} /> Geri Al
          </button>
          <button type="button" className="btn" onClick={handleRedo} disabled={!canRedo}>
            <Redo2 size={15} /> İleri Al
          </button>
          <button type="button" className="btn" onClick={handleClear}>
            <Trash2 size={15} /> Temizle
          </button>
          <button type="button" className="btn" onClick={handleNewPage}>
            <FilePlus2 size={15} /> Yeni Sayfa
          </button>
          <button type="button" className="btn" onClick={handleExportPng}>
            <Download size={15} /> PNG İndir
          </button>
        </div>
      </div>

      <div className="canvas-board">
        <canvas
          ref={canvasRef}
          width={1080}
          height={640}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
        />
      </div>

      <form className="card" style={{ marginTop: 14 }} onSubmit={handleSaveToMemory}>
        <h3 className="serif" style={{ marginTop: 0, marginBottom: 10 }}>
          Çizimi Hafızama Kaydet
        </h3>
        {msg && (
          <div className={`alert ${msg.kind === "success" ? "alert-success" : "alert-error"}`}>
            {msg.text}
          </div>
        )}
        <div className="field">
          <label>Çizim Başlığı *</label>
          <input
            className="input"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Örn: Mimari taslak veya ders şeması"
            required
          />
        </div>
        <div className="field">
          <label>Etiketler (virgülle ayırın)</label>
          <input
            className="input"
            value={tagsRaw}
            onChange={(e) => setTagsRaw(e.target.value)}
            placeholder="#çizim, #fikir"
          />
        </div>
        <div className="field">
          <label>Kişisel İpucu Notu</label>
          <textarea
            className="textarea"
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Bu çizimi ararken hatırlayacağın kısa ipucu..."
          />
        </div>
        <button type="submit" className="btn btn-primary btn-pill" disabled={saving}>
          <Save size={15} /> {saving ? "Kaydediliyor..." : "Hafızama Kaydet"}
        </button>
      </form>
    </div>
  );
};
