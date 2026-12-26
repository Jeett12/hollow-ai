from datetime import date
import html
import io
import json
import logging
import os
from pathlib import Path
import re
import shutil

from dotenv import load_dotenv
from markdown_it import MarkdownIt
from PIL import Image, ImageOps
import streamlit as st
import streamlit.components.v1 as components

from auth import (
    admin_delete_user,
    admin_get_stats,
    admin_list_users,
    admin_reset_password,
    admin_set_user_active,
    admin_set_user_plan,
    append_message,
    authenticate_user,
    change_password,
    create_admin_account,
    create_chat,
    create_user,
    delete_chat,
    delete_progress_entry,
    export_user_chats_json,
    get_chat_messages,
    get_user_by_id,
    get_user_settings,
    has_admin,
    init_db,
    list_progress_entries,
    list_user_chats,
    save_user_settings,
    update_chat_title,
    update_user_profile,
    upsert_progress_entry,
)
from chatbot import (
    analyze_progress_photo,
    extract_pdf_text,
    generate_chat_title,
    get_multimodal_response,
    prepare_image_b64,
    reload_vectorstore,
)
from visuals import VISUAL_TOPICS, image_file_to_data_url, visual_svg_data_url

load_dotenv()


def _get_secret(key: str, default=None):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)


# Initialize SQLite DB (optionally seeds admin if ADMIN_USERNAME & ADMIN_PASSWORD are in .env / secrets)
init_db(
    seed_admin_username=_get_secret("ADMIN_USERNAME"),
    seed_admin_password=_get_secret("ADMIN_PASSWORD"),
)

# html=False: replies can echo text from uploaded PDFs, so raw HTML must not render
md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])

st.set_page_config(
    page_title="Hollow AI",
    page_icon="◯",
    layout="wide",
    initial_sidebar_state="expanded",
)

LOGO = (
    '<svg class="logo" viewBox="0 0 100 90" fill="#f1ead9" aria-hidden="true">'
    '<path d="M6 4L30 14V42L66 44L30 48V78L6 84L16 74V14Z"/>'
    '<path d="M94 16L76 30V88L62 76V30Z"/></svg>'
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600&family=Inter:wght@400;500;600&display=swap');

:root {
  --bg: #000000;
  --surface: #0b0b0c;
  --surface-2: #121215;
  --line: rgba(241, 234, 217, .18);
  --line-strong: rgba(241, 234, 217, .38);
  --text: #f3efe6;
  --soft: #c7c1b4;
  --muted: #8c877c;
  --accent: #f1ead9;
  --ok: #4ecb82;
}

/* Eclipse ambient dark canvas */
html, body, .stApp {
  overflow-x: hidden !important;
}
.stApp {
  background:
    radial-gradient(640px circle at 14% 12%, rgba(241, 234, 217, 0.06), transparent 65%),
    radial-gradient(560px circle at 88% 86%, rgba(241, 234, 217, 0.045), transparent 65%),
    #000000 !important;
  color: var(--text);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}
[data-testid="stBottom"], [data-testid="stBottom"] > div {
  background: rgba(0, 0, 0, 0.78) !important;
  backdrop-filter: blur(18px) !important;
  -webkit-backdrop-filter: blur(18px) !important;
}

/* Header & sidebar toggle */
header[data-testid="stHeader"] {
  background: transparent !important;
  pointer-events: none !important;
}
[data-testid="stHeaderActionElements"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
footer,
#MainMenu { display: none !important; }

[data-testid="stSidebarCollapseButton"],
[data-testid="stExpandSidebarButton"] {
  pointer-events: auto !important;
  visibility: visible !important;
  opacity: 1 !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  background: rgba(12, 12, 14, 0.82) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
  border: 1px solid var(--line) !important;
  border-radius: 50% !important;
  color: var(--accent) !important;
  transition: border-color .15s, background .15s !important;
}
[data-testid="stExpandSidebarButton"] {
  position: fixed !important;
  top: 16px !important;
  left: 16px !important;
  z-index: 1280 !important;
  width: 40px !important;
  height: 40px !important;
  border-color: rgba(241, 234, 217, 0.36) !important;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.5) !important;
}
[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stExpandSidebarButton"]:hover {
  border-color: var(--accent) !important;
  background: rgba(241, 234, 217, 0.12) !important;
}
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stExpandSidebarButton"] button,
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stExpandSidebarButton"] svg {
  color: var(--accent) !important;
  fill: var(--accent) !important;
}

/* Containers */
.block-container { max-width: 1080px; padding: 24px 36px 128px; }
[data-testid="stBottomBlockContainer"] {
  max-width: 1080px !important;
  padding-left: 36px !important;
  padding-right: 36px !important;
}

/* Typography */
.brand, h1, h2, h3, .hero h1, .auth-hero h1 {
  font-family: 'Cinzel', Georgia, serif !important;
}
.logo { width: 26px; height: 24px; flex: none; }
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 15px;
  letter-spacing: .2em;
  color: var(--accent);
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: rgba(6, 6, 7, 0.92) !important;
  backdrop-filter: blur(20px) !important;
  -webkit-backdrop-filter: blur(20px) !important;
  border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] .stButton button {
  justify-content: flex-start;
  background: transparent;
  border-color: transparent;
  border-radius: 999px;
  min-height: 40px;
  color: var(--soft);
  transition: border-color .15s, background .15s, color .15s;
}
[data-testid="stSidebar"] .stButton button:hover {
  background: rgba(241, 234, 217, 0.06);
  border-color: var(--line);
  color: var(--text);
}
[data-testid="stSidebar"] .stButton button > div { justify-content: flex-start; }
.st-key-nav_chat_active button,
.st-key-nav_analysis_active button,
.st-key-nav_progress_active button,
.st-key-nav_settings_active button,
.st-key-nav_admin_active button {
  background: rgba(241, 234, 217, 0.1) !important;
  border: 1px solid var(--line-strong) !important;
  color: var(--accent) !important;
}
.sb-section {
  font-size: 10.5px;
  letter-spacing: .16em;
  text-transform: uppercase;
  color: var(--muted);
  margin: 18px 0 6px 4px;
}
.sb-chat-meta {
  font-size: 10.5px;
  color: var(--muted);
  margin: -10px 0 8px 14px;
}
.user-card {
  margin-top: 22px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
  color: var(--text);
  font-size: 14px;
  font-weight: 500;
}
.role-pill {
  display: inline-block;
  margin-left: 6px;
  padding: 2px 10px;
  font-size: 9.5px;
  letter-spacing: .1em;
  text-transform: uppercase;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: rgba(241, 234, 217, 0.07);
  color: var(--accent);
}

/* Top bar & Online pill pinned far top-right */
.st-key-top_bar { margin-bottom: 12px; }
.st-key-top_bar [data-testid="stHorizontalBlock"] { align-items: center !important; }
.online {
  position: fixed;
  top: 18px;
  right: 24px;
  z-index: 990;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--soft);
  background: rgba(12, 12, 14, 0.78);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 6px 14px;
}
.online i {
  display: inline-block; width: 7px; height: 7px; border-radius: 50%;
  background: var(--ok); box-shadow: 0 0 8px rgba(78, 203, 130, .7);
}

/* Eclipse Hero */
.hero {
  display: grid;
  grid-template-columns: 1.1fr .9fr;
  align-items: center;
  gap: 28px;
  text-align: left;
  padding: 18px 0 34px;
}
.hero h1 {
  font-size: clamp(32px, 4.2vw, 54px);
  font-weight: 400;
  letter-spacing: 0.01em;
  line-height: 1.12;
  color: var(--text);
  padding: 0;
  margin: 0;
}
.hero-sub {
  margin: 14px 0 0;
  color: var(--muted);
  font-size: 13px;
  letter-spacing: .16em;
  text-transform: uppercase;
}
.eclipse {
  position: relative;
  width: min(100%, 330px);
  aspect-ratio: 1;
  justify-self: center;
  display: grid;
  place-items: center;
}
.eclipse::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: #000000;
  box-shadow:
    -10px -6px 0 -4px #f1ead9,
    -28px -18px 72px -12px rgba(241, 234, 217, .52),
    inset 24px 16px 60px -30px rgba(241, 234, 217, .55);
  animation: eclipseRise 1.6s ease-out both;
}
.eclipse .logo {
  position: relative;
  width: 42%;
  height: auto;
  aspect-ratio: 10 / 9;
}
@keyframes eclipseRise {
  from { opacity: 0; transform: rotate(-70deg); }
}
@media (prefers-reduced-motion: reduce) {
  .eclipse::before { animation: none; }
}

/* Auth page — Eclipse theme */
.auth-hero { text-align: center; padding: 3vh 0 18px; }
.auth-eclipse { width: 120px; margin: 0 auto 16px; }
.auth-hero h1 {
  font-size: 30px;
  font-weight: 400;
  letter-spacing: .24em;
  color: var(--text);
  margin: 0 0 6px;
}
.auth-hero p {
  color: var(--muted);
  letter-spacing: .18em;
  text-transform: uppercase;
  font-size: 11.5px;
  margin: 0;
}
.st-key-auth_shell {
  max-width: 440px;
  margin: 0 auto;
  background: rgba(11, 11, 13, 0.88);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border: 1px solid var(--line);
  border-radius: 28px;
  padding: 26px 28px 28px;
}

/* General cards & page headings */
.panel-card {
  background: rgba(11, 11, 13, 0.78);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--line);
  border-radius: 22px;
  padding: 16px 22px;
  margin-bottom: 14px;
}
.page-head { margin: 8px 0 22px; }
.page-head h2 {
  color: var(--accent);
  font-weight: 400;
  letter-spacing: .06em;
  margin: 0 0 6px;
  font-size: 28px;
}
.page-head p { color: var(--muted); margin: 0; font-size: 13.5px; }

