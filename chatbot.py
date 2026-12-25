import base64
import io
import json
import os
import urllib.error
import urllib.request

from dotenv import load_dotenv
from groq import Groq
from langchain_community.vectorstores import FAISS
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from PIL import Image
from pypdf import PdfReader
import streamlit as st

from tools import (
    build_skincare_routine,
    calculate_glowup_plan,
    get_debloat_checklist,
    recommend_haircut,
    send_visual_guide,
)
from visuals import detect_visual_topic, find_custom_image

load_dotenv()


def _get_secret(key: str, default=None):
    """Read a key from Streamlit Cloud secrets first, then environment/.env."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)


# API Keys
api_key = _get_secret("GROQ_API_KEY")
gemini_api_key = _get_secret("GEMINI_API_KEY") or _get_secret("GOOGLE_API_KEY")
explicit_vision_model = _get_secret("GROQ_VISION_MODEL")

# Groq Text LLM (verified active on this API key)
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.25,
    api_key=api_key,
)

# Load local Vector Store (Hollow AI knowledge base)
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
vectorstore = FAISS.load_local(
    "faiss_index",
    embeddings,
    allow_dangerous_deserialization=True,
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 8})


def reload_vectorstore():
    """Reload FAISS index from disk after admin updates PDFs/rebuilds index."""
    global vectorstore, retriever
    vectorstore = FAISS.load_local(
        "faiss_index",
        embeddings,
        allow_dangerous_deserialization=True,
    )
    retriever = vectorstore.as_retriever(search_kwargs={"k": 8})
    return True


def _format_rag_context(docs, include_sources: bool = True) -> str:
    """Format retrieved FAISS chunks, optionally hiding filenames/pages from normal users."""
    blocks = []
    for doc in docs:
        raw_source = str(doc.metadata.get("source", "Unknown source"))
        normalized = raw_source.replace("\\", "/").lower()
        if "data/images/" in normalized:
            continue
        content = (doc.page_content or "").strip()
        if not content:
            continue
        if include_sources:
            source_name = os.path.basename(raw_source)
            page = doc.metadata.get("page")
            if isinstance(page, int):
                label = f"{source_name} | Page {page + 1}"
            else:
                label = source_name
            blocks.append(f"[Source: {label}]\n{content}")
        else:
            blocks.append(content)
    return "\n\n".join(blocks)

# Tool Registry
tools = [
    build_skincare_routine,
    recommend_haircut,
    get_debloat_checklist,
    calculate_glowup_plan,
    send_visual_guide,
]
TOOL_MAP = {t.name: t for t in tools}
llm_with_tools = llm.bind_tools(tools)

# Cached Groq vision model lookup
_VISION_MODEL_CACHE = {"checked": False, "model": None}


def _discover_groq_vision_model():
    """Return an available vision-capable Groq model for this API key, if any."""
    if explicit_vision_model:
        return explicit_vision_model
    if _VISION_MODEL_CACHE["checked"]:
        return _VISION_MODEL_CACHE["model"]

    _VISION_MODEL_CACHE["checked"] = True
    if not api_key:
        return None

    preferred = [
        "qwen/qwen3.8-27b",
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "llama-3.2-90b-vision-preview",
        "llama-3.2-11b-vision-preview",
    ]
    try:
        client = Groq(api_key=api_key)
        available = [m.id for m in client.models.list().data]
        for candidate in preferred:
            if candidate in available:
                _VISION_MODEL_CACHE["model"] = candidate
                return candidate
        for model_id in available:
            low = model_id.lower()
            if any(tag in low for tag in ("vision", "scout", "maverick", "-vl")):
                _VISION_MODEL_CACHE["model"] = model_id
                return model_id
    except Exception:
        pass
    return None


def extract_pdf_text(file_bytes: bytes, max_chars: int = 16000):
    """
    Extract readable text from an uploaded PDF file.
    Returns (text, page_count, error_message).
    """
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        page_count = len(reader.pages)
        chunks = []
        total = 0
        for idx, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if not page_text:
                continue
            block = f"[Page {idx}]\n{page_text}"
            chunks.append(block)
            total += len(block)
            if total >= max_chars:
                break
        combined = "\n\n".join(chunks)[:max_chars]
        if not combined.strip():
            return "", page_count, "No selectable text found (this PDF may be scanned images only)."
        return combined, page_count, None
    except Exception as e:
        return "", 0, f"Could not read PDF: {e}"


def prepare_image_b64(file_bytes: bytes, max_dim: int = 1024):
    """Resize/compress an uploaded image to JPEG base64 for vision models & chat preview."""
    img = Image.open(io.BytesIO(file_bytes))
    if img.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", img.size, (16, 18, 26))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    img.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82, optimize=True)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode("utf-8"), raw


def _call_groq_vision(prompt: str, b64_jpeg: str, model_id: str) -> str:
    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=model_id,
        temperature=0.4,
        max_tokens=900,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64_jpeg}"},
                    },
                ],
            }
        ],
    )
    return completion.choices[0].message.content or ""


def _call_gemini_vision(prompt: str, b64_jpeg: str, key: str) -> str:
    payload = json.dumps(
        {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "image/jpeg", "data": b64_jpeg}},
                    ]
                }
            ]
        }
    ).encode("utf-8")

    last_error = None
    for model_name in ("gemini-2.0-flash", "gemini-1.5-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            parts = data["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
        except urllib.error.HTTPError as he:
            last_error = f"HTTP {he.code}"
        except Exception as e:
            last_error = str(e)
    raise RuntimeError(f"Gemini vision failed ({last_error})")


def _format_history(chat_history, max_turns: int = 6):
    """Convert recent Streamlit session messages into LangChain tuples."""
    if not chat_history:
        return []
    formatted = []
    for msg in chat_history[-max_turns:]:
        role = msg.get("role")
        content = msg.get("content", "")
        if role == "user" and content:
            formatted.append(("human", content))
        elif role == "assistant" and content:
            formatted.append(("ai", content))
    return formatted


def _should_show_visual(user_input: str, tool_visual: str = None):
    if tool_visual and tool_visual != "none":
        return tool_visual
    low = (user_input or "").lower()
    visual_triggers = (
        "chart", "diagram", "visual", "image", "pic", "photo",
        "show me", "dikha", "bhej", "send", "guide", "layering",
        "face shape", "haircut", "debloat", "posture", "chin tuck",
        "skincare routine",
    )
    if any(t in low for t in visual_triggers):
        return detect_visual_topic(user_input)
    return None


def get_multimodal_response(
    user_input: str,
    chat_history=None,
    image_bytes: bytes = None,
    image_name: str = None,
    pdf_text: str = None,
    pdf_name: str = None,
    user_profile: dict = None,
    show_sources: bool = False,
) -> dict:
    """
    Returns a dict:
      {
        "text": str,
        "visual_topic": str | None,       # built-in dark SVG visual guide card
        "custom_image": str | None,       # matched file path inside data/images/
        "custom_image_name": str | None,
      }
    """
    result = {
        "text": "",
        "visual_topic": None,
        "custom_image": None,
        "custom_image_name": None,
    }

    try:
        query_for_rag = (user_input or "").strip() or "looksmaxxing skincare grooming guide"
        docs = retriever.invoke(query_for_rag)
        rag_context = _format_rag_context(docs, include_sources=show_sources)
        if not rag_context:
            rag_context = "No matching passages found in the internal knowledge base."

        # Check for custom user-added reference image in data/images/
        custom_path, custom_name = find_custom_image(user_input)
        if custom_path:
            result["custom_image"] = custom_path
            result["custom_image_name"] = custom_name

        # Optional personalization from user Settings
        profile_lines = []
        if user_profile:
            lang = user_profile.get("language_pref", "Auto")
            if lang and lang != "Auto":
                profile_lines.append(f"- Preferred reply language: {lang}")
            skin = user_profile.get("skin_type", "Not set")
            if skin and skin != "Not set":
                profile_lines.append(f"- User's skin type: {skin}")
            shape = user_profile.get("face_shape", "Not set")
            if shape and shape != "Not set":
                profile_lines.append(f"- User's face shape: {shape}")
        profile_block = ""
        if profile_lines:
            profile_block = "\n\nUser Profile Preferences:\n" + "\n".join(profile_lines)

        if show_sources:
            kb_heading = "PDF Knowledge Base (PRIMARY SOURCE OF TRUTH — retrieved from the user's PDF guides):"
            source_rules = (
                "- **Ground every answer in the PDF Knowledge Base above.** Use the exact methods, protocols, steps, and explanations from these PDFs as your primary source. Do NOT replace the PDF's advice with generic tips or invent details that are not in the retrieved passages.\n"
                "- **Cite your sources inline** using the PDF filename and page number provided above, e.g., `(Hyoid bone guide.pdf, Page 3)`.\n"
                "- If the retrieved PDF excerpts do not contain enough information to answer a specific question, **say clearly** that your PDF guides don't cover that exact detail (and briefly ask if they want general tips or to clarify the topic).\n"
                "- If a user uploads a separate PDF, prioritize that uploaded PDF when they ask about it and cite page numbers like `(Page 2)`."
            )
            vision_source_rule = "base them directly on the PDF Knowledge Base below and cite the source PDF & page number like `(EyebrowMaxxing.pdf, Page 2)`."
            final_source_rule = "inline PDF citations like `(Guide.pdf, Page 2)`"
            fallback_msg = "Ask me about skincare, debloating, haircuts, physique, or style — or attach a PDF/image!"
        else:
            kb_heading = "Internal Verified Knowledge (use silently as your primary source):"
            source_rules = (
                "- Base every method, protocol, step, and recommendation directly on the verified knowledge above.\n"
                "- **NEVER mention PDFs, files, filenames, page numbers, documents, or 'knowledge base' to the user.** Speak naturally as Hollow AI's own expertise.\n"
                "- If the retrieved context does not cover a specific detail, answer helpfully and concisely without mentioning PDFs or missing files."
            )
            vision_source_rule = "base them directly on the verified knowledge below without ever mentioning PDFs, filenames, or page numbers."
            final_source_rule = "NO PDF mentions, NO filenames, and NO page numbers"
            fallback_msg = "Ask me about skincare, debloating, haircuts, physique, or style — or attach a photo!"

        # ---------- IMAGE ANALYSIS PATH ----------
        if image_bytes:
            b64_jpeg, _ = prepare_image_b64(image_bytes)
            user_q = (user_input or "").strip() or (
                "Analyze this image carefully from a helpful, constructive looksmaxxing & grooming perspective. "
                "Give practical tips on hair/framing, skincare/lighting, posture, or whatever is shown."
            )
            pdf_addon = f"\n\nUploaded PDF Reference ({pdf_name}):\n{pdf_text[:4000]}" if (pdf_text and show_sources) else ""
            vision_prompt = f"""You are **Hollow AI** — a sharp, supportive looksmaxxing & grooming coach.
