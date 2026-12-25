import os
import base64
import mimetypes

CUSTOM_IMAGES_DIR = os.path.join("data", "images")

VISUAL_TOPICS = {
    "skincare_layering": "AM / PM Skincare Layering Order",
    "face_shapes": "Face Shape & Haircut Reference",
    "debloat_protocol": "Morning & 24h Debloat Protocol",
    "posture_alignment": "Head & Neck Posture Alignment",
}

_TOPIC_KEYWORDS = {
    "skincare_layering": [
        "skincare routine", "layer", "layering", "am pm", "am/pm",
        "serum", "moisturizer", "sunscreen", "cleanser", "acne routine",
        "routine order", "visual skincare", "skincare chart",
    ],
    "face_shapes": [
        "face shape", "haircut", "hairstyle", "oval", "square face",
        "round face", "diamond face", "heart face", "oblong", "hair chart",
        "beard pairing", "which cut",
    ],
    "debloat_protocol": [
        "debloat", "puffiness", "puffy", "bloat", "water retention",
        "morning reset", "jawline checklist", "sharper face",
    ],
    "posture_alignment": [
        "posture", "tech neck", "chin tuck", "forward head",
        "neck alignment", "slouch", "mewing", "tongue posture",
    ],
}


def detect_visual_topic(text: str):
    """Return a matching visual card key if the query/response benefits from a visual guide."""
    if not text:
        return None
    low = text.lower()
    for topic, keywords in _TOPIC_KEYWORDS.items():
        if any(kw in low for kw in keywords):
            return topic
    return None


def find_custom_image(query: str):
    """
    Match a user-supplied image inside data/images/ by filename keywords.
    Returns (image_path, display_name) or (None, None).
    """
    if not query or not os.path.isdir(CUSTOM_IMAGES_DIR):
        return None, None
    low = query.lower()
    exts = (".png", ".jpg", ".jpeg", ".webp")
    for fname in sorted(os.listdir(CUSTOM_IMAGES_DIR)):
        if not fname.lower().endswith(exts):
            continue
        stem = os.path.splitext(fname)[0].lower().replace("_", " ").replace("-", " ")
        tokens = [t for t in stem.split() if len(t) >= 3]
        if tokens and any(t in low for t in tokens):
            return os.path.join(CUSTOM_IMAGES_DIR, fname), fname
    return None, None


def image_file_to_data_url(path: str):
    """Read a local image file and return a base64 data URL for inline HTML display."""
    if not path or not os.path.isfile(path):
        return None
    mime, _ = mimetypes.guess_type(path)
    if not mime:
        mime = "image/png"
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{encoded}"


def _svg_skincare_layering() -> str:
    return """<svg viewBox="0 0 340 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;border-radius:12px;border:1px solid rgba(167,139,250,0.28);background:#0c0e15;">
<rect x="0" y="0" width="340" height="218" rx="12" fill="#0c0e15"/>
<text x="16" y="24" fill="#c4b5fd" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">SKINCARE LAYERING GUIDE</text>
<line x1="16" y1="33" x2="324" y2="33" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
<rect x="16" y="45" width="146" height="156" rx="10" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<text x="28" y="65" fill="#fbbf24" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.5" font-weight="700">AM · PROTECT</text>
<rect x="28" y="75" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="37" y="91" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">1. Gentle Cleanser</text>
<rect x="28" y="105" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="37" y="121" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">2. Niacinamide / Vit C</text>
<rect x="28" y="135" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="37" y="151" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">3. Light Moisturizer</text>
<rect x="28" y="165" width="122" height="24" rx="6" fill="#4c1d95" stroke="#8b5cf6" stroke-width="0.8"/>
<text x="37" y="181" fill="#ffffff" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10" font-weight="700">4. SPF 50+ (2 Fingers)</text>
<rect x="178" y="45" width="146" height="156" rx="10" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<text x="190" y="65" fill="#a78bfa" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.5" font-weight="700">PM · REPAIR</text>
<rect x="190" y="75" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="199" y="91" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">1. Cleanser (Remove SPF)</text>
<rect x="190" y="105" width="122" height="24" rx="6" fill="#2e1065" stroke="#7c3aed" stroke-width="0.8"/>
<text x="199" y="121" fill="#ede9fe" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">2. BHA or Retinoid*</text>
<rect x="190" y="135" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="199" y="151" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">3. Barrier Moisturizer</text>
<rect x="190" y="165" width="122" height="24" rx="6" fill="#1b2030"/>
<text x="199" y="181" fill="#d1d5db" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10">4. Lip Balm Seal</text>
<text x="16" y="212" fill="#6b7280" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8.5">*1 active at a time · Start 2-3x/week</text>
</svg>"""


