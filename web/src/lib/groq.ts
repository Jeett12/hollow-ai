import type { VisualTopic } from "./types";

const GROQ_BASE = "https://api.groq.com/openai/v1";
const TEXT_MODEL = "openai/gpt-oss-120b";
const TEXT_FALLBACK_MODEL = "openai/gpt-oss-20b";
const PREFERRED_VISION = [
  "qwen/qwen3.8-27b",
  "meta-llama/llama-4-scout-17b-16e-instruct",
  "meta-llama/llama-4-maverick-17b-128e-instruct",
  "llama-3.2-90b-vision-preview",
  "llama-3.2-11b-vision-preview",
];

let cachedVisionModel: string | null = null;
let visionCheckedAt = 0;

export function getGroqApiKey(): string | null {
  const raw = process.env.GROQ_API_KEY ?? "";
  // Strip accidental surrounding quotes or whitespace pasted from .env files
  const cleaned = raw.trim().replace(/^["']+|["']+$/g, "").trim();
  return cleaned || null;
}

export async function discoverVisionModel(apiKey: string): Promise<string | null> {
  const explicit = process.env.GROQ_VISION_MODEL?.trim();
  if (explicit) return explicit;

  if (cachedVisionModel && Date.now() - visionCheckedAt < 1000 * 60 * 30) {
    return cachedVisionModel;
  }

  try {
    const res = await fetch(`${GROQ_BASE}/models`, {
      headers: { Authorization: `Bearer ${apiKey}` },
      cache: "no-store",
    });
    if (!res.ok) return PREFERRED_VISION[0];
    const data = (await res.json()) as { data?: { id: string }[] };
    const available = (data.data ?? []).map((m) => m.id);
    for (const candidate of PREFERRED_VISION) {
      if (available.includes(candidate)) {
        cachedVisionModel = candidate;
        visionCheckedAt = Date.now();
        return candidate;
      }
    }
    const fallback = available.find((id) =>
      /(vision|scout|maverick|-vl|qwen3\.8)/i.test(id)
    );
    cachedVisionModel = fallback ?? null;
    visionCheckedAt = Date.now();
    return cachedVisionModel;
  } catch {
    return PREFERRED_VISION[0];
  }
}

export interface GroqMessage {
  role: "system" | "user" | "assistant";
  content:
    | string
    | Array<{ type: "text"; text: string } | { type: "image_url"; image_url: { url: string } }>;
}

export async function callGroqChat(
  messages: GroqMessage[],
  opts?: { model?: string; temperature?: number; maxTokens?: number }
): Promise<string> {
  const apiKey = getGroqApiKey();
  if (!apiKey) {
    throw new Error("Server GROQ_API_KEY is not configured.");
  }

  const model = opts?.model ?? TEXT_MODEL;
  const send = async (useModel: string) =>
    fetch(`${GROQ_BASE}/chat/completions`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: useModel,
        temperature: opts?.temperature ?? 0.25,
        max_tokens: opts?.maxTokens ?? 1200,
        messages,
      }),
    });

  let res = await send(model);
  if (!res.ok && !opts?.model && (res.status === 429 || res.status === 404)) {
    res = await send(TEXT_FALLBACK_MODEL);
  }

  if (!res.ok) {
    const errText = await res.text().catch(() => "");
    console.error(`[Groq] HTTP ${res.status} (${model}):`, errText.slice(0, 300));
    throw new Error(`Groq HTTP ${res.status}: ${errText.slice(0, 180)}`);
  }

  const data = (await res.json()) as {
    choices?: { message?: { content?: string } }[];
  };
  return (data.choices?.[0]?.message?.content ?? "").trim();
}

export async function callGeminiVisionFallback(prompt: string, imageDataUrl: string): Promise<string | null> {
  const key = process.env.GEMINI_API_KEY?.trim() || process.env.GOOGLE_API_KEY?.trim();
  if (!key) return null;
  const match = /^data:(image\/[a-zA-Z0-9+.-]+);base64,(.+)$/.exec(imageDataUrl);
  if (!match) return null;
  const [, mimeType, b64] = match;

  for (const model of ["gemini-2.0-flash", "gemini-1.5-flash"]) {
    try {
      const res = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(key)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{ parts: [{ text: prompt }, { inline_data: { mime_type: mimeType, data: b64 } }] }],
          }),
        }
      );
      if (!res.ok) continue;
      const data = (await res.json()) as {
        candidates?: { content?: { parts?: { text?: string }[] } }[];
      };
      const text = (data.candidates?.[0]?.content?.parts ?? [])
        .map((p) => p.text ?? "")
        .join("")
        .trim();
      if (text) return text;
    } catch {
      continue;
    }
  }
  return null;
}

const VISUAL_KEYWORDS: Record<VisualTopic, string[]> = {
  skincare_layering: [
    "skincare routine", "layering", "layer", "am pm", "am/pm",
    "serum", "moisturizer", "sunscreen", "cleanser", "acne routine", "skincare chart",
  ],
  face_shapes: [
    "face shape", "haircut", "hairstyle", "oval face", "square face",
    "round face", "diamond face", "heart face", "oblong", "hair chart", "which cut",
  ],
  debloat_protocol: [
    "debloat", "puffiness", "puffy", "water retention", "morning reset", "sharp face",
  ],
  posture_alignment: [
    "posture", "tech neck", "chin tuck", "forward head", "neck alignment", "slouch", "mewing",
  ],
};

export function detectVisualTopic(text: string): VisualTopic | undefined {
  const low = (text || "").toLowerCase();
  const triggers = [
    "chart", "diagram", "visual", "guide", "show me", "dikha", "bhej",
    "layering", "face shape", "haircut", "debloat", "posture", "chin tuck", "skincare routine",
  ];
  if (!triggers.some((t) => low.includes(t))) return undefined;

  for (const [topic, keywords] of Object.entries(VISUAL_KEYWORDS) as [VisualTopic, string[]][]) {
    if (keywords.some((kw) => low.includes(kw))) return topic;
  }
  return undefined;
}