Match the user's language (English or Hinglish) unless overridden by User Profile Preferences. Keep it concise with clean bullet points (no wide tables).
Be honest, constructive, and encouraging — never harsh or demeaning.
When giving methods, steps, or recommendations, {vision_source_rule} Never recommend dangerous DIY harm (like bonesmashing, extreme starvation, or self-harm), and note to consult a doctor for prescription or hormonal interventions.
If the image is a skincare product label, document, or chart, read it carefully and answer directly from what you see.
If it is a portrait/selfie, comment constructively on grooming, apparent face-shape cues, hairstyle framing, skin/lighting, and actionable next steps.

{kb_heading}
{rag_context}{pdf_addon}{profile_block}

User Request: {user_q}"""

            vision_model = _discover_groq_vision_model()
            if vision_model:
                try:
                    reply = _call_groq_vision(vision_prompt, b64_jpeg, vision_model)
                    if reply.strip():
                        result["text"] = reply
                        result["visual_topic"] = _should_show_visual(user_q + " " + reply)
                        return result
                except Exception:
                    pass

            if gemini_api_key:
                try:
                    reply = _call_gemini_vision(vision_prompt, b64_jpeg, gemini_api_key)
                    if reply.strip():
                        result["text"] = reply
                        result["visual_topic"] = _should_show_visual(user_q + " " + reply)
                        return result
                except Exception:
                    pass

            result["text"] = (
                f"Maine **{image_name or 'your image'}** chat mein display kar di hai, "
                "lekin abhi is Groq API key pe koi **Vision model** active nahi mila.\n\n"
                "**Image analysis on karne ke 2 tarike:**\n"
                "- **Option 1 (Recommended):** `.env` ya Streamlit Secrets mein `GEMINI_API_KEY` add karo (Google AI Studio free key — `AIza...` format).\n"
                "- **Option 2:** Agar tere Groq account pe koi vision model enable ho, to `GROQ_VISION_MODEL` set kar do.\n\n"
                "Tab tak bata de image mein kya dikh raha hai (face shape, acne, product label, etc.) — main exact advice de dunga!"
            )
            result["visual_topic"] = _should_show_visual(user_q)
            return result

        # ---------- TEXT / PDF RAG PATH ----------
        pdf_block = ""
        if pdf_text and show_sources:
            pdf_block = (
                f"\n\nUploaded User PDF ({pdf_name or 'document.pdf'}):\n"
                f"{pdf_text}\n"
                "*(Prioritize answering directly from this uploaded PDF when the user asks about it.)*"
            )

        system_prompt = f"""You are **Hollow AI** — a sharp, honest, modern looksmaxxing & self-improvement coach.

