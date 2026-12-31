"""Cizim Defterim — Fare ve dokunmatik ekran destekli bos dijital cizim alani."""

from __future__ import annotations

from datetime import date

import streamlit as st

from app.core.container import get_container
from app.core.exceptions import StorageError, ValidationError
from app.core.text import parse_tags
from app.ui.components import page_header

_CANVAS_HTML = """
<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { margin: 0; padding: 8px; background: transparent; color: #f4ebe4; }
  .toolbar {
    display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
    padding: 10px 12px; border-radius: 12px; margin-bottom: 10px;
    background: rgba(27, 18, 19, 0.92); border: 1px solid rgba(201, 138, 134, 0.28);
  }
  .btn {
    border: 1px solid rgba(201, 138, 134, 0.35); background: #2a1a1c; color: #f4ebe4;
    padding: 6px 12px; border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 600;
  }
  .btn:hover { background: #3f2428; }
  .btn.active { background: #7a2b34; border-color: #e39b9b; }
  .btn.primary { background: #7a2b34; border-color: #e39b9b; }
  .swatch {
    width: 24px; height: 24px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.25);
    cursor: pointer; padding: 0;
  }
  .swatch.active { border-color: #ffffff; transform: scale(1.15); }
  .canvas-wrap {
    width: 100%; border-radius: 12px; overflow: hidden;
    border: 2px solid rgba(201, 138, 134, 0.35); background: #ffffff;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
  }
  canvas { display: block; width: 100%; height: 420px; touch-action: none; cursor: crosshair; }
  .hint { font-size: 12px; color: #c7b5ac; margin-top: 6px; }
</style>
</head>
<body>
  <div class="toolbar">
    <button class="swatch active" data-color="#1E1415"
            style="background:#1E1415" title="Siyah"></button>
    <button class="swatch" data-color="#8A2D37"
            style="background:#8A2D37" title="Bordo"></button>
    <button class="swatch" data-color="#1D7A5F"
            style="background:#1D7A5F" title="Zümrüt"></button>
    <button class="swatch" data-color="#2D4A9E"
            style="background:#2D4A9E" title="Lacivert"></button>
    <button class="swatch" data-color="#D96B27"
            style="background:#D96B27" title="Kehribar"></button>
    <input type="color" id="customColor" value="#1E1415" title="Özel renk"
           style="width:28px;height:28px;border:none;background:none;cursor:pointer;" />
    <label style="font-size:12px;display:flex;align-items:center;gap:4px;">
      Kalınlık <input type="range" id="size" min="1" max="28" value="4" style="width:76px;" />
    </label>
    <button class="btn active" id="penBtn">✏️ Kalem</button>
    <button class="btn" id="eraserBtn">🧽 Silgi</button>
    <button class="btn" id="undoBtn">↩ Geri Al</button>
    <button class="btn" id="redoBtn">↪ İleri Al</button>
    <button class="btn" id="clearBtn">🗑️ Temizle</button>
    <button class="btn primary" id="downloadBtn">⬇️ PNG İndir</button>
  </div>
  <div class="canvas-wrap">
    <canvas id="pad" width="1040" height="420"></canvas>
  </div>
  <div class="hint">
    Fare veya parmakla çizin. İndirdiğiniz PNG'yi aşağıdaki formdan hafızanıza kaydedebilirsiniz.
  </div>

<script>
  const canvas = document.getElementById("pad");
  const ctx = canvas.getContext("2d");
  let drawing = false, erasing = false, color = "#1E1415", size = 4;
  const undoStack = [], redoStack = [];

  function fillWhite() {
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
  function pushState() {
    undoStack.push(canvas.toDataURL("image/png"));
    if (undoStack.length > 30) undoStack.shift();
    redoStack.length = 0;
  }
  function restore(dataUrl) {
    const img = new Image();
    img.onload = () => { fillWhite(); ctx.drawImage(img, 0, 0); };
    img.src = dataUrl;
  }

  fillWhite();
  pushState();

  function getPos(e) {
    const r = canvas.getBoundingClientRect();
    const scaleX = canvas.width / r.width;
    const scaleY = canvas.height / r.height;
    return { x: (e.clientX - r.left) * scaleX, y: (e.clientY - r.top) * scaleY };
  }

  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    drawing = true;
    const p = getPos(e);
    ctx.beginPath();
    ctx.moveTo(p.x, p.y);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drawing) return;
    const p = getPos(e);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = erasing ? "#FFFFFF" : color;
    ctx.lineWidth = erasing ? size * 3 : size;
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
  });
  function stopDraw() {
    if (!drawing) return;
    drawing = false;
    ctx.closePath();
    pushState();
  }
  canvas.addEventListener("pointerup", stopDraw);
  canvas.addEventListener("pointercancel", stopDraw);

  document.querySelectorAll(".swatch").forEach((el) => {
    el.addEventListener("click", () => {
      document.querySelectorAll(".swatch").forEach((s) => s.classList.remove("active"));
      el.classList.add("active");
      color = el.dataset.color;
      erasing = false;
      penBtn.classList.add("active");
      eraserBtn.classList.remove("active");
    });
  });
  const customColor = document.getElementById("customColor");
  customColor.addEventListener("input", () => {
    color = customColor.value;
    erasing = false;
    penBtn.classList.add("active");
    eraserBtn.classList.remove("active");
  });
  const sizeInput = document.getElementById("size");
  sizeInput.addEventListener("input", () => { size = parseInt(sizeInput.value, 10) || 4; });

  const penBtn = document.getElementById("penBtn");
  const eraserBtn = document.getElementById("eraserBtn");
  penBtn.onclick = () => {
    erasing = false;
    penBtn.classList.add("active");
    eraserBtn.classList.remove("active");
  };
  eraserBtn.onclick = () => {
    erasing = true;
    eraserBtn.classList.add("active");
    penBtn.classList.remove("active");
  };
  document.getElementById("undoBtn").onclick = () => {
    if (undoStack.length <= 1) return;
    redoStack.push(undoStack.pop());
    restore(undoStack[undoStack.length - 1]);
  };
  document.getElementById("redoBtn").onclick = () => {
    if (!redoStack.length) return;
    const next = redoStack.pop();
    undoStack.push(next);
    restore(next);
  };
  document.getElementById("clearBtn").onclick = () => { fillWhite(); pushState(); };
  document.getElementById("downloadBtn").onclick = () => {
    const a = document.createElement("a");
    a.href = canvas.toDataURL("image/png");
    a.download = "cizim-" + new Date().toISOString().slice(0,10) + ".png";
    a.click();
  };
</script>
</body>
</html>
"""