def _svg_face_shapes() -> str:
    return """<svg viewBox="0 0 340 218" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;border-radius:12px;border:1px solid rgba(167,139,250,0.28);background:#0c0e15;">
<rect x="0" y="0" width="340" height="218" rx="12" fill="#0c0e15"/>
<text x="16" y="24" fill="#c4b5fd" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">FACE SHAPE &amp; HAIRCUT CHART</text>
<line x1="16" y1="33" x2="324" y2="33" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
<rect x="14" y="44" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<ellipse cx="63" cy="70" rx="13" ry="18" fill="none" stroke="#a78bfa" stroke-width="1.8"/>
<text x="63" y="100" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">OVAL</text>
<text x="63" y="112" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Crop · Quiff · Slick</text>
<rect x="121" y="44" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<rect x="157" y="54" width="26" height="32" rx="6" fill="none" stroke="#a78bfa" stroke-width="1.8"/>
<text x="170" y="100" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">SQUARE</text>
<text x="170" y="112" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Buzz · Crew · Part</text>
<rect x="228" y="44" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<circle cx="277" cy="70" r="16" fill="none" stroke="#a78bfa" stroke-width="1.8"/>
<text x="277" y="100" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">ROUND</text>
<text x="277" y="112" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Fade + Top Height</text>
<rect x="14" y="129" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<polygon points="63,139 78,156 63,174 48,156" fill="none" stroke="#a78bfa" stroke-width="1.8" stroke-linejoin="round"/>
<text x="63" y="186" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">DIAMOND</text>
<text x="63" y="198" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Fringe · Curtains</text>
<rect x="121" y="129" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<path d="M155,148 Q170,137 185,148 L170,174 Z" fill="none" stroke="#a78bfa" stroke-width="1.8" stroke-linejoin="round"/>
<text x="170" y="186" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">HEART</text>
<text x="170" y="198" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Side Fringe · Flow</text>
<rect x="228" y="129" width="98" height="76" rx="8" fill="#131622" stroke="rgba(255,255,255,0.08)"/>
<rect x="266" y="139" width="22" height="35" rx="9" fill="none" stroke="#a78bfa" stroke-width="1.8"/>
<text x="277" y="186" text-anchor="middle" fill="#f9fafb" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">OBLONG</text>
<text x="277" y="198" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8">Layers · Side Vol</text>
</svg>"""


