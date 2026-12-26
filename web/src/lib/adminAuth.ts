import crypto from "crypto";
import { cookies } from "next/headers";

export const ADMIN_COOKIE = "hollow_admin_session";
const MAX_AGE_SECONDS = 60 * 60 * 24 * 7; // 7 days

function getSecret(): string {
  return (
    process.env.SESSION_SECRET?.trim() ||
    `${process.env.ADMIN_PASSWORD ?? ""}:${process.env.GROQ_API_KEY ?? ""}:hollow-ai-v1`
  );
}

function safeEqual(a: string, b: string): boolean {
  const ba = Buffer.from(a, "utf8");
  const bb = Buffer.from(b, "utf8");
  if (ba.length !== bb.length) return false;
  return crypto.timingSafeEqual(ba, bb);
}

function sign(payload: string): string {
  return crypto.createHmac("sha256", getSecret()).update(payload).digest("base64url");
}

export function isAdminConfigured(): boolean {
  return Boolean(process.env.ADMIN_USERNAME?.trim() && process.env.ADMIN_PASSWORD?.trim());
}

export function verifyAdminCredentials(username: string, password: string): boolean {
  const expectedUser = (process.env.ADMIN_USERNAME ?? "").trim().toLowerCase();
  const expectedPass = (process.env.ADMIN_PASSWORD ?? "").trim();
  if (!expectedUser || !expectedPass) return false;
  return safeEqual(username.trim().toLowerCase(), expectedUser) && safeEqual(password, expectedPass);
}

export function createAdminToken(username: string): string {
  const exp = Math.floor(Date.now() / 1000) + MAX_AGE_SECONDS;
  const payload = Buffer.from(JSON.stringify({ u: username.trim().toLowerCase(), r: "admin", exp })).toString("base64url");
  return `${payload}.${sign(payload)}`;
}

export function verifyAdminToken(token: string | undefined): { username: string } | null {
  if (!token || !isAdminConfigured()) return null;
  const dot = token.indexOf(".");
  if (dot <= 0) return null;
  const payload = token.slice(0, dot);
  const sig = token.slice(dot + 1);
  if (!safeEqual(sig, sign(payload))) return null;
  try {
    const parsed = JSON.parse(Buffer.from(payload, "base64url").toString("utf8")) as {
      u?: string;
      r?: string;
      exp?: number;
    };
    if (parsed.r !== "admin" || !parsed.u || !parsed.exp) return null;
    if (parsed.exp < Math.floor(Date.now() / 1000)) return null;
    return { username: parsed.u };
  } catch {
    return null;
  }
}

export async function getAuthenticatedAdmin(): Promise<{ username: string } | null> {
  const jar = await cookies();
  const token = jar.get(ADMIN_COOKIE)?.value;
  return verifyAdminToken(token);
}

export function cookieOptions() {
  return {
    httpOnly: true,
    sameSite: "lax" as const,
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: MAX_AGE_SECONDS,
  };
}
