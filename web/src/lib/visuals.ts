import type { VisualTopic } from "./types";

export const VISUAL_LABELS: Record<VisualTopic, string> = {
  skincare_layering: "AM / PM Skincare Layering Guide",
  face_shapes: "Face Shape & Haircut Reference",
  debloat_protocol: "Morning & 24h Debloat Protocol",
  posture_alignment: "Head & Neck Posture Alignment",
};

export function getVisualSvg(topic: VisualTopic): string {
  switch (topic) {
    case "skincare_layering":
      return `<svg viewBox="0 0 360 220" width="100%" xmlns="http://www.w3.org/2000/svg">
<rect x="0" y="0" width="360" height="220" rx="18" fill="#09090b" stroke="rgba(241,234,217,0.22)"/>
<text x="18" y="26" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="600" letter-spacing="1.4">SKINCARE LAYERING GUIDE</text>
<line x1="18" y1="36" x2="342" y2="36" stroke="rgba(241,234,217,0.14)"/>
<rect x="18" y="48" width="154" height="152" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<text x="32" y="68" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="10.5" font-weight="600">AM · PROTECT</text>
<rect x="30" y="78" width="130" height="24" rx="12" fill="#17171c"/><text x="41" y="94" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10">1. Gentle Cleanser</text>
<rect x="30" y="108" width="130" height="24" rx="12" fill="#17171c"/><text x="41" y="124" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10">2. Niacinamide / Vit C</text>
<rect x="30" y="138" width="130" height="24" rx="12" fill="#17171c"/><text x="41" y="154" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10">3. Light Moisturizer</text>
<rect x="30" y="168" width="130" height="24" rx="12" fill="#f1ead9"/><text x="41" y="184" fill="#000" font-family="Inter,Arial,sans-serif" font-size="10" font-weight="700">4. SPF 50+ (2 Fingers)</text>
<rect x="188" y="48" width="154" height="152" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<text x="202" y="68" fill="#c7c1b4" font-family="Inter,Arial,sans-serif" font-size="10.5" font-weight="600">PM · REPAIR</text>
<rect x="200" y="78" width="130" height="24" rx="12" fill="#17171c"/><text x="211" y="94" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10">1. Cleanser (Off SPF)</text>
<rect x="200" y="108" width="130" height="24" rx="12" fill="rgba(241,234,217,0.14)" stroke="rgba(241,234,217,0.4)"/><text x="211" y="124" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="10">2. BHA or Retinoid*</text>
<rect x="200" y="138" width="130" height="24" rx="12" fill="#17171c"/><text x="211" y="154" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10">3. Barrier Moisturizer</text>
<rect x="200" y="168" width="130" height="24" rx="12" fill="#17171c"/><text x="211" y="184" fill="#c7c1b4" font-family="Inter,Arial,sans-serif" font-size="10">4. Lip Balm Seal</text>
<text x="18" y="212" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8.5">*1 active at a time · Start 2–3x / week</text>
</svg>`;
    case "face_shapes":
      return `<svg viewBox="0 0 360 220" width="100%" xmlns="http://www.w3.org/2000/svg">
<rect x="0" y="0" width="360" height="220" rx="18" fill="#09090b" stroke="rgba(241,234,217,0.22)"/>
<text x="18" y="26" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="600" letter-spacing="1.4">FACE SHAPE &amp; HAIRCUT CHART</text>
<line x1="18" y1="36" x2="342" y2="36" stroke="rgba(241,234,217,0.14)"/>
<rect x="16" y="48" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<ellipse cx="67" cy="73" rx="12" ry="17" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="67" y="102" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">OVAL</text>
<text x="67" y="114" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Crop · Quiff · Slick</text>
<rect x="129" y="48" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<rect x="167" y="57" width="26" height="31" rx="6" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="180" y="102" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">SQUARE</text>
<text x="180" y="114" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Buzz · Crew · Part</text>
<rect x="242" y="48" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<circle cx="293" cy="73" r="15" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="293" y="102" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">ROUND</text>
<text x="293" y="114" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Fade + Top Height</text>
<rect x="16" y="132" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<polygon points="67,142 82,158 67,175 52,158" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="67" y="187" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">DIAMOND</text>
<text x="67" y="199" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Fringe · Curtains</text>
<rect x="129" y="132" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<path d="M165,151 Q180,140 195,151 L180,175 Z" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="180" y="187" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">HEART</text>
<text x="180" y="199" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Side Fringe · Flow</text>
<rect x="242" y="132" width="102" height="74" rx="14" fill="#101014" stroke="rgba(241,234,217,0.12)"/>
<rect x="282" y="142" width="22" height="33" rx="9" fill="none" stroke="#f1ead9" stroke-width="1.8"/>
<text x="293" y="187" text-anchor="middle" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">OBLONG</text>
<text x="293" y="199" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8">Layers · Side Vol</text>
</svg>`;
    case "debloat_protocol":
      return `<svg viewBox="0 0 360 208" width="100%" xmlns="http://www.w3.org/2000/svg">
<rect x="0" y="0" width="360" height="208" rx="18" fill="#09090b" stroke="rgba(241,234,217,0.22)"/>
<text x="18" y="26" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="600" letter-spacing="1.4">DEBLOAT &amp; SHARP-FACE PROTOCOL</text>
<line x1="18" y1="36" x2="342" y2="36" stroke="rgba(241,234,217,0.14)"/>
<rect x="18" y="48" width="324" height="28" rx="14" fill="#101014" stroke="rgba(241,234,217,0.1)"/>
<circle cx="34" cy="62" r="5" fill="#f1ead9"/><text x="48" y="66" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10.2">Hydrate 500ml on wake · 3L daily total</text>
<rect x="18" y="82" width="324" height="28" rx="14" fill="#101014" stroke="rgba(241,234,217,0.1)"/>
<circle cx="34" cy="96" r="5" fill="#f1ead9"/><text x="48" y="100" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10.2">Cold rinse / wrapped ice roller (2–3 min)</text>
<rect x="18" y="116" width="324" height="28" rx="14" fill="#101014" stroke="rgba(241,234,217,0.1)"/>
<circle cx="34" cy="130" r="5" fill="#f1ead9"/><text x="48" y="134" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10.2">Low junk sodium + potassium-rich foods</text>
<rect x="18" y="150" width="324" height="28" rx="14" fill="#101014" stroke="rgba(241,234,217,0.1)"/>
<circle cx="34" cy="164" r="5" fill="#f1ead9"/><text x="48" y="168" fill="#f3efe6" font-family="Inter,Arial,sans-serif" font-size="10.2">7.5–8.5h sleep + nasal breathing at rest</text>
<text x="18" y="196" fill="#4ecb82" font-family="Inter,Arial,sans-serif" font-size="8.8" font-weight="600">Sustainable leanness + posture sharpen jawline naturally</text>
</svg>`;
    case "posture_alignment":
      return `<svg viewBox="0 0 360 198" width="100%" xmlns="http://www.w3.org/2000/svg">
<rect x="0" y="0" width="360" height="198" rx="18" fill="#09090b" stroke="rgba(241,234,217,0.22)"/>
<text x="18" y="26" fill="#f1ead9" font-family="Inter,Arial,sans-serif" font-size="11" font-weight="600" letter-spacing="1.4">POSTURE &amp; CHIN-TUCK GUIDE</text>
<line x1="18" y1="36" x2="342" y2="36" stroke="rgba(241,234,217,0.14)"/>
<rect x="18" y="48" width="154" height="132" rx="14" fill="#101014" stroke="rgba(239,68,68,0.35)"/>
<text x="95" y="67" text-anchor="middle" fill="#f87171" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">TECH NECK (AVOID)</text>
<line x1="82" y1="158" x2="110" y2="104" stroke="#6b7280" stroke-width="3" stroke-linecap="round"/>
<circle cx="116" cy="91" r="14" fill="none" stroke="#f87171" stroke-width="2"/>
<line x1="82" y1="76" x2="82" y2="160" stroke="rgba(248,113,113,0.35)" stroke-dasharray="3,3"/>
<text x="95" y="172" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8.2">Hides jawline definition</text>
<rect x="188" y="48" width="154" height="132" rx="14" fill="#101014" stroke="rgba(78,203,130,0.4)"/>
<text x="265" y="67" text-anchor="middle" fill="#4ecb82" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="600">ALIGNED (TARGET)</text>
<line x1="265" y1="158" x2="265" y2="104" stroke="#4ecb82" stroke-width="3" stroke-linecap="round"/>
<circle cx="265" cy="90" r="14" fill="none" stroke="#4ecb82" stroke-width="2"/>
<line x1="265" y1="76" x2="265" y2="160" stroke="rgba(78,203,130,0.45)" stroke-dasharray="3,3"/>
<text x="265" y="172" text-anchor="middle" fill="#8c877c" font-family="Inter,Arial,sans-serif" font-size="8.2">3 × 10 chin tucks daily</text>
</svg>`;
  }
}