{kb_heading}
{rag_context}{pdf_block}{profile_block}

Core Rules:
{source_rules}
- Tone: Direct, confident, supportive, and natural — like a knowledgeable older brother / stylist who actually wants the user to level up. Never robotic or preachy.
- Language: Match the user's vibe. If they speak English, reply in crisp English. If they speak Hinglish (Hindi + English mix), reply naturally in Hinglish so it feels effortless.
- Keep responses well-structured, concise, and actionable. Prefer clean bullet points over wide multi-column tables so replies fit smoothly inside a compact chat widget.
- Only call tools when they directly help the user's request without overriding the PDF guides:
  - `build_skincare_routine` for building a custom AM/PM skin routine
  - `recommend_haircut` for face shape / haircut / beard / styling recommendations
  - `get_debloat_checklist` for puffiness / debloating checklists
  - `calculate_glowup_plan` for 30-day glow-up roadmaps
  - `send_visual_guide` when a visual chart/card helps the user ('skincare_layering', 'face_shapes', 'debloat_protocol', 'posture_alignment')
- Casual chat / greetings: Respond naturally, warmly, with slight swagger — keep it brief and ask what aspect of their glow-up they want to dial in today.
- Safety: Never recommend dangerous physical harm (such as bonesmashing, extreme starvation/crash diets, unverified caustic chemicals, or self-harm), and never insult or demean someone's appearance. For prescription drugs or hormonal interventions mentioned in any guide, briefly remind the user to consult a qualified doctor before using them rather than giving dosing instructions.
- Use minimal emojis (0-2 max per response).
"""

        messages = [("system", system_prompt)]
        messages.extend(_format_history(chat_history))
        messages.append(("human", user_input))

        response = llm_with_tools.invoke(messages)

        tool_visual_topic = None
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_outputs = []
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call.get("args", {})
                tool_fn = TOOL_MAP.get(tool_name)
                if tool_fn:
                    try:
                        out = tool_fn.invoke(tool_args)
                    except Exception as te:
                        out = f"Tool error: {te}"
                else:
                    out = "Tool not found"

                if tool_name == "send_visual_guide" and "VISUAL_TOPIC=" in str(out):
                    topic_token = str(out).split("VISUAL_TOPIC=", 1)[1].split("|", 1)[0].strip()
                    if topic_token and topic_token != "none":
                        tool_visual_topic = topic_token

                tool_outputs.append(f"[{tool_name}]\n{out}")

            final_prompt = f"""You are Hollow AI — a sharp, supportive looksmaxxing & grooming coach.
