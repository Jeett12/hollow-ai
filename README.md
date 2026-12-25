# Hollow AI — Looksmaxxing & Self-Improvement Chatbot

Hollow AI is a sleek, dark-obsidian AI chatbot widget built with **Streamlit**, **LangChain**, **FAISS RAG**, and **Groq** — focused on healthy, evidence-based softmaxxing, skincare, debloating, haircuts, physique, sleep, and style.

## Features
- **Dark Obsidian Floating Widget UI** — compact (`400px`), responsive, embed-ready (`?embed=true`).
- **PDF Q&A (Live Chat + RAG)** — attach PDFs right inside the chat (remembers active PDF for follow-up questions with page citations) AND place reference PDFs inside `data/` before running `rag.py`.
- **Image Analysis (Vision + Inline Preview)** — attach PNG/JPG/WEBP images in chat; previews display inline in the user bubble and analyze via Groq Vision (auto-detected) or optional `GEMINI_API_KEY`.
- **Inline Visual Guide Cards** — Hollow AI automatically sends dark-obsidian visual charts in chat (`skincare_layering`, `face_shapes`, `debloat_protocol`, `posture_alignment`) and supports custom reference images dropped into `data/images/`.
- **5 Specialized AI Tools (`tools.py`)**:
  - `build_skincare_routine` — AM/PM routines by skin type & concern
  - `recommend_haircut` — Haircuts, styling products & facial hair pairings by face shape
  - `get_debloat_checklist` — Morning, daily, and 24h pre-event checklists
  - `calculate_glowup_plan` — 30-day glow-up roadmaps by goal & budget
  - `send_visual_guide` — Sends inline visual reference cards inside chat
- **Multi-turn Memory & Adaptive Tone** — matches English or Hinglish automatically.

## Quick Start (Local)
1. Copy `.env.example` to `.env` and add `GROQ_API_KEY` *(and optional `GEMINI_API_KEY` for Vision)*.
2. Install updated dependencies if upgrading:
   ```powershell
   .\venv\Scripts\pip.exe install -r requirements.txt
   ```
3. Run:
   ```powershell
   .\run.bat
   ```

## Deploying on Streamlit Cloud
1. Upload everything inside **`Hollow_AI_Deploy/`** to your GitHub repo *(do **not** upload `.env` or `venv/`)*.
2. Connect the repo on Streamlit Cloud with **Python 3.11** and `app.py`.
3. In **Advanced Settings → Secrets**, add:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   # Optional for image analysis if Groq vision isn't enabled on your key:
   # GEMINI_API_KEY = "your_gemini_api_key_here"
   ```
