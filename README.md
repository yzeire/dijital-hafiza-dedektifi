# Dijital Hafıza Dedektifi
Ekran görüntülerini, notları ve bağlantıları dosya adını hatırlamadan, **günlük konuşma diliyle** bulan %100 yerel prototip.
Python 3.12 · Streamlit · SQLite (FTS5) · EasyOCR/Tesseract · MiniLM-L12-v2.

> Bu depo bir yol haritasıyla geliştirilir: [ROADMAP.md](ROADMAP.md) (15 faz). AI ajanları için kurallar: [AGENTS.md](AGENTS.md).

## Kurulum ve Çalıştırma
```bash
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
python scripts/check_env.py
streamlit run app/main.py
```
Tesseract 5 (tur+eng) sistem paketi olarak kurulu olmalı. Ayrıntı: `docs/TECH-STACK.md`.

## Ekip
Beyza Betül Demir · Melike Sude Tekin