Match the user's language (English or Hinglish).

User asked: {user_input}

{kb_heading}
{rag_context}{pdf_block}

Tool Outputs (use only as supplemental structure where aligned with the verified knowledge):
{chr(10).join(tool_outputs)}

Present the advice clearly in Hollow AI's voice using clean, compact bullet points (avoid wide multi-column tables), {final_source_rule}, and minimal emojis (0-2 max). Stay strictly faithful to the verified knowledge and never recommend dangerous DIY harm or unprescribed drug/hormone dosing (advise consulting a doctor for medical/hormonal items). If a visual card is attached, briefly mention it."""

            final_response = llm.invoke(final_prompt)
            result["text"] = final_response.content or "\n\n".join(tool_outputs)
        else:
            result["text"] = response.content or fallback_msg

        result["visual_topic"] = _should_show_visual(user_input, tool_visual_topic)
        return result

    except Exception as e:
        result["text"] = f"Error: {str(e)}"
        return result


def generate_chat_title(messages: list[dict]) -> str | None:
    """Generate a concise 2-5 word title summarizing the conversation so far."""
    snippets = []
    for m in messages[-6:]:
        role = m.get("role")
        content = (m.get("content") or "").strip()
        if role in ("user", "assistant") and content and not m.get("error"):
            label = "User" if role == "user" else "Assistant"
            snippets.append(f"{label}: {content[:240]}")
    if not snippets:
        return None
    convo = "\n".join(snippets)
    prompt = (
        "Generate a short, natural 2 to 5 word chat title describing the main topic of this conversation. "
        "Do NOT use greetings like Hi or Hello. Do NOT include quotes, periods, emojis, or prefixes like 'Title:'. "
        "Reply with ONLY the title.\n\n"
        f"{convo}"
    )
    try:
        resp = llm.invoke(prompt)
        raw = (resp.content or "").strip()
        first_line = raw.splitlines()[0].strip() if raw else ""
        cleaned = first_line.strip("\"'`.,:;!?- ")
        words = cleaned.split()[:6]
        title = " ".join(words)[:42].strip()
        if title and title.lower() not in {"hi", "hii", "hello", "hey", "new chat", "greeting", "chat"}:
            return title
    except Exception:
        pass
    return None