/* Buttons & inputs (smooth oval / pill Eclipse styling) */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  background: var(--surface);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 999px;
  min-height: 44px;
  padding-left: 20px;
  padding-right: 20px;
  transition: border-color .18s, background .18s, color .18s;
}
.stButton button:hover, .stButton button:focus-visible,
.stDownloadButton button:hover, .stFormSubmitButton button:hover {
  border-color: var(--accent);
  color: var(--accent);
  background: rgba(241, 234, 217, 0.06);
}
.stFormSubmitButton button[kind="primary"] {
  background: var(--accent);
  color: #000000;
  border-color: var(--accent);
  font-weight: 600;
  letter-spacing: .04em;
}
.stFormSubmitButton button[kind="primary"]:hover {
  background: #ffffff;
  color: #000000;
}

/* Eclipse 2x2 oval pill starter buttons */
[class*="st-key-starter"] button {
  justify-content: flex-start !important;
  border: 1px solid var(--line-strong) !important;
  border-radius: 999px !important;
  background: rgba(12, 12, 14, 0.68) !important;
  min-height: 62px !important;
  padding: 14px 26px !important;
  margin-bottom: 10px !important;
  transition: background-color .22s ease, color .22s ease, border-color .22s ease, transform .18s ease !important;
}
[class*="st-key-starter"] button > div { justify-content: flex-start !important; }
[class*="st-key-starter"] button:hover {
  background: #f1ead9 !important;
  color: #000000 !important;
  border-color: #f1ead9 !important;
  transform: translateY(-1px) !important;
}
[class*="st-key-starter"] button:hover p,
[class*="st-key-starter"] button:hover span {
  color: #000000 !important;
}
[class*="st-key-starter"] button p {
  font-family: 'Cinzel', Georgia, serif !important;
  font-size: 16.5px !important;
  letter-spacing: .03em !important;
  white-space: nowrap !important;
}

/* Welcome recent chats strip */
.recent-strip-label {
  font-size: 10.5px;
  letter-spacing: .16em;
  text-transform: uppercase;
  color: var(--muted);
  margin: 26px 0 10px;
}
[class*="st-key-welcome_recent_"] button {
  border-radius: 999px !important;
  min-height: 48px !important;
  border-color: var(--line) !important;
  background: rgba(12, 12, 14, 0.72) !important;
  padding: 8px 18px !important;
}
[class*="st-key-welcome_recent_"] button p {
  font-size: 12.5px !important;
  line-height: 1.35 !important;
  white-space: normal !important;
}

/* Form inputs & tabs (rounded pills, no red focus/highlight anywhere) */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] > div > div {
  background: #08080a !important;
  color: var(--text) !important;
  border: 1px solid var(--line) !important;
  border-radius: 999px !important;
  padding-left: 16px !important;
  padding-right: 16px !important;
}
[data-testid="stTextArea"] textarea {
  background: #08080a !important;
  color: var(--text) !important;
  border: 1px solid var(--line) !important;
  border-radius: 20px !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus {
  border-color: var(--accent) !important;
  box-shadow: none !important;
}
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label,
[data-testid="stSelectbox"] label,
[data-testid="stNumberInput"] label,
[data-testid="stSlider"] label,
[data-testid="stCheckbox"] label,
[data-testid="stDateInput"] label,
[data-testid="stFileUploader"] label {
  color: var(--soft) !important;
}
[data-testid="stTabs"] button { color: var(--muted) !important; font-size: 13.5px; }
[data-testid="stTabs"] button[aria-selected="true"] { color: var(--accent) !important; }
[data-baseweb="tab-highlight"] { background-color: var(--accent) !important; }
[data-baseweb="tab-border"] { background-color: var(--line) !important; }

[data-testid="stMetric"] {
  background: rgba(12, 12, 14, 0.76) !important;
  backdrop-filter: blur(14px) !important;
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 16px 20px;
}
[data-testid="stMetricLabel"] { color: var(--muted) !important; }
[data-testid="stMetricValue"] { color: var(--accent) !important; font-family: 'Cinzel', Georgia, serif !important; }
[data-testid="stExpander"] {
  background: rgba(12, 12, 14, 0.74) !important;
  border: 1px solid var(--line);
  border-radius: 20px;
}
[data-testid="stFileUploader"] section {
  background: #08080a;
  border: 1px dashed var(--line-strong);
  border-radius: 22px;
}

/* Chat input — smooth oval pill bar, no red focus */
[data-testid="stChatInput"] > div,
[data-testid="stChatInput"] [data-baseweb="textarea"],
[data-testid="stChatInput"] [data-baseweb="base-input"] {
  background: #0a0a0c !important;
  border-color: var(--line-strong) !important;
  box-shadow: none !important;
  outline: none !important;
}
[data-testid="stChatInput"] > div {
  border: 1px solid rgba(241, 234, 217, .38) !important;
  border-radius: 28px !important;
  padding-left: 6px !important;
  padding-right: 6px !important;
}
[data-testid="stChatInput"] > div:focus-within,
[data-testid="stChatInput"] [data-baseweb="textarea"]:focus-within,
[data-testid="stChatInput"] [data-baseweb="base-input"]:focus-within {
  border-color: var(--accent) !important;
  box-shadow: none !important;
  outline: none !important;
}
.st-key-hero_input { margin: 10px 0 22px; }
.st-key-hero_input [data-testid="stChatInput"] textarea { min-height: 68px; }
[data-testid="stChatInput"] textarea { color: var(--text) !important; caret-color: var(--accent) !important; }
[data-testid="stChatInput"] textarea::placeholder { color: var(--muted) !important; }
[data-testid="stChatInput"] button, [data-testid="stSpinner"] p { color: var(--soft); }
[data-testid="stChatInputSubmitButton"] {
  background: var(--accent) !important;
  color: #000000 !important;
  border-radius: 50% !important;
}

/* Chat messages — clean ChatGPT / Gemini reading layout */
.row { display: flex; margin: 22px 0; align-items: flex-start; gap: 12px; }
.row.user { justify-content: flex-end; margin: 18px 0; }
.row.assistant { justify-content: flex-start; }
.ai-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #0b0b0c;
  border: 1px solid var(--line-strong);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}
