import { NextRequest, NextResponse } from "next/server";
import {
  callGeminiVisionFallback,
  callGroqChat,
  discoverVisionModel,
  getGroqApiKey,
} from "@/lib/groq";
import type { UserPreferences } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 30;

function clamp(val: unknown, fallback = 6): number {
  const n = Math.round(Number(val));
  if (!Number.isFinite(n)) return fallback;
  return Math.max(1, Math.min(10, n));
}

function parseJsonObject(raw: string): Record<string, unknown> | null {
  const cleaned = raw.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
  try {
    const obj = JSON.parse(cleaned) as unknown;
    if (obj && typeof obj === "object" && !Array.isArray(obj)) {
      return obj as Record<string, unknown>;
    }
  } catch {
    const match = /\{[\s\S]*\}/.exec(cleaned);
    if (match) {
      try {
        const obj = JSON.parse(match[0]) as unknown;
        if (obj && typeof obj === "object" && !Array.isArray(obj)) {
          return obj as Record<string, unknown>;
        }
      } catch {
        return null;
      }
    }
  }
  return null;
}

export async function POST(req: NextRequest) {
  try {
    const apiKey = getGroqApiKey();
    if (!apiKey) {
      return NextResponse.json(
        { ok: false, error: "Server GROQ_API_KEY is not configured." },
        { status: 500 }
      );
    }

    const body = (await req.json()) as {
      imageDataUrl?: string;
      previousScores?: { debloat?: number; skin?: number; grooming?: number } | null;
      preferences?: Partial<UserPreferences>;
    };

    const imageDataUrl = body.imageDataUrl ?? "";
    if (!/^data:image\/(png|jpeg|jpg|webp);base64,/i.test(imageDataUrl) || imageDataUrl.length > 6_000_000) {
      return NextResponse.json({ ok: false, error: "Please upload a valid photo (JPG, PNG, or WebP)." }, { status: 400 });
    }

    const lang =
      body.preferences?.languagePref === "Hinglish" || body.preferences?.languagePref === "English"
        ? body.preferences.languagePref
        : "crisp English";

    const prev = body.previousScores
      ? `\nPrevious check-in baseline for consistency: debloat=${body.previousScores.debloat}/10, skin=${body.previousScores.skin}/10, grooming=${body.previousScores.grooming}/10. Adjust fairly based on visible differences.`
      : "";

    const prompt = `You are **Hollow AI** — an honest, supportive, constructive looksmaxxing & grooming coach evaluating a daily progress photo.
Carefully inspect the image for ONLY observable cosmetic/grooming cues:
- "debloat" (1-10): apparent facial puffiness vs lean definition under current lighting/angle.
- "skin" (1-10): visible skin clarity, evenness, oil/dryness balance, texture under current lighting.
- "grooming" (1-10): hair neatness/framing, eyebrows, facial hair tidiness, presentation.

Rules:
- Be realistic, fair, and encouraging — never harsh, insulting, or demeaning. Do not rate unchangeable genetics.
- If the photo is NOT a person/face (e.g., blank, object, document), return {"ok": false, "error": "Please upload a clear face or selfie photo for progress rating."}.
- Reply in ${lang}.
- Output ONLY valid JSON (no markdown fences, no extra prose):
{
  "ok": true,
  "debloat": 7,
  "skin": 7,
  "grooming": 8,
  "summary": "1-2 concise sentences summarizing observable strengths and lighting/angle notes.",
  "tip": "One short, practical, healthy action tip for tomorrow."
}${prev}`;

    let raw = "";
    let lastErr = "";
    const model = await discoverVisionModel(apiKey);
    if (model) {
      try {
        raw = await callGroqChat(
          [
            {
              role: "user",
              content: [
                { type: "text", text: prompt },
                { type: "image_url", image_url: { url: imageDataUrl } },
              ],
            },
          ],
          { model, temperature: 0.25, maxTokens: 320 }
        );
      } catch (err) {
        lastErr = err instanceof Error ? err.message : String(err);
        console.error("[/api/progress] Groq vision failed:", lastErr);
        raw = "";
      }
    }

    if (!raw) {
      raw = (await callGeminiVisionFallback(prompt, imageDataUrl)) ?? "";
    }
    if (!raw) {
      if (lastErr.includes("HTTP 401") || lastErr.toLowerCase().includes("invalid api key")) {
        return NextResponse.json(
          { ok: false, error: "Server GROQ_API_KEY appears invalid. Please update it in Vercel Settings and redeploy." },
          { status: 502 }
        );
      }
      if (lastErr.includes("429")) {
        return NextResponse.json(
          { ok: false, error: "High traffic right now — please wait a few seconds and retry." },
          { status: 429 }
        );
      }
      return NextResponse.json({ ok: false, error: "Vision model is temporarily unavailable." }, { status: 503 });
    }

    const parsed = parseJsonObject(raw);
    if (!parsed) {
      return NextResponse.json({ ok: false, error: "Could not read AI rating format. Please retry." }, { status: 502 });
    }
    if (parsed.ok === false) {
      return NextResponse.json({
        ok: false,
        error: String(parsed.error ?? "Please upload a clear face or selfie photo."),
      });
    }

    return NextResponse.json({
      ok: true,
      debloat: clamp(parsed.debloat, 6),
      skin: clamp(parsed.skin, 6),
      grooming: clamp(parsed.grooming, 6),
      summary: String(parsed.summary ?? "Solid check-in! Keep consistent lighting for accurate comparisons.").slice(0, 360),
      tip: String(parsed.tip ?? "Stay hydrated, get 7.5–8.5h sleep, and stay consistent with AM/PM skincare.").slice(0, 220),
    });
  } catch {
    return NextResponse.json({ ok: false, error: "Rating failed. Please try another photo." }, { status: 500 });
  }
}