def _clamp_score(val, default: int = 6) -> int:
    try:
        n = int(round(float(val)))
        return max(1, min(10, n))
    except Exception:
        return default


def _parse_json_object(raw: str) -> dict | None:
    import re
    text = (raw or "").strip()
    if not text:
        return None
    # Strip markdown fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        try:
            obj = json.loads(match.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def analyze_progress_photo(
    image_bytes: bytes,
    previous_scores: dict | None = None,
    user_profile: dict | None = None,
) -> dict:
    """
    Use the active Vision model (Groq qwen/qwen3.8-27b or Gemini fallback)
    to constructively rate a daily progress photo on debloat, skin, and grooming (1-10).
    Returns:
      {"ok": True, "debloat": int, "skin": int, "grooming": int, "summary": str, "tip": str}
      or {"ok": False, "error": str}
    """
    if not image_bytes:
        return {"ok": False, "error": "No image provided."}

    try:
        b64_jpeg, _ = prepare_image_b64(image_bytes)
    except Exception as exc:
        return {"ok": False, "error": f"Could not process image: {exc}"}

    lang = "English or Hinglish matching the user (default crisp English)"
    if user_profile and user_profile.get("language_pref") in ("English", "Hinglish"):
        lang = user_profile["language_pref"]

    prev_note = ""
    if previous_scores:
        prev_note = (
            f"\nPrevious check-in baseline for consistency: "
            f"debloat={previous_scores.get('debloat')}/10, "
            f"skin={previous_scores.get('skin')}/10, "
            f"grooming={previous_scores.get('grooming')}/10. "
            "Adjust fairly based on visible differences (remember lighting/angle affect perception)."
        )

    prompt = f"""You are **Hollow AI** — an honest, supportive, constructive looksmaxxing & grooming coach evaluating a daily progress photo.
Carefully inspect the image for ONLY observable cosmetic/grooming cues:
- `debloat` (1-10): apparent facial puffiness vs lean definition under current lighting/angle (10 = very sharp/lean look, 1 = very puffy).
- `skin` (1-10): visible skin clarity, evenness, oil/dryness balance, and texture under current lighting.
- `grooming` (1-10): hair neatness/framing, eyebrows, facial hair tidiness, posture/presentation.

Rules:
- Be realistic, fair, and encouraging — never harsh, insulting, or demeaning. Do not rate unchangeable genetics.
- If the photo is NOT a person/face (e.g., blank/object/document), return {{"ok": false, "error": "Please upload a clear face or selfie photo for progress rating."}}.
- Reply in {lang}.
- Output ONLY valid JSON (no markdown fences, no extra prose) in this exact format:
{{
  "ok": true,
  "debloat": 7,
  "skin": 7,
  "grooming": 8,
  "summary": "1-2 concise sentences summarizing what looks strong and what to notice today (mention lighting/angle if relevant).",
  "tip": "One short, practical, healthy action tip for tomorrow."
}}{prev_note}"""

    raw_reply = ""
    last_err = None

    vision_model = _discover_groq_vision_model()
    if vision_model:
        try:
            raw_reply = _call_groq_vision(prompt, b64_jpeg, vision_model)
        except Exception as exc:
            last_err = str(exc)

    if not raw_reply and gemini_api_key:
        try:
            raw_reply = _call_gemini_vision(prompt, b64_jpeg, gemini_api_key)
        except Exception as exc:
            last_err = str(exc)

    if not raw_reply:
        return {"ok": False, "error": last_err or "No Vision model is available right now."}

    parsed = _parse_json_object(raw_reply)
    if not parsed:
        return {"ok": False, "error": "AI returned an unreadable rating format. Please try again."}

    if parsed.get("ok") is False:
        return {
            "ok": False,
            "error": str(parsed.get("error") or "Please upload a clear selfie/portrait photo."),
        }

    return {
        "ok": True,
        "debloat": _clamp_score(parsed.get("debloat"), 6),
        "skin": _clamp_score(parsed.get("skin"), 6),
        "grooming": _clamp_score(parsed.get("grooming"), 6),
        "summary": str(parsed.get("summary") or "Solid check-in! Keep consistent lighting for sharper comparisons.").strip()[:380],
        "tip": str(parsed.get("tip") or "Stay hydrated, hit 7.5-8h sleep, and keep your AM/PM skincare consistent.").strip()[:220],
    }


def get_response(user_input: str, chat_history=None) -> str:
    """Backward-compatible text-only wrapper."""
    return get_multimodal_response(user_input, chat_history=chat_history)["text"]