def _svg_debloat_protocol() -> str:
    return """<svg viewBox="0 0 340 206" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;border-radius:12px;border:1px solid rgba(167,139,250,0.28);background:#0c0e15;">
<rect x="0" y="0" width="340" height="206" rx="12" fill="#0c0e15"/>
<text x="16" y="24" fill="#c4b5fd" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">DEBLOAT &amp; SHARP-FACE CARD</text>
<line x1="16" y1="33" x2="324" y2="33" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
<rect x="16" y="45" width="308" height="28" rx="7" fill="#131622" stroke="rgba(255,255,255,0.07)"/>
<circle cx="32" cy="59" r="6" fill="#4c1d95" stroke="#a78bfa" stroke-width="1.2"/>
<text x="46" y="63" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.2" font-weight="600">Hydrate 500ml on Wake · 3L Total Daily</text>
<rect x="16" y="79" width="308" height="28" rx="7" fill="#131622" stroke="rgba(255,255,255,0.07)"/>
<circle cx="32" cy="93" r="6" fill="#4c1d95" stroke="#a78bfa" stroke-width="1.2"/>
<text x="46" y="97" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.2" font-weight="600">Cold Rinse / Ice Roller (2-3 min gentle)</text>
<rect x="16" y="113" width="308" height="28" rx="7" fill="#131622" stroke="rgba(255,255,255,0.07)"/>
<circle cx="32" cy="127" r="6" fill="#4c1d95" stroke="#a78bfa" stroke-width="1.2"/>
<text x="46" y="131" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.2" font-weight="600">Low Junk Sodium + Potassium Foods</text>
<rect x="16" y="147" width="308" height="28" rx="7" fill="#131622" stroke="rgba(255,255,255,0.07)"/>
<circle cx="32" cy="161" r="6" fill="#4c1d95" stroke="#a78bfa" stroke-width="1.2"/>
<text x="46" y="165" fill="#f3f4f6" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.2" font-weight="600">7.5-8.5h Sleep + Nasal Breathing</text>
<text x="16" y="194" fill="#10b981" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8.8" font-weight="600">LONG-TERM: Sustainable leanness + posture sharpen jawline naturally</text>
</svg>"""


def _svg_posture_alignment() -> str:
    return """<svg viewBox="0 0 340 198" width="100%" xmlns="http://www.w3.org/2000/svg" style="display:block;border-radius:12px;border:1px solid rgba(167,139,250,0.28);background:#0c0e15;">
<rect x="0" y="0" width="340" height="198" rx="12" fill="#0c0e15"/>
<text x="16" y="24" fill="#c4b5fd" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">POSTURE &amp; CHIN-TUCK GUIDE</text>
<line x1="16" y1="33" x2="324" y2="33" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
<rect x="16" y="45" width="146" height="136" rx="10" fill="#131622" stroke="rgba(239,68,68,0.35)"/>
<text x="89" y="64" text-anchor="middle" fill="#f87171" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">TECH NECK (AVOID)</text>
<line x1="76" y1="160" x2="104" y2="104" stroke="#6b7280" stroke-width="3" stroke-linecap="round"/>
<circle cx="110" cy="91" r="14" fill="none" stroke="#f87171" stroke-width="2"/>
<line x1="76" y1="76" x2="76" y2="162" stroke="rgba(248,113,113,0.35)" stroke-dasharray="3,3" stroke-width="1.2"/>
<text x="89" y="172" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8.2">Hides jawline definition</text>
<rect x="178" y="45" width="146" height="136" rx="10" fill="#131622" stroke="rgba(16,185,129,0.4)"/>
<text x="251" y="64" text-anchor="middle" fill="#34d399" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="9.5" font-weight="700">ALIGNED (TARGET)</text>
<line x1="251" y1="160" x2="251" y2="104" stroke="#10b981" stroke-width="3" stroke-linecap="round"/>
<circle cx="251" cy="90" r="14" fill="none" stroke="#34d399" stroke-width="2"/>
<line x1="251" y1="74" x2="251" y2="162" stroke="rgba(52,211,153,0.45)" stroke-dasharray="3,3" stroke-width="1.2"/>
<text x="251" y="172" text-anchor="middle" fill="#9ca3af" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="8.2">3 x 10 chin tucks daily</text>
</svg>"""


def render_visual_svg(topic: str):
    """Return an inline dark-obsidian SVG guide card string for the given topic."""
    builders = {
        "skincare_layering": _svg_skincare_layering,
        "face_shapes": _svg_face_shapes,
        "debloat_protocol": _svg_debloat_protocol,
        "posture_alignment": _svg_posture_alignment,
    }
    fn = builders.get(topic)
    return fn() if fn else None


def visual_svg_data_url(topic: str):
    """Return a base64 data URL for the SVG card (safe against Streamlit HTML sanitization)."""
    svg = render_visual_svg(topic)
    if not svg:
        return None
    encoded = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"data:image/svg+xml;base64,{encoded}"
