import { NextRequest, NextResponse } from "next/server";
import { callGroqChat, getGroqApiKey } from "@/lib/groq";

export const runtime = "nodejs";

export async function POST(req: NextRequest) {
  try {
    if (!getGroqApiKey()) {
      return NextResponse.json({ title: null });
    }
    const body = (await req.json()) as {
      messages?: { role: string; content: string }[];
    };
    const snippets = (Array.isArray(body.messages) ? body.messages : [])
      .slice(-6)
      .filter((m) => (m.role === "user" || m.role === "assistant") && m.content?.trim())
      .map((m) => `${m.role === "user" ? "User" : "Assistant"}: ${m.content.trim().slice(0, 220)}`);

    if (snippets.length === 0) {
      return NextResponse.json({ title: null });
    }

    const raw = await callGroqChat(
      [
        {
          role: "user",
          content:
            "Generate a short, natural 2 to 5 word chat title describing the main topic of this conversation. " +
            "Do NOT use greetings like Hi or Hello. Do NOT include quotes, periods, emojis, or prefixes like 'Title:'. " +
            "Reply with ONLY the title.\n\n" +
            snippets.join("\n"),
        },
      ],
      { temperature: 0.2, maxTokens: 32 }
    );

    const cleaned = (raw.split("\n")[0] ?? "")
      .replace(/^["'`.,:;!?\s-]+|["'`.,:;!?\s-]+$/g, "")
      .split(/\s+/)
      .slice(0, 5)
      .join(" ")
      .slice(0, 40)
      .trim();

    if (!cleaned || /^(hi+|hello+|hey+|new chat|greeting|chat)$/i.test(cleaned)) {
      return NextResponse.json({ title: null });
    }
    return NextResponse.json({ title: cleaned });
  } catch {
    return NextResponse.json({ title: null });
  }
}