def render_drawing_page() -> None:
    """Cizim Defterim sayfasini cizer."""
    container = get_container()
    svc = container.items_service
    current_user = st.session_state.get("current_user")
    user_id = current_user.id if current_user is not None else None

    page_header(
        "Çizim Defterim",
        "Boş sayfada özgürce çizim yapın, PNG olarak indirin ve dijital hafızanıza ekleyin.",
        badge="Çizim",
    )

    st.iframe(_CANVAS_HTML, height=520)

    st.subheader("Çizimi Kişisel Hafızaya Kaydet")
    with st.form("save_drawing_form"):
        uploaded_png = st.file_uploader(
            "İndirdiğiniz Çizim PNG Dosyasını Seçin",
            type=["png"],
            key="drawing_png_upload",
        )
        title = st.text_input(
            "Çizim Başlığı *",
            placeholder="Örn: Proje mimari taslağı",
        )
        c1, c2 = st.columns(2)
        with c1:
            rec_date = st.date_input("Tarih", value=date.today())
        with c2:
            raw_tags = st.text_input("Etiketler", value="#çizim, #taslak")
        user_note = st.text_area("Kişisel İpucu Notu", height=80)
        submitted = st.form_submit_button(
            "Çizimi Hafızama Kaydet",
            type="primary",
            width="stretch",
        )

    if submitted:
        if uploaded_png is None:
            st.error("Lütfen önce çiziminizi PNG olarak indirip yukarıdan seçin.")
        elif not title.strip():
            st.error("Lütfen çizim için kısa bir başlık girin.")
        else:
            try:
                saved = svc.add_drawing(
                    uploaded_png.getvalue(),
                    title=title,
                    user_note=user_note,
                    record_date=rec_date.isoformat(),
                    tags=parse_tags(raw_tags),
                    user_id=user_id,
                )
                st.success(f"Çizim (**{saved.title}**) kişisel hafızanıza kaydedildi!")
            except (ValidationError, StorageError) as exc:
                st.error(str(exc))


if st.runtime.exists():
    render_drawing_page()