.ai-avatar svg { width: 14px; height: 13px; }
.bubble {
  font-size: 15.5px;
  line-height: 1.72;
  overflow-wrap: anywhere;
  min-width: 0;
  color: var(--text);
  flex: 1;
}
.user .bubble {
  flex: 0 1 auto;
  background: #121215;
  border: 1px solid var(--line);
  border-radius: 24px;
  padding: 11px 18px;
  max-width: 75%;
  line-height: 1.55;
  font-size: 15px;
}
.assistant .bubble {
  background: transparent;
  border: none;
  padding: 0;
  max-width: 82ch;
}
.bubble p { margin: 0 0 12px 0; color: var(--text); }
.bubble p:last-child { margin-bottom: 0; }
.bubble h1, .bubble h2, .bubble h3, .bubble h4 {
  color: var(--accent);
  font-family: 'Cinzel', Georgia, serif !important;
  font-weight: 400;
  margin: 18px 0 8px 0;
  line-height: 1.35;
}
.bubble h1 { font-size: 21px; }
.bubble h2 { font-size: 18px; }
.bubble h3 { font-size: 16px; }
.bubble strong { color: #ffffff; font-weight: 600; }
.bubble ul, .bubble ol { margin: 6px 0 14px 0; padding-left: 22px; }
.bubble li { margin-bottom: 6px; color: #ece7dc; }
.bubble hr { border: none; border-top: 1px solid var(--line); margin: 16px 0; }
.bubble blockquote {
  margin: 12px 0;
  padding: 8px 14px;
  border-left: 2px solid var(--accent);
  background: rgba(241, 234, 217, 0.04);
  color: var(--soft);
}
.bubble pre {
  background: #0b0b0e;
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 12px 16px;
  overflow-x: auto;
  margin: 12px 0;
}
.bubble pre code { background: transparent; padding: 0; color: var(--text); font-size: 13.5px; }
.bubble code { background: rgba(241, 234, 217, 0.08); color: var(--accent); padding: 2px 8px; border-radius: 999px; font-size: 13.5px; }
.bubble table { display: block; overflow-x: auto; border-collapse: collapse; margin: 14px 0; font-size: 14px; }
.bubble th {
  color: var(--accent);
  font-weight: 600;
  padding: 10px 14px;
  border: 0;
  border-bottom: 1px solid var(--line-strong);
  text-align: left;
  background: #0b0b0d;
}
.bubble td {
  padding: 9px 14px;
  border: 0;
  border-bottom: 1px solid var(--line);
  text-align: left;
  color: var(--text);
}
.bubble img { display: block; width: 100%; max-width: 520px; border-radius: 18px; border: 1px solid var(--line); margin: 12px 0 6px; }
.meta { color: var(--muted); font-size: 12px; }

/* Responsive mobile layout — left slide-out sidebar just like PC/laptop */
@media (min-width: 769px) {
  .desktop-hide-brand { visibility: hidden; }
}
@media (max-width: 768px) {
  .online { display: none !important; }
  [data-testid="stSidebar"] {
    max-width: 84vw !important;
    z-index: 1290 !important;
  }
  [data-testid="stExpandSidebarButton"] {
    top: 12px !important;
    left: 12px !important;
    width: 38px !important;
    height: 38px !important;
  }
  .block-container,
  [data-testid="stBottomBlockContainer"] {
    padding-left: 14px !important;
    padding-right: 14px !important;
  }
  .block-container {
    padding-top: 12px !important;
    padding-bottom: 110px !important;
  }
  .st-key-top_bar {
    padding-left: 48px !important;
    margin-bottom: 8px !important;
    min-height: 40px !important;
  }
  .st-key-top_bar [data-testid="stHorizontalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    justify-content: space-between !important;
    gap: 8px !important;
  }
  .st-key-top_bar [data-testid="stColumn"] { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
  .st-key-top_bar [data-testid="stColumn"]:nth-child(2) { flex: 0 0 auto !important; }
  .st-key-top_bar .stButton button { min-height: 34px !important; padding: 4px 12px !important; font-size: 12px !important; }
  .brand { font-size: 13.5px !important; letter-spacing: .16em !important; gap: 8px !important; }
  .logo { width: 22px !important; height: 20px !important; }

  /* Compact hero so orb, title, input & starters fit cleanly on one phone screen */
  .hero { grid-template-columns: 1fr; padding: 2px 0 10px; gap: 10px; text-align: center; }
  .eclipse { order: -1; width: 122px; }
  .hero h1 { font-size: 24px; line-height: 1.15; }
  .hero-sub { font-size: 10px; letter-spacing: .12em; margin-top: 6px; }

  .st-key-hero_input { margin: 6px 0 12px !important; }
  [data-testid="stChatInput"] > div {
    align-items: center !important;
    padding: 4px 8px !important;
    border-radius: 26px !important;
    min-height: 48px !important;
  }
  .st-key-hero_input [data-testid="stChatInput"] textarea,
  [data-testid="stChatInput"] textarea {
    min-height: 38px !important;
    max-height: 110px !important;
    font-size: 15px !important;
    padding-top: 8px !important;
    padding-bottom: 8px !important;
    line-height: 1.35 !important;
  }

  [class*="st-key-starter"] button {
    min-height: 44px !important;
    padding: 8px 16px !important;
    margin-bottom: 5px !important;
    width: 100% !important;
  }
  [class*="st-key-starter"] button p { font-size: 13px !important; }

  [class*="st-key-welcome_recent_"] button { min-height: 42px !important; padding: 6px 14px !important; }
  [class*="st-key-welcome_recent_"] button p { font-size: 12px !important; }

  /* Active chat bubbles & full-width bottom input */
  .row { gap: 9px !important; margin: 14px 0 !important; }
  .ai-avatar { width: 24px !important; height: 24px !important; }
  .ai-avatar svg { width: 12px !important; height: 11px !important; }
  .user .bubble { max-width: 88% !important; font-size: 14.5px !important; padding: 9px 14px !important; }
  .bubble { font-size: 14.5px !important; line-height: 1.62 !important; }
  [data-testid="stBottom"] {
    bottom: 0 !important;
    padding-bottom: max(8px, env(safe-area-inset-bottom)) !important;
  }
  .st-key-auth_shell { padding: 20px 18px 22px !important; border-radius: 22px !important; }
  .auth-eclipse { width: 96px !important; }
  .auth-hero h1 { font-size: 24px !important; }
}
</style>
""",
    unsafe_allow_html=True,
)

# ---------- SESSION DEFAULTS ----------
state = st.session_state
state.setdefault("user", None)
state.setdefault("page", "chat")
state.setdefault("current_chat_id", None)
state.setdefault("messages", [])
state.setdefault("active_pdf", None)
state.setdefault("analysis_result", None)
state.setdefault("guest_chats", [])
state.setdefault("guest_chat_seq", 1)
state.setdefault("guest_progress", {})
state.setdefault("guest_photos", {})
state.setdefault("guest_settings", {"language_pref": "Auto", "skin_type": "Not set", "face_shape": "Not set"})
state.setdefault("show_admin_login", False)


# ---------- STORAGE ADAPTERS (SQLITE FOR ADMIN; IN-SESSION FOR GUEST VISITORS) ----------
def _is_logged_in() -> bool:
    return bool(state.user)


def _chat_list(limit: int = 15) -> list[dict]:
    if _is_logged_in():
        return list_user_chats(state.user["id"], limit=limit)
    rows = []
    for c in reversed(state.guest_chats):
        rows.append({"id": c["id"], "title": c["title"], "msg_count": len(c["messages"])})
    return rows[:limit]


def _chat_create(title: str = "New chat") -> int:
    if _is_logged_in():
        return create_chat(state.user["id"], title)
    cid = int(state.guest_chat_seq)
    state.guest_chat_seq = cid + 1
    state.guest_chats.append({"id": cid, "title": title, "messages": []})
    return cid


def _chat_get_messages(chat_id: int) -> list[dict]:
    if _is_logged_in():
        return get_chat_messages(state.user["id"], chat_id)
    for c in state.guest_chats:
        if c["id"] == chat_id:
            return list(c["messages"])
    return []


def _chat_append_message(chat_id: int, msg: dict) -> None:
    if _is_logged_in():
        append_message(chat_id, msg)
        return
    for i, c in enumerate(state.guest_chats):
        if c["id"] == chat_id:
            c["messages"].append(dict(msg))
            # Move updated chat to end so newest appears first
            state.guest_chats.append(state.guest_chats.pop(i))
            return


def _chat_update_title(chat_id: int, title: str) -> None:
    if _is_logged_in():
        update_chat_title(chat_id, title)
        return
    clean = " ".join((title or "New chat").split())[:42]
    for c in state.guest_chats:
        if c["id"] == chat_id:
            c["title"] = clean or "New chat"
            return


def _chat_delete(chat_id: int) -> None:
    if _is_logged_in():
        delete_chat(state.user["id"], chat_id)
        return
    state.guest_chats = [c for c in state.guest_chats if c["id"] != chat_id]


def _chat_export_json() -> str:
    if _is_logged_in():
        return export_user_chats_json(state.user["id"])
    payload = [
        {
            "title": c["title"],
            "messages": [
                {"role": m["role"], "content": m["content"]}
                for m in c["messages"]
            ],
        }
        for c in reversed(state.guest_chats)
    ]
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _progress_get_entries() -> list[dict]:
    if _is_logged_in():
        return list_progress_entries(state.user["id"], limit=180)
    return [state.guest_progress[d] for d in sorted(state.guest_progress)]


def _progress_save_entry(
    day_str: str,
    raw_bytes: bytes,
    debloat: int,
    skin: int,
    grooming: int,
    ai_summary: str,
    ai_tip: str,
    rated_by: str = "AI",
) -> None:
    if _is_logged_in():
        _save_progress_photo(state.user["id"], day_str, raw_bytes)
        upsert_progress_entry(
            user_id=state.user["id"],
            entry_date=day_str,
            debloat=debloat,
            skin=skin,
            grooming=grooming,
            ai_summary=ai_summary,
            ai_tip=ai_tip,
            rated_by=rated_by,
            has_photo=True,
        )
        return
    # Resize guest photo cleanly in memory for session display
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes))).convert("RGB")
    img.thumbnail((1080, 1080))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    state.guest_photos[day_str] = buf.getvalue()
    state.guest_progress[day_str] = {
        "entry_date": day_str,
        "debloat": int(debloat),
        "skin": int(skin),
        "grooming": int(grooming),
        "ai_summary": ai_summary,
        "ai_tip": ai_tip,
        "rated_by": rated_by,
        "has_photo": 1,
    }


def _progress_delete_entry(day_str: str) -> None:
    if _is_logged_in():
        delete_progress_entry(state.user["id"], day_str)
        (_progress_dir(state.user["id"]) / f"{day_str}.jpg").unlink(missing_ok=True)
        return
    state.guest_progress.pop(day_str, None)
    state.guest_photos.pop(day_str, None)


def _progress_get_photo(day_str: str):
    if _is_logged_in():
        photo_path = _progress_dir(state.user["id"]) / f"{day_str}.jpg"
        return str(photo_path) if photo_path.exists() else None
    return state.guest_photos.get(day_str)

STARTERS = [
    (":material/auto_awesome:", "Analyze my face", "Analyze my face. Tell me what photo to upload and what you will check."),
    (":material/fitness_center:", "Get workout plan", "Make me a simple weekly workout plan. Ask for any details you need."),
    (":material/water_drop:", "Skincare routine", "Build me a simple AM and PM skincare routine and show the layering chart."),
    (":material/bar_chart:", "Improve my looks", "Give me practical steps to improve my grooming, posture and style."),
]


def _login_into_session(user: dict) -> None:
    state.user = user
    state.page = "admin" if user["role"] == "admin" else "chat"
    state.current_chat_id = None
    state.messages = []
    state.active_pdf = None
    state.analysis_result = None
    existing = list_user_chats(user["id"], limit=1)
    if existing:
        state.current_chat_id = existing[0]["id"]
        state.messages = get_chat_messages(user["id"], existing[0]["id"])


def _logout() -> None:
    for k in ("user", "current_chat_id", "messages", "active_pdf", "analysis_result"):
        state[k] = None if k in ("user", "current_chat_id", "active_pdf", "analysis_result") else []
    state.page = "chat"


def _start_new_chat() -> None:
    state.current_chat_id = None
    state.messages = []
    state.active_pdf = None
    state.page = "chat"


def _make_chat_title(first_prompt: str, pdf_name: str | None = None) -> str:
    if pdf_name:
        stem = os.path.splitext(os.path.basename(pdf_name))[0]
        clean_pdf = " ".join(stem.replace("_", " ").replace("-", " ").split())
        if clean_pdf:
            return clean_pdf[:34].rstrip() + ("…" if len(clean_pdf) > 34 else "")

    raw = " ".join((first_prompt or "").split())
    if not raw:
        return "New Chat"

    low = raw.lower()
    topic_rules = [
        (("analyze my face", "face analysis", "check my face"), "Face Analysis"),
        (("skincare", "skin care", "acne", "pimple", "cleanser", "serum", "spf", "moisturizer"), "Skincare Routine"),
        (("under eye", "under-eye", "dark circle", "eye bag"), "Under-Eye Guide"),
        (("skin lighten", "hyperpigment", "brighten", "dark spot"), "Skin Brightening"),
        (("haircut", "hairstyle", "face shape"), "Haircut & Face Shape"),
        (("scalp", "dandruff"), "Scalpmaxxing Guide"),
        (("hairmax", "hair fall", "hair loss", "hair growth", "hair thin"), "Hairmaxxing Guide"),
        (("eyebrow", "brow"), "Eyebrow Guide"),
        (("debloat", "puffiness", "puffy", "water retention"), "Morning Debloat"),
        (("heightmax", "grow taller", "height"), "Heightmaxxing Guide"),
        (("hyoid", "jawline", "mewing", "double chin"), "Hyoid & Jawline"),
        (("neckmax", "neck train", "neck exercise", "thick neck"), "Neckmaxxing Guide"),
        (("nose", "rhinoplasty"), "Nose Guide"),
        (("symmetry", "asymmetric", "asymmetrical"), "Facial Symmetry"),
        (("estrogen", "aromatase"), "Estrogen Balance Guide"),
        (("hgh", "growth hormone"), "hGH Guide"),
        (("supplement", "vitamin", "zinc", "creatine", "magnesium"), "Supplement Guide"),
        (("workout", "gym", "muscle", "physique", "exercise"), "Workout Plan"),
        (("posture", "tech neck", "chin tuck"), "Posture Alignment"),
        (("improve my looks", "glow up", "glow-up", "looksmax"), "Glow-Up & Looks"),
    ]
    for keywords, title in topic_rules:
        if any(kw in low for kw in keywords):
            return title

    cleaned = re.sub(
        r"^(hi+|hey+|hello+|bhai|bro|please|pls|can you|could you|tell me|give me|build me|make me|show me|explain|what is|what are|how to|how do i|summarize(?: the key takeaways from)?)\b[\s,:-]*",
        "",
        raw,
        flags=re.IGNORECASE,
    ).strip(" ?.!,:;")
    cleaned = cleaned or raw
    words = cleaned.split()[:5]
    short = " ".join(words)
    if len(short) > 34:
        short = short[:33].rstrip() + "…"
    return short[:1].upper() + short[1:] if short else "New Chat"


_GREETING_ONLY = {
    "hi", "hii", "hiii", "hello", "helloo", "hey", "heyy", "yo", "sup",
    "namaste", "hola", "bhai", "bro", "good morning", "good evening", "good afternoon",
    "gm", "gn", "new chat", "current chat", "chat",
}


def _is_greeting_only(text: str) -> bool:
    norm = re.sub(r"[^a-z0-9\s]", "", (text or "").lower()).strip()
    if not norm or norm in _GREETING_ONLY:
        return True
    words = norm.split()
    return len(words) <= 2 and all(w in _GREETING_ONLY for w in words)


def _should_auto_name_chat(current_title: str, messages: list[dict]) -> bool:
    norm_title = re.sub(r"[^a-z0-9\s]", "", (current_title or "").lower()).strip()
    needs_title = (not norm_title) or (norm_title == "new chat") or _is_greeting_only(norm_title)
    if not needs_title:
        return False
    user_msgs = [m.get("content", "") for m in messages if m.get("role") == "user" and not m.get("error")]
    substantive = [t for t in user_msgs if not _is_greeting_only(t)]
    return (len(substantive) >= 2) or (len(user_msgs) >= 3 and len(substantive) >= 1)


def _ensure_chat() -> int:
    if state.current_chat_id is None:
        cid = _chat_create("New chat")
        state.current_chat_id = cid
        return cid
    return state.current_chat_id


def _inject_ui_helpers(scroll_active: bool) -> None:
    """Inject Eclipse-styled sidebar reopen button + scroll-to-bottom down-arrow button."""
    is_scroll_active = "true" if scroll_active else "false"
    components.html(
        f"""<script>
        (function() {{
          try {{
            const pDoc = window.parent.document;
            const pWin = window.parent;
            const scrollActive = {is_scroll_active};

            let styleEl = pDoc.getElementById('hollow-ui-helpers-style');
            if (!styleEl) {{
              styleEl = pDoc.createElement('style');
              styleEl.id = 'hollow-ui-helpers-style';
              pDoc.head.appendChild(styleEl);
            }}
            styleEl.textContent = `
              #hollow-sidebar-open-btn {{
                position: fixed;
                left: 16px;
                top: 16px;
                width: 40px;
                height: 40px;
                border-radius: 50%;
                background: rgba(12, 12, 14, 0.88);
                backdrop-filter: blur(14px);
                -webkit-backdrop-filter: blur(14px);
                border: 1px solid rgba(241, 234, 217, 0.3);
                color: #f1ead9;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                z-index: 1300;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
                opacity: 0;
                pointer-events: none;
                transition: opacity 0.18s ease, border-color 0.15s ease, background 0.15s ease;
              }}
              #hollow-sidebar-open-btn.visible {{ opacity: 1; pointer-events: auto; }}
              #hollow-sidebar-open-btn:hover {{
                border-color: #f1ead9;
                background: rgba(241, 234, 217, 0.14);
              }}
              #hollow-scroll-btn {{
                position: fixed;
                right: 28px;
                bottom: 112px;
                width: 42px;
                height: 42px;
                border-radius: 50%;
                background: rgba(12, 12, 14, 0.9);
                backdrop-filter: blur(14px);
                -webkit-backdrop-filter: blur(14px);
                border: 1px solid rgba(241, 234, 217, 0.35);
                color: #f1ead9;
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                z-index: 1200;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
                opacity: 0;
                pointer-events: none;
                transform: translateY(8px);
                transition: opacity 0.2s ease, transform 0.2s ease, border-color 0.15s ease, background 0.15s ease;
              }}
              #hollow-scroll-btn.visible {{ opacity: 1; pointer-events: auto; transform: translateY(0); }}
              #hollow-scroll-btn:hover {{
                border-color: #f1ead9;
                background: rgba(241, 234, 217, 0.16);
              }}
              @media (max-width: 768px) {{
                #hollow-sidebar-open-btn {{ left: 12px; top: 12px; width: 38px; height: 38px; }}
                #hollow-scroll-btn {{ right: 16px; bottom: 86px; width: 40px; height: 40px; }}
              }}
            `;

            let sbBtn = pDoc.getElementById('hollow-sidebar-open-btn');
            if (!sbBtn) {{
              sbBtn = pDoc.createElement('button');
              sbBtn.id = 'hollow-sidebar-open-btn';
              sbBtn.type = 'button';
              sbBtn.title = 'Open menu';
              sbBtn.setAttribute('aria-label', 'Open sidebar');
              sbBtn.innerHTML = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/></svg>';
              pDoc.body.appendChild(sbBtn);
            }}

            function findExpandControl() {{
              return (
                pDoc.querySelector('[data-testid="stExpandSidebarButton"] button') ||
                pDoc.querySelector('[data-testid="stExpandSidebarButton"]') ||
                pDoc.querySelector('[data-testid="collapsedControl"] button') ||
                pDoc.querySelector('button[aria-label*="Open sidebar" i]') ||
                pDoc.querySelector('button[aria-label*="Expand sidebar" i]') ||
                pDoc.querySelector('button[title*="Open sidebar" i]')
              );
            }}

            function updateSidebarToggle() {{
              const sb = pDoc.querySelector('[data-testid="stSidebar"]');
              const isAuthPage = !!pDoc.querySelector('.auth-hero');
              const isCollapsed = !sb || sb.getAttribute('aria-expanded') === 'false' || sb.getBoundingClientRect().width < 30;
              if (!isAuthPage && isCollapsed) sbBtn.classList.add('visible');
              else sbBtn.classList.remove('visible');
            }}

            sbBtn.onclick = function() {{
              const nativeBtn = findExpandControl();
              if (nativeBtn) nativeBtn.click();
              setTimeout(updateSidebarToggle, 250);
            }};

            let btn = pDoc.getElementById('hollow-scroll-btn');
            if (!scrollActive) {{
              if (btn) btn.remove();
              btn = null;
            }} else if (!btn) {{
              btn = pDoc.createElement('button');
              btn.id = 'hollow-scroll-btn';
              btn.type = 'button';
              btn.title = 'Jump to latest message';
              btn.setAttribute('aria-label', 'Scroll to bottom');
              btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14"/><path d="m19 12-7 7-7-7"/></svg>';
              pDoc.body.appendChild(btn);
            }}

            function getScroller() {{
              const candidates = [
                pDoc.querySelector('section.stMain'),
                pDoc.querySelector('[data-testid="stMain"]'),
                pDoc.querySelector('section.main'),
                pDoc.querySelector('[data-testid="stAppViewContainer"]'),
                pDoc.scrollingElement,
                pDoc.documentElement,
              ].filter(Boolean);
              for (const el of candidates) {{
                if (el.scrollHeight - el.clientHeight > 60) return el;
              }}
              return candidates[0] || pDoc.documentElement;
            }}

            function updateScrollBtn() {{
              if (!btn) return;
              const sc = getScroller();
              if (!sc) return;
              const distFromBottom = sc.scrollHeight - sc.scrollTop - sc.clientHeight;
              if (distFromBottom > 110) btn.classList.add('visible');
              else btn.classList.remove('visible');
            }}

            if (btn) {{
              btn.onclick = function() {{
                const sc = getScroller();
                if (sc) sc.scrollTo({{ top: sc.scrollHeight, behavior: 'smooth' }});
                pWin.scrollTo({{ top: pDoc.body.scrollHeight, behavior: 'smooth' }});
                setTimeout(updateScrollBtn, 400);
              }};
            }}

            function tick() {{ updateSidebarToggle(); updateScrollBtn(); }}

            if (pWin._hollowHelperCleanup) pWin._hollowHelperCleanup();
            const targets = Array.from(new Set([
              pWin,
              pDoc.querySelector('section.stMain'),
              pDoc.querySelector('[data-testid="stMain"]'),
              pDoc.querySelector('[data-testid="stAppViewContainer"]'),
            ].filter(Boolean)));
            targets.forEach(t => t.addEventListener('scroll', updateScrollBtn, {{ passive: true }}));
            pWin.addEventListener('resize', tick, {{ passive: true }});

            const obs = new MutationObserver(() => setTimeout(tick, 90));
            obs.observe(pDoc.body, {{ childList: true, subtree: true, attributes: true, attributeFilter: ['aria-expanded', 'style', 'class'] }});

            const timer = pWin.setInterval(tick, 450);
            pWin._hollowHelperCleanup = function() {{
              targets.forEach(t => t.removeEventListener('scroll', updateScrollBtn));
              pWin.removeEventListener('resize', tick);
              obs.disconnect();
              pWin.clearInterval(timer);
            }};
            tick();
          }} catch (e) {{}}
        }})();
        </script>""",
        height=0,
    )


def figure(url: str, caption: str) -> str:
    safe = html.escape(caption)
    return f'<img src="{url}" alt="{safe}"><div class="meta">{safe}</div>'


def show(msg: dict) -> None:
    if msg["role"] == "user":
        body = ""
        if msg.get("image_data_url"):
            img_name = html.escape(msg.get("image_name") or "Uploaded image")
            body += f'<img src="{msg["image_data_url"]}" alt="{img_name}">'
        if msg.get("pdf_name"):
            body += f'<div class="meta">{html.escape(msg["pdf_name"])} · {msg.get("pdf_pages", "?")} pages</div>'
        body += html.escape(msg["content"]).replace("\n", "<br>")
        st.markdown(f'<div class="row user"><div class="bubble">{body}</div></div>', unsafe_allow_html=True)
    else:
        body = md.render(msg["content"])
        topic = msg.get("visual_topic")
        url = visual_svg_data_url(topic) if topic else None
        if url:
            body += figure(url, VISUAL_TOPICS.get(topic, "Visual guide"))
        if msg.get("custom_image_url"):
            body += figure(msg["custom_image_url"], msg.get("custom_image_name") or "Reference guide")
        elif msg.get("custom_image_name"):
            candidate = os.path.join("data", "images", msg["custom_image_name"])
            c_url = image_file_to_data_url(candidate)
            if c_url:
                body += figure(c_url, msg["custom_image_name"])
        avatar = (
            '<div class="ai-avatar">'
            '<svg viewBox="0 0 100 90" fill="#f1ead9" aria-hidden="true">'
            '<path d="M6 4L30 14V42L66 44L30 48V78L6 84L16 74V14Z"/>'
            '<path d="M94 16L76 30V88L62 76V30Z"/></svg></div>'
        )
        st.markdown(f'<div class="row assistant">{avatar}<div class="bubble">{body}</div></div>', unsafe_allow_html=True)


def _list_kb_pdfs() -> list[dict]:
    data_dir = "data"
    if not os.path.isdir(data_dir):
        return []
    items = []
    for fname in sorted(os.listdir(data_dir)):
        if fname.lower().endswith(".pdf"):
            fpath = os.path.join(data_dir, fname)
            if os.path.isfile(fpath):
                items.append({"name": fname, "size_kb": round(os.path.getsize(fpath) / 1024, 1)})
    return items


# ==============================================================================
# ADMIN PORTAL LOGIN (HIDDEN FROM PUBLIC VISITORS — ONLY VIA ?portal=admin OR BUTTON)
# ==============================================================================
def render_admin_auth_page() -> None:
    _inject_ui_helpers(scroll_active=False)
    st.markdown(
        "<style>[data-testid='stSidebar'], [data-testid='stExpandSidebarButton']{display:none !important;}</style>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="auth-hero"><div class="eclipse auth-eclipse">{LOGO}</div>'
        "<h1>HOLLOW AI</h1><p>Admin Portal</p></div>",
        unsafe_allow_html=True,
    )

    with st.container(key="auth_shell"):
        if not has_admin():
            st.info("No admin account exists yet. Create your private Admin ID & password below.")
            with st.form("admin_setup_form", clear_on_submit=False):
                a_name = st.text_input("Admin Display Name", value="Admin")
                a_user = st.text_input("Admin Username (ID)", placeholder="e.g. jackk (3-24 chars)")
                a_email = st.text_input("Admin Email (optional)", placeholder="admin@yourdomain.com")
                a_pw = st.text_input("Admin Password", type="password", placeholder="Strong password (min 6 chars)")
                a_pw2 = st.text_input("Confirm Admin Password", type="password", placeholder="Re-enter password")
                setup_btn = st.form_submit_button("Create Admin Account", type="primary", use_container_width=True)
            if setup_btn:
                if a_pw != a_pw2:
                    st.error("Passwords do not match.")
                else:
                    ok, msg, adm = create_admin_account(
                        username=a_user,
                        password=a_pw,
                        display_name=a_name,
                        email=a_email,
                    )
                    if ok and adm:
                        state.show_admin_login = False
                        _login_into_session(adm)
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            st.caption("Restricted portal — administrator credentials required.")
            with st.form("admin_login_form", clear_on_submit=False):
                ad_ident = st.text_input("Admin ID or Email", placeholder="Admin username")
                ad_pw = st.text_input("Admin Password", type="password", placeholder="Admin password")
                ad_btn = st.form_submit_button("Enter Admin Portal", type="primary", use_container_width=True)
            if ad_btn:
                ok, msg, adm = authenticate_user(ad_ident, ad_pw, required_role="admin")
                if ok and adm:
                    state.show_admin_login = False
                    _login_into_session(adm)
                    st.rerun()
                else:
                    st.error(msg)

        if st.button("Back to Hollow AI", icon=":material/arrow_back:", key="back_to_guest", use_container_width=True):
            state.show_admin_login = False
            if "portal" in st.query_params:
                del st.query_params["portal"]
            st.rerun()

    st.stop()


# ==============================================================================
# PUBLIC GUEST ACCESS (NO LOGIN WALL) + OPTIONAL ADMIN PORTAL (?portal=admin)
# ==============================================================================
portal_param = str(st.query_params.get("portal", "")).lower()
if portal_param == "admin" and not state.user:
    state.show_admin_login = True

if state.show_admin_login and not state.user:
    render_admin_auth_page()

if state.user:
    fresh_user = get_user_by_id(state.user["id"])
    if not fresh_user or not fresh_user["is_active"]:
        _logout()
        st.warning("Your admin session ended.")
    else:
        state.user = fresh_user

user = state.user
is_admin = bool(user and user["role"] == "admin")
user_settings = get_user_settings(user["id"]) if is_admin else state.guest_settings

if state.page == "admin" and not is_admin:
    state.page = "chat"


# ==============================================================================
# SIDEBAR NAVIGATION (PC)
# ==============================================================================
NAV_ITEMS = [
    ("chat", "chat", "Chat"),
    ("progress", "trending_up", "Progress"),
    ("analysis", "bar_chart", "Analysis"),
    ("settings", "settings", "Settings"),
]
if is_admin:
    NAV_ITEMS.append(("admin", "admin_panel_settings", "Admin Panel"))

with st.sidebar:
    st.markdown(f'<div class="brand">{LOGO}HOLLOW AI</div><br>', unsafe_allow_html=True)

    for key_name, icon, label in NAV_ITEMS:
        btn_key = f"nav_{key_name}_active" if state.page == key_name else f"nav_{key_name}"
        if st.button(label, icon=f":material/{icon}:", key=btn_key, use_container_width=True):
            state.page = key_name
            st.rerun()

    st.markdown('<div class="sb-section">Recent Chats</div>', unsafe_allow_html=True)
    if st.button("New chat", icon=":material/add:", key="sb_new_chat", use_container_width=True):
        _start_new_chat()
        st.rerun()

    user_chats = _chat_list(limit=15)
    recent_top = user_chats[:3]
    older_chats = user_chats[3:]

    def _render_sidebar_chat_row(chat_row: dict, key_prefix: str = "chat"):
        c_row, c_del = st.columns([5, 1], vertical_alignment="center")
        prefix = "▸ " if state.current_chat_id == chat_row["id"] and state.page == "chat" else ""
        if c_row.button(
            f"{prefix}{chat_row['title']}",
            key=f"{key_prefix}_open_{chat_row['id']}",
            use_container_width=True,
            help=f"{chat_row['title']} ({chat_row['msg_count']} messages)",
        ):
            state.current_chat_id = chat_row["id"]
            state.messages = _chat_get_messages(chat_row["id"])
            state.active_pdf = None
            state.page = "chat"
            st.rerun()
        if c_del.button("", icon=":material/delete:", key=f"{key_prefix}_del_{chat_row['id']}", help="Delete chat"):
            _chat_delete(chat_row["id"])
            if state.current_chat_id == chat_row["id"]:
                state.current_chat_id = None
                state.messages = []
            st.rerun()
        msg_cnt = chat_row.get("msg_count", 0)
        msg_label = "1 msg" if msg_cnt == 1 else f"{msg_cnt} msgs"
        st.markdown(f'<div class="sb-chat-meta">{msg_label}</div>', unsafe_allow_html=True)

    if not recent_top:
        st.caption("No previous chats yet.")
    else:
        for c in recent_top:
            _render_sidebar_chat_row(c, "chat")
        if older_chats:
            with st.expander(f"Older chats ({len(older_chats)})"):
                for c in older_chats:
                    _render_sidebar_chat_row(c, "older")

    if is_admin:
        st.markdown(
            f'<div class="user-card">{html.escape(user["display_name"])}'
            f'<span class="role-pill">ADMIN</span>'
            f'<div class="meta">@{html.escape(user["username"])}</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Logout", icon=":material/logout:", key="sb_logout", use_container_width=True):
            _logout()
            st.rerun()
    else:
        st.markdown('<div class="user-card">Guest Mode<span class="role-pill">FREE</span></div>', unsafe_allow_html=True)
        if st.button("Admin", icon=":material/lock:", key="sb_admin_login", use_container_width=True):
            state.show_admin_login = True
            st.rerun()


# ==============================================================================
# TOP BAR (SIDEBAR DRAWER HANDLES NAVIGATION ON BOTH PC & MOBILE)
# ==============================================================================
st.markdown('<div class="online"><i></i>Online</div>', unsafe_allow_html=True)
with st.container(key="top_bar"):
    left, right_btn = st.columns([3, 1.1], vertical_alignment="center")
    left.markdown(f'<div class="brand desktop-hide-brand">{LOGO}HOLLOW AI</div>', unsafe_allow_html=True)
    if state.page == "chat" and state.messages:
        if right_btn.button("New chat", icon=":material/add:", key="top_new_chat", use_container_width=True):
            _start_new_chat()
            st.rerun()


# ==============================================================================
# PAGE: CHAT (ECLIPSE THEME)
# ==============================================================================
def render_chat_page() -> None:
    allowed_types = ["png", "jpg", "jpeg", "webp", "pdf"] if is_admin else ["png", "jpg", "jpeg", "webp"]
    chat_input_cfg = dict(accept_file=True, file_type=allowed_types)
    prompt = sent = None
    welcome = st.empty()

    if not state.messages:
        with welcome.container():
            sub_html = (
                '<p class="hero-sub">Hollow AI · Be Humble</p>'
                if is_admin
                else '<p class="hero-sub">Your private AI grooming & glow-up coach</p>'
            )
            st.markdown(
                f'<div class="hero"><div><h1>Look better.<br>Think higher.<br>Ascend.</h1>'
                f'{sub_html}</div>'
                f'<div class="eclipse">{LOGO}</div></div>',
                unsafe_allow_html=True,
            )
            with st.container(key="hero_input"):
                sent = st.chat_input("Ask me anything...", key="first", **chat_input_cfg)
            for i, (col, (icon, label, full_prompt)) in enumerate(zip(st.columns(2) * 2, STARTERS)):
                if col.button(label, icon=icon, key=f"starter_{i}", use_container_width=True):
                    prompt = full_prompt

            recent_preview = _chat_list(limit=3)
            if recent_preview:
                st.markdown('<div class="recent-strip-label">Continue Recent Chats</div>', unsafe_allow_html=True)
                rcols = st.columns(len(recent_preview))
                for idx, (rcol, chat_row) in enumerate(zip(rcols, recent_preview)):
                    mcnt = chat_row.get("msg_count", 0)
                    mlbl = "1 msg" if mcnt == 1 else f"{mcnt} msgs"
                    if rcol.button(
                        f"{chat_row['title']}  ·  {mlbl}",
                        icon=":material/history:",
                        key=f"welcome_recent_{idx}_{chat_row['id']}",
                        use_container_width=True,
                    ):
                        state.current_chat_id = chat_row["id"]
                        state.messages = _chat_get_messages(chat_row["id"])
                        state.active_pdf = None
                        st.rerun()
    else:
        st.markdown(
            """<style>
            .block-container {
              max-width: 100% !important;
              padding-top: 20px !important;
              padding-left: 44px !important;
              padding-right: 44px !important;
              padding-bottom: 138px !important;
            }
            [data-testid="stBottomBlockContainer"] {
              max-width: 100% !important;
              padding-left: 44px !important;
              padding-right: 44px !important;
            }
            @media (max-width: 768px) {
              .block-container,
              [data-testid="stBottomBlockContainer"] {
                padding-left: 14px !important;
                padding-right: 14px !important;
              }
              .block-container { padding-bottom: 108px !important; }
            }
            </style>""",
            unsafe_allow_html=True,
        )

    for msg in state.messages:
        show(msg)

    if is_admin and state.active_pdf:
        info, remove = st.columns([4, 1], vertical_alignment="center")
        info.caption(f"Using {state.active_pdf['name']} ({state.active_pdf['pages']} pages)")
        if remove.button("Remove", icon=":material/close:", key="remove_pdf"):
            state.active_pdf = None
            st.rerun()

    if state.messages:
        sent = st.chat_input("Ask me anything...", key="chat", **chat_input_cfg)

    image_bytes = image_name = image_url = new_pdf = None
    if sent:
        prompt = sent.text.strip()
        for f in sent.files:
            data = f.getvalue()
            try:
                if f.name.lower().endswith(".pdf"):
                    if not is_admin:
                        st.warning("PDF upload is disabled for standard accounts. Please attach an image instead.")
                        st.stop()
                    text, pages, err = extract_pdf_text(data)
                    if err or not text:
                        st.warning(err or "No readable text found in this PDF")
                        st.stop()
                    new_pdf = {"name": f.name, "pages": pages, "text": text}
                    prompt = prompt or f"Summarize the key takeaways from {f.name}."
                else:
                    image_url = f"data:image/jpeg;base64,{prepare_image_b64(data)[0]}"
                    image_bytes, image_name = data, f.name
                    prompt = prompt or "Analyze this image and give me clear, practical tips."
            except Exception:
                logging.exception("Could not read upload")
                st.warning("Couldn't read that file. Try another one")
                st.stop()

    if prompt:
        welcome.empty()
        chat_pdf_name = new_pdf["name"] if (is_admin and new_pdf) else None
        chat_id = _ensure_chat()
        history = [m for m in state.messages if not m.get("error")]

        user_msg = {"role": "user", "content": prompt}
        if image_bytes:
            user_msg.update(image_data_url=image_url, image_name=image_name)
        if is_admin and new_pdf:
            state.active_pdf = new_pdf
            user_msg.update(pdf_name=new_pdf["name"], pdf_pages=new_pdf["pages"])

        state.messages.append(user_msg)
        _chat_append_message(chat_id, user_msg)
        show(user_msg)

        pdf = (state.active_pdf or {}) if is_admin else {}
        with st.spinner("Thinking"):
            try:
                resp = get_multimodal_response(
                    user_input=prompt,
                    chat_history=history,
                    image_bytes=image_bytes,
                    image_name=image_name,
                    pdf_text=pdf.get("text"),
                    pdf_name=pdf.get("name"),
                    user_profile=user_settings,
                    show_sources=is_admin,
                )
                bot = {
                    "role": "assistant",
                    "content": resp["text"],
                    "visual_topic": resp.get("visual_topic"),
                }
                if resp.get("custom_image"):
                    bot["custom_image_url"] = image_file_to_data_url(resp["custom_image"])
                    bot["custom_image_name"] = resp.get("custom_image_name")
            except Exception:
                logging.exception("Response failed")
                bot = {
                    "role": "assistant",
                    "error": True,
                    "content": "Something went wrong getting a reply. Please send your message again.",
                }
        state.messages.append(bot)
        _chat_append_message(chat_id, bot)

        current_title = "New chat"
        for c in _chat_list(limit=30):
            if c["id"] == chat_id:
                current_title = c["title"]
                break
        if _should_auto_name_chat(current_title, state.messages):
            ai_title = generate_chat_title(state.messages)
            if not ai_title:
                substantive = [
                    m["content"]
                    for m in state.messages
                    if m.get("role") == "user" and not _is_greeting_only(m.get("content", ""))
                ]
                ai_title = _make_chat_title(substantive[0] if substantive else prompt, pdf_name=chat_pdf_name)
            _chat_update_title(chat_id, ai_title)

        st.rerun()


# ==============================================================================
# PAGE: AI-RATED PROGRESS TRACKER (ECLIPSE MOON RINGS + AUTO VISION RATING)
# ==============================================================================
PROGRESS_ROOT = Path("data") / "progress"


def _progress_dir(user_id: int) -> Path:
    return PROGRESS_ROOT / str(int(user_id))


def _save_progress_photo(user_id: int, entry_day: str, raw_bytes: bytes) -> Path:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw_bytes))).convert("RGB")
    img.thumbnail((1080, 1080))
    user_dir = _progress_dir(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    dest = user_dir / f"{entry_day}.jpg"
    img.save(dest, quality=88)
    return dest


def _entry_overall(entry: dict) -> float:
    return round((entry["debloat"] + entry["skin"] + entry.get("grooming", 5)) / 3, 1)


def _moon_html(value: float | int, label: str, sub: str = "") -> str:
    safe_label = html.escape(label)
    safe_sub = f'<div class="moon-sub">{html.escape(sub)}</div>' if sub else ""
    return (
        f'<div class="moon">'
        f'<div class="disc" style="--v:{value}">{value:g}</div>'
        f'<div class="moon-label">{safe_label}</div>'
        f"{safe_sub}</div>"
    )


def render_progress_page() -> None:
    st.markdown(
        """<style>
        .moons {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-around;
          gap: 20px;
          margin: 16px 0 26px;
        }
        .moon { text-align: center; color: #c7c1b4; font-size: 13px; }
        .moon-label { margin-top: 2px; font-weight: 500; color: #ece7dc; }
        .moon-sub { font-size: 11px; color: #8c877c; margin-top: 2px; }
        .disc {
          --size: 152px;
          width: var(--size);
          height: var(--size);
          border-radius: 50%;
          display: grid;
          place-items: center;
          margin: 0 auto 10px;
          background:
            radial-gradient(closest-side, #050507 89%, transparent 90%),
            conic-gradient(#f1ead9 calc(var(--v) * 10%), #202025 0);
          box-shadow: 0 0 44px -14px rgba(241, 234, 217, .5);
          font: 400 38px 'Cinzel', Georgia, serif;
          color: #f1ead9;
        }
        .verdict-card {
          background: rgba(14, 14, 18, 0.8);
          backdrop-filter: blur(16px);
          -webkit-backdrop-filter: blur(16px);
          border: 1px solid rgba(241, 234, 217, .2);
          border-radius: 26px;
          padding: 20px 24px;
          margin: 6px 0 22px;
        }
        .verdict-top {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          margin-bottom: 10px;
        }
        .verdict-badge {
          font-size: 10px;
          letter-spacing: .14em;
          text-transform: uppercase;
          color: #000;
          background: #f1ead9;
          border-radius: 999px;
          padding: 3px 11px;
          font-weight: 600;
        }
        .verdict-date { font-size: 12px; color: #8c877c; }
        .verdict-summary { color: #f3efe6; font-size: 14.5px; line-height: 1.6; margin: 0 0 10px; }
        .verdict-tip {
          font-size: 13px;
          color: #d9d1be;
          background: rgba(241, 234, 217, .07);
          border: 1px solid rgba(241, 234, 217, .14);
          border-radius: 999px;
          padding: 8px 16px;
          display: inline-block;
        }
        .strip {
          display: flex;
          gap: 18px;
          overflow-x: auto;
          padding: 18px 8px;
          margin-bottom: 24px;
          border-block: 1px solid rgba(241, 234, 217, .22);
        }
        .strip .disc {
          --size: 58px;
          font-size: 17px;
          box-shadow: none;
          margin-bottom: 6px;
        }
        .strip .moon { flex: none; }
        .cmp-note {
          background: rgba(14, 14, 18, .72);
          border: 1px solid rgba(241, 234, 217, .15);
          border-radius: 20px;
          padding: 12px 16px;
          font-size: 12.5px;
          color: #c7c1b4;
          margin-top: 8px;
          line-height: 1.5;
        }
        @media (max-width: 768px) {
          .moons { gap: 14px; }
          .moons .disc { --size: 102px; font-size: 26px; }
          .moon { min-width: 42%; font-size: 11.5px; }
          .verdict-card { padding: 16px 18px; border-radius: 22px; }
          .verdict-tip { border-radius: 16px; }
        }
        </style>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="page-head"><h2>AI Progress</h2>'
        "<p>Upload your selfie — Hollow AI scores debloat, skin & grooming and tracks every change.</p></div>",
        unsafe_allow_html=True,
    )

    entries = _progress_get_entries()
    log = {row["entry_date"]: row for row in entries}
    days = sorted(log)

    # ---------- MOON RINGS & LATEST AI VERDICT ----------
    if days:
        latest = log[days[-1]]
        recent_slice = [log[d] for d in days[-7:]]
        avg_overall = round(sum(_entry_overall(r) for r in recent_slice) / len(recent_slice), 1)
        g_latest = latest.get("grooming", 5)

        st.markdown(
            '<div class="moons">'
            + _moon_html(latest["debloat"], "Debloat", "Latest")
            + _moon_html(latest["skin"], "Skin", "Latest")
            + _moon_html(g_latest, "Grooming", "Latest")
            + _moon_html(avg_overall, "Overall Avg", f"Last {len(recent_slice)} entries")
            + "</div>",
            unsafe_allow_html=True,
        )

        # Latest AI verdict card
        if latest.get("ai_summary") or latest.get("ai_tip"):
            badge_lbl = "AI RATED" if latest.get("rated_by", "AI") == "AI" else "MANUAL"
            tip_html = (
                f'<div class="verdict-tip">Next tip: {html.escape(latest["ai_tip"])}</div>'
                if latest.get("ai_tip")
                else ""
            )
            st.markdown(
                f'<div class="verdict-card">'
                f'<div class="verdict-top">'
                f'<span class="verdict-badge">{badge_lbl}</span>'
                f'<span class="verdict-date">{html.escape(days[-1])} · Overall {_entry_overall(latest)}/10</span>'
                f'</div>'
                f'<p class="verdict-summary">{html.escape(latest.get("ai_summary") or "Score saved.")}</p>'
                f"{tip_html}</div>",
                unsafe_allow_html=True,
            )

        # 14-day timeline strip
        st.markdown(
            '<div class="strip">'
            + "".join(
                _moon_html(_entry_overall(log[d]), date.fromisoformat(d).strftime("%d %b"))
                for d in days[-14:]
            )
            + "</div>",
            unsafe_allow_html=True,
        )
    else:
        st.info("No progress photos yet. Upload your first photo below and let Hollow AI rate it automatically.")

    # ---------- UPLOAD & AI AUTO-RATE ----------
    with st.expander("Scan today's photo with AI", icon=":material/auto_awesome:", expanded=not days):
        st.caption("Best accuracy: same lighting, front camera, neutral expression, same time of day.")
        day_str = st.date_input("Date", date.today(), max_value=date.today(), key="prog_date").isoformat()
        photo = st.file_uploader("Upload selfie / progress photo", type=["jpg", "jpeg", "png", "webp"], key="prog_photo")

        if photo is not None:
            st.image(photo, width=220)

        if st.button(
            "Analyze & Save with AI",
            icon=":material/auto_awesome:",
            type="primary",
            disabled=photo is None,
            key="prog_ai_save",
            use_container_width=True,
        ):
            raw_bytes = photo.getvalue()
            prev_entry = log[days[-1]] if days else None
            prev_scores = (
                {
                    "debloat": prev_entry["debloat"],
                    "skin": prev_entry["skin"],
                    "grooming": prev_entry.get("grooming", 5),
                }
                if prev_entry and days[-1] != day_str
                else None
            )
            with st.spinner("Hollow AI is analyzing your photo and scoring debloat, skin & grooming..."):
                rating = analyze_progress_photo(
                    image_bytes=raw_bytes,
                    previous_scores=prev_scores,
                    user_profile=user_settings,
                )
            if not rating.get("ok"):
                st.error(rating.get("error") or "AI could not rate this photo.")
            else:
                try:
                    _progress_save_entry(
                        day_str=day_str,
                        raw_bytes=raw_bytes,
                        debloat=rating["debloat"],
                        skin=rating["skin"],
                        grooming=rating["grooming"],
                        ai_summary=rating["summary"],
                        ai_tip=rating["tip"],
                        rated_by="AI",
                    )
                    st.success(
                        f"AI Rated {day_str}: Debloat {rating['debloat']}/10 · "
                        f"Skin {rating['skin']}/10 · Grooming {rating['grooming']}/10"
                    )
                    st.rerun()
                except (OSError, Image.DecompressionBombError):
                    st.error("Couldn't save that photo. Try another image.")

        # Optional manual override / backup (no nested expander inside Streamlit!)
        if st.checkbox("Adjust or save scores manually instead", key="prog_manual_toggle"):
            m_debloat = st.slider("Debloat (1 puffy, 10 lean)", 1, 10, 6, key="prog_m_debloat")
            m_skin = st.slider("Skin clarity", 1, 10, 6, key="prog_m_skin")
            m_groom = st.slider("Grooming & framing", 1, 10, 6, key="prog_m_groom")
            if st.button("Save manual scores", disabled=photo is None, key="prog_m_save", use_container_width=True):
                try:
                    _progress_save_entry(
                        day_str=day_str,
                        raw_bytes=photo.getvalue(),
                        debloat=m_debloat,
                        skin=m_skin,
                        grooming=m_groom,
                        ai_summary="Manually logged check-in.",
                        ai_tip="Upload again with AI auto-rating anytime for instant feedback.",
                        rated_by="Manual",
                    )
                    st.rerun()
                except (OSError, Image.DecompressionBombError):
                    st.error("Couldn't save that photo. Try another image.")

    if not days:
        return

    # ---------- BEFORE / AFTER COMPARISON ----------
    st.subheader("Compare")
    cols = st.columns(2)
    picks = []
    for col, label, default_idx in zip(cols, ["Before", "After"], [0, len(days) - 1]):
        with col:
            chosen = st.selectbox(label, days, index=default_idx, key=f"prog_cmp_{label.lower()}")
            row = log[chosen]
            picks.append(row)
            photo_obj = _progress_get_photo(chosen)
            if photo_obj:
                st.image(photo_obj, use_container_width=True)
            note_txt = row.get("ai_summary") or "No AI note for this entry."
            st.markdown(
                f'<div class="cmp-note">'
                f'<strong>{label} ({html.escape(chosen)})</strong> · '
                f'D:{row["debloat"]} · S:{row["skin"]} · G:{row.get("grooming", 5)}<br>'
                f'{html.escape(note_txt)}</div>',
                unsafe_allow_html=True,
            )

    d_cols = st.columns(3)
    for col, key_name, label in zip(d_cols, ["debloat", "skin", "grooming"], ["Debloat", "Skin", "Grooming"]):
        before_v = picks[0].get(key_name, 5)
        after_v = picks[1].get(key_name, 5)
        col.metric(label, f"{after_v}/10", after_v - before_v)

    # ---------- HISTORY LOG & DELETE ----------
    with st.expander("Entry history & delete"):
        hist_rows = [
            {
                "Date": d,
                "Debloat": log[d]["debloat"],
                "Skin": log[d]["skin"],
                "Grooming": log[d].get("grooming", 5),
                "Overall": _entry_overall(log[d]),
                "By": log[d].get("rated_by", "AI"),
                "Tip": log[d].get("ai_tip", ""),
            }
            for d in reversed(days)
        ]
        st.dataframe(hist_rows, use_container_width=True, hide_index=True)

        del_col, btn_col = st.columns([3, 1.4], vertical_alignment="bottom")
        del_day = del_col.selectbox("Select entry to delete", list(reversed(days)), key="prog_del_pick")
        if btn_col.button("Delete entry", icon=":material/delete:", key="prog_del_btn", use_container_width=True):
            _progress_delete_entry(del_day)
            st.rerun()


# ==============================================================================
# PAGE: ANALYSIS (COMING SOON)
# ==============================================================================
def render_analysis_page() -> None:
    st.markdown(
        f"""
        <div style="text-align:center; padding:8vh 16px 28px;">
          <div class="eclipse" style="width:130px; margin:0 auto 22px;">{LOGO}</div>
          <h2 style="font-family:'Cinzel', Georgia, serif; color:#f1ead9; font-weight:400; letter-spacing:.14em; font-size:32px; margin:0 0 10px;">
            Coming Soon
          </h2>
          <p style="color:#c7c1b4; font-size:15px; max-width:440px; margin:0 auto 26px; line-height:1.6;">
            Analysis Studio is currently being upgraded. In the meantime, track your daily AI ratings in Progress or ask anything in Chat.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3, c4 = st.columns([1.2, 1.3, 1.3, 1.2])
    if c2.button("Go to Chat", icon=":material/chat:", key="cs_to_chat", use_container_width=True):
        state.page = "chat"
        st.rerun()
    if c3.button("Open Progress", icon=":material/trending_up:", key="cs_to_progress", use_container_width=True):
        state.page = "progress"
        st.rerun()


# ==============================================================================
# PAGE: SETTINGS
# ==============================================================================
def render_settings_page() -> None:
    st.markdown(
        '<div class="page-head"><h2>Settings</h2>'
        "<p>Customize your reply language, skin type, face shape, and export your chats.</p></div>",
        unsafe_allow_html=True,
    )

    tab_names = ["AI Preferences", "Data & Export"]
    if is_admin:
        tab_names = ["Profile", "AI Preferences", "Security & Data"]
    tabs = st.tabs(tab_names)

    def _render_prefs():
        lang_opts = ["Auto", "English", "Hinglish"]
        skin_opts = ["Not set", "Oily", "Dry", "Combination", "Normal", "Sensitive"]
        shape_opts = ["Not set", "Oval", "Round", "Square", "Diamond", "Heart", "Oblong"]
        with st.form("prefs_form"):
            lang = st.selectbox(
                "Reply Language",
                lang_opts,
                index=lang_opts.index(user_settings["language_pref"]) if user_settings["language_pref"] in lang_opts else 0,
            )
            skin = st.selectbox(
                "Skin Type",
                skin_opts,
                index=skin_opts.index(user_settings["skin_type"]) if user_settings["skin_type"] in skin_opts else 0,
            )
            shape = st.selectbox(
                "Face Shape",
                shape_opts,
                index=shape_opts.index(user_settings["face_shape"]) if user_settings["face_shape"] in shape_opts else 0,
            )
            save_p = st.form_submit_button("Save Preferences", type="primary")
        if save_p:
            if is_admin:
                save_user_settings(user["id"], lang, skin, shape)
            else:
                state.guest_settings = {"language_pref": lang, "skin_type": skin, "face_shape": shape}
            st.success("Preferences saved — Hollow AI will use them in your replies!")
            st.rerun()

    if is_admin:
        with tabs[0]:
            with st.form("profile_form"):
                p_name = st.text_input("Display Name", value=user["display_name"])
                p_email = st.text_input("Email", value=user["email"])
                st.caption(f"Username (ID): @{user['username']}  ·  Role: Admin")
                save_prof = st.form_submit_button("Update Profile", type="primary")
            if save_prof:
                ok, msg = update_user_profile(user["id"], p_name, p_email)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
        with tabs[1]:
            _render_prefs()
        with tabs[2]:
            with st.form("pw_change_form"):
                cur_pw = st.text_input("Current Password", type="password")
                new_pw = st.text_input("New Password", type="password", placeholder="Min 6 characters")
                new_pw2 = st.text_input("Confirm New Password", type="password")
                pw_btn = st.form_submit_button("Change Password", type="primary")
            if pw_btn:
                if new_pw != new_pw2:
                    st.error("New passwords do not match.")
                else:
                    ok, msg = change_password(user["id"], cur_pw, new_pw)
                    st.success(msg) if ok else st.error(msg)
            st.markdown("### Export Chat History")
            st.download_button(
                "Download Chat History (JSON)",
                data=_chat_export_json(),
                file_name=f"hollow_ai_chats_{user['username']}.json",
                mime="application/json",
                icon=":material/download:",
            )
    else:
        with tabs[0]:
            _render_prefs()
        with tabs[1]:
            st.markdown("### Export My Chats")
            st.caption("Chats and progress photos are saved in your current browser session.")
            st.download_button(
                "Download Chat History (JSON)",
                data=_chat_export_json(),
                file_name="hollow_ai_chats.json",
                mime="application/json",
                icon=":material/download:",
            )


# ==============================================================================
# PAGE: ADMIN PANEL (ADMIN ROLE ONLY)
# ==============================================================================
def render_admin_page() -> None:
    st.markdown(
        '<div class="page-head"><h2>Admin Control Panel</h2>'
        "<p>Manage user accounts, plans, and the PDF knowledge base powering Hollow AI.</p></div>",
        unsafe_allow_html=True,
    )

    stats = admin_get_stats()
    pdfs = _list_kb_pdfs()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Users", f"{stats['active_users']}/{stats['total_users']}")
    c2.metric("Chats", str(stats["total_chats"]))
    c3.metric("Messages", str(stats["total_messages"]))
    c4.metric("KB PDFs", str(len(pdfs)))

    tab_users, tab_kb = st.tabs(["User Management", "Knowledge Base (PDFs)"])

    with tab_users:
        all_users = admin_list_users()
        for u in all_users:
            status_txt = "Active" if u["is_active"] else "Disabled"
            header = f"{u['display_name']} (@{u['username']}) — {u['role'].upper()} · {u['plan']} · {status_txt}"
            with st.expander(header):
                st.caption(
                    f"Email: {u['email'] or '—'} · Chats: {u['chat_count']} · Messages: {u['msg_count']} · "
                    f"Joined: {u['created_at']} · Last login: {u['last_login'] or 'Never'}"
                )
                if u["role"] == "admin":
                    st.info("Admin account (protected from deletion/deactivation).")
                else:
                    col_a, col_b, col_c = st.columns(3)
                    new_plan = col_a.selectbox(
                        "Plan",
                        ["Free Plan", "Premium Plan"],
                        index=1 if u["plan"] == "Premium Plan" else 0,
                        key=f"plan_sel_{u['id']}",
                    )
                    if col_a.button("Save Plan", key=f"plan_btn_{u['id']}", use_container_width=True):
                        ok, msg = admin_set_user_plan(u["id"], new_plan)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()

                    toggle_label = "Deactivate" if u["is_active"] else "Activate"
                    if col_b.button(toggle_label, key=f"tog_{u['id']}", use_container_width=True):
                        ok, msg = admin_set_user_active(u["id"], not u["is_active"], user["id"])
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()

                    if col_c.button("Delete User", key=f"del_{u['id']}", use_container_width=True):
                        ok, msg = admin_delete_user(u["id"], user["id"])
                        if ok:
                            shutil.rmtree(_progress_dir(u["id"]), ignore_errors=True)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()

                    with st.form(f"reset_pw_form_{u['id']}"):
                        rp = st.text_input("Reset Password", type="password", placeholder="New password (min 6 chars)", key=f"rp_{u['id']}")
                        if st.form_submit_button("Apply New Password"):
                            ok, msg = admin_reset_password(u["id"], rp)
                            st.success(msg) if ok else st.error(msg)

    with tab_kb:
        st.markdown("### Upload New Guide PDF")
        new_kb_pdf = st.file_uploader("Upload PDF into `data/`", type=["pdf"], key="admin_kb_upload")
        if new_kb_pdf and st.button("Save PDF to Knowledge Base", icon=":material/upload:", key="admin_save_pdf"):
            safe_name = os.path.basename(new_kb_pdf.name)
            safe_name = re.sub(r'[<>:"/\\|?*]', "_", safe_name)
            if not safe_name.lower().endswith(".pdf"):
                st.error("Only PDF files are allowed.")
            else:
                os.makedirs("data", exist_ok=True)
                dest = os.path.join("data", safe_name)
                with open(dest, "wb") as fh:
                    fh.write(new_kb_pdf.getvalue())
                st.success(f"Saved `{safe_name}` into `data/`. Click **Rebuild FAISS Index Now** below so the bot starts using it.")
                st.rerun()

        if st.button("Rebuild FAISS Index Now", icon=":material/refresh:", key="admin_rebuild_kb"):
            with st.spinner("Rebuilding vector index from data/ ..."):
                try:
                    from rag import create_vector_store
                    create_vector_store()
                    reload_vectorstore()
                    st.success("FAISS index rebuilt and reloaded live!")
                except Exception as exc:
                    logging.exception("Rebuild failed")
                    st.error(f"Index rebuild failed: {exc}")

        st.markdown(f"### Indexed PDF Files ({len(pdfs)})")
        for idx, item in enumerate(pdfs):
            r_name, r_size, r_del = st.columns([5, 1.5, 1], vertical_alignment="center")
            r_name.markdown(f"`{item['name']}`")
            r_size.caption(f"{item['size_kb']} KB")
            if r_del.button("", icon=":material/delete:", key=f"kb_del_{idx}", help="Delete PDF"):
                target = os.path.join("data", os.path.basename(item["name"]))
                if os.path.isfile(target):
                    os.remove(target)
                    st.success(f"Deleted `{item['name']}`. Rebuild the FAISS index to remove its chunks.")
                    st.rerun()


# ==============================================================================
# ROUTER
# ==============================================================================
if state.page == "chat":
    render_chat_page()
elif state.page == "analysis":
    render_analysis_page()
elif state.page == "progress":
    render_progress_page()
elif state.page == "settings":
    render_settings_page()
elif state.page == "admin" and is_admin:
    render_admin_page()

_inject_ui_helpers(scroll_active=(state.page == "chat" and bool(state.messages)))
