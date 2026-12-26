import { NextRequest, NextResponse } from "next/server";
import {
  ADMIN_COOKIE,
  cookieOptions,
  createAdminToken,
  getAuthenticatedAdmin,
  isAdminConfigured,
  verifyAdminCredentials,
} from "@/lib/adminAuth";

export const runtime = "nodejs";

export async function GET() {
  const admin = await getAuthenticatedAdmin();
  return NextResponse.json({
    authenticated: Boolean(admin),
    username: admin?.username ?? null,
    configured: isAdminConfigured(),
  });
}

export async function POST(req: NextRequest) {
  if (!isAdminConfigured()) {
    return NextResponse.json(
      { error: "Admin credentials are not configured on the server yet (set ADMIN_USERNAME & ADMIN_PASSWORD)." },
      { status: 503 }
    );
  }
  try {
    const body = (await req.json()) as { username?: string; password?: string };
    const username = (body.username ?? "").trim();
    const password = body.password ?? "";
    if (!verifyAdminCredentials(username, password)) {
      return NextResponse.json({ error: "Invalid admin credentials." }, { status: 401 });
    }
    const token = createAdminToken(username);
    const res = NextResponse.json({ authenticated: true, username: username.toLowerCase() });
    res.cookies.set(ADMIN_COOKIE, token, cookieOptions());
    return res;
  } catch {
    return NextResponse.json({ error: "Bad request." }, { status: 400 });
  }
}

export async function DELETE() {
  const res = NextResponse.json({ authenticated: false });
  res.cookies.set(ADMIN_COOKIE, "", { ...cookieOptions(), maxAge: 0 });
  return res;
}
