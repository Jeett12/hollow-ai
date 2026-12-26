import { NextRequest, NextResponse } from "next/server";
import { getAuthenticatedAdmin } from "@/lib/adminAuth";
import {
  callGeminiVisionFallback,
  callGroqChat,
  detectVisualTopic,
  discoverVisionModel,
  getGroqApiKey,
  type GroqMessage,
} from "@/lib/groq";
import { retrieveKnowledge } from "@/lib/rag";
import type { UserPreferences } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 30;

interface IncomingMessage {
  role: "user" | "assistant";
  content: string;
}

export async function POST(req: NextRequest) {
  try {
    const body = (await req.json()) as {
      message?: string;
      history?: IncomingMessage[];
      imageDataUrl?: string;
      preferences?: Partial<UserPreferences>;
      adminShowSources?: boolean;
    };

    const userInput = (body.message ?? "").trim().slice(0, 4000);
    const imageDataUrl =
      typeof body.imageDataUrl === "string" &&
      /^data:image\/(png|jpeg|jpg|webp);base64,/i.test(body.imageDataUrl) &&
      body.imageDataUrl.length < 6_000_000
        ? body.imageDataUrl
        : undefined;

    if (!userInput && !imageDataUrl) {
      return NextResponse.json({ error: "Please enter a message or attach a photo." }, { status: 400 });
    }

    const admin = await getAuthenticatedAdmin();
    const showSources = Boolean(admin && body.adminShowSources !== false);

    const apiKey = getGroqApiKey();
    if (!apiKey) {
      return NextResponse.json(
        { error: "Server API key is missing. Add GROQ_API_KEY in Vercel environment variables." },
        { status: 500 }
      );
    }

    const query = userInput || "looksmaxxing skincare grooming guide";
    const ragContext = retrieveKnowledge(query, 8, showSources);

    const prefs = body.preferences ?? {};
    const profileLines: string[] = [];
    if (prefs.languagePref && prefs.languagePref !== "Auto") {
      profileLines.push(`- Preferred reply language: ${prefs.languagePref}`);
    }
    if (prefs.skinType && prefs.skinType !== "Not set") {
      profileLines.push(`- User's skin type: ${prefs.skinType}`);
    }
    if (prefs.faceShape && prefs.faceShape !== "Not set") {
      profileLines.push(`- User's face shape: ${prefs.faceShape}`);
    }
    const profileBlock = profileLines.length ? `\n\nUser Preferences:\n${profileLines.join("\n")}` : "";

    const kbHeading = showSources
      ? "PDF Knowledge Base (PRIMARY SOURCE — cite exact filename and page number):"
      : "Internal Verified Knowledge (use silently as your primary source):";

    const sourceRule = showSources
      ? "- Ground every answer in the PDF Knowledge Base above and cite inline like `(Hyoid bone guide.pdf, Page 3)`. If a detail is not covered, say so clearly."
      : "- Ground every method, protocol, and recommendation directly in the verified knowledge above.\n- NEVER mention PDFs, files, filenames, page numbers, documents, or 'knowledge base' to the user. Speak naturally as Hollow AI.";

    // ---------- IMAGE / VISION PATH ----------
    if (imageDataUrl) {
      const visionPrompt = `You are **Hollow AI** — a sharp, supportive looksmaxxing & grooming coach.
Match the user's language (English or Hinglish) unless overridden by User Preferences. Keep it crisp with clean bullet points (no wide tables).
Be honest, constructive, and encouraging — never harsh or demeaning. Never recommend dangerous DIY harm (like bonesmashing, extreme starvation, or self-harm), and note to consult a doctor for prescription or hormonal items.
If the image is a skincare product label, document, or chart, read it carefully and answer directly from what you see.
If it is a portrait/selfie, comment constructively on grooming, apparent face-shape cues, hairstyle framing, skin/lighting, and actionable next steps.

${kbHeading}
${ragContext || "No direct passage matched."}${profileBlock}

Rules:
${sourceRule}

User Request: ${userInput || "Analyze this photo and give clear, practical grooming & glow-up advice."}`;

      const visionModel = await discoverVisionModel(apiKey);
      let reply = "";
      if (visionModel) {
        try {
          reply = await callGroqChat(
            [
              {
                role: "user",
                content: [
                  { type: "text", text: visionPrompt },
                  { type: "image_url", image_url: { url: imageDataUrl } },
                ],
              },
            ],
            { model: visionModel, temperature: 0.35, maxTokens: 950 }
          );
        } catch (err) {
          console.error("[/api/chat vision] Groq failed:", err);
          reply = "";
        }
      }

      if (!reply) {
        const gemReply = await callGeminiVisionFallback(visionPrompt, imageDataUrl);
        if (gemReply) reply = gemReply;
      }

      if (!reply) {
        return NextResponse.json(
          { error: "Vision analysis failed (check GROQ_API_KEY in Vercel if this persists)." },
          { status: 503 }
        );
      }

      return NextResponse.json({
        text: reply,
        visualTopic: detectVisualTopic(`${userInput} ${reply}`),
      });
    }

    // ---------- TEXT RAG PATH ----------
    const systemPrompt = `You are **Hollow AI** — a sharp, honest, modern looksmaxxing & self-improvement coach.

${kbHeading}
${ragContext || "No direct passage matched — answer concisely and safely using sound grooming/softmaxxing principles."}${profileBlock}

Core Rules:
${sourceRule}
- Tone: Direct, confident, supportive, and natural — like a knowledgeable older brother / stylist. Never robotic or preachy.
- Language: Match the user's vibe (crisp English or natural Hinglish) unless overridden by User Preferences.
- Formatting: Clean ChatGPT/Gemini style — concise paragraphs, crisp bullet points, clear headings only when helpful. Avoid wide multi-column tables on small screens.
- Casual greetings ("hi", "hello", "hey"): Keep it brief, warm, slightly confident, and ask what area they want to dial in today (skin, jawline, hair, posture, physique, style).
- Safety: Never recommend dangerous physical harm (bonesmashing, extreme starvation/crash diets, unverified caustic chemicals, or self-harm). For prescription drugs or hormonal interventions, briefly advise consulting a qualified doctor rather than giving dosing instructions.
- Minimal emojis (0–2 max).`;

    const history: GroqMessage[] = (Array.isArray(body.history) ? body.history : [])
      .slice(-8)
      .filter((m) => (m.role === "user" || m.role === "assistant") && typeof m.content === "string" && m.content.trim())
      .map((m) => ({ role: m.role, content: m.content.slice(0, 2000) }));

    const messages: GroqMessage[] = [
      { role: "system", content: systemPrompt },
      ...history,
      { role: "user", content: userInput },
    ];

    const text = await callGroqChat(messages, { temperature: 0.25, maxTokens: 1200 });
    return NextResponse.json({
      text: text || "Ask me about skincare, debloating, haircuts, posture, physique, or attach a photo!",
      visualTopic: detectVisualTopic(userInput),
    });
  } catch (err) {
    const message = err instanceof Error ? err.message : "Unexpected error";
    console.error("[/api/chat] Error:", message);
    if (message.includes("HTTP 401") || message.toLowerCase().includes("invalid api key")) {
      return NextResponse.json(
        { error: "Server GROQ_API_KEY appears invalid. Please update it in Vercel Settings and redeploy." },
        { status: 502 }
      );
    }
    if (message.includes("429")) {
      return NextResponse.json(
        { error: "High traffic right now — wait a few seconds and send again." },
        { status: 429 }
      );
    }
    return NextResponse.json({ error: "Could not generate a response right now. Please try again." }, { status: 500 });
  }
}
