"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  ArrowDown,
  ArrowUp,
  BarChart3,
  Droplets,
  Dumbbell,
  History,
  ImagePlus,
  Lock,
  Menu,
  MessageSquare,
  PanelLeftClose,
  Plus,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  TrendingUp,
  X,
} from "lucide-react";
import { AdminView } from "./AdminView";
import { EclipseOrb, HollowLogo } from "./Logo";
import { ProgressView } from "./ProgressView";
import { SettingsView } from "./SettingsView";
import { VisualGuideCard } from "./VisualGuideCard";
import { compressImageToDataUrl } from "@/lib/image";
import type {
  ChatMessage,
  ChatThread,
  PageId,
  ProgressEntry,
  UserPreferences,
  VisualTopic,
} from "@/lib/types";

const LS_CHATS = "hollow_chats_v1";
const LS_PREFS = "hollow_prefs_v1";
const LS_PROGRESS = "hollow_progress_v1";

const DEFAULT_PREFS: UserPreferences = {
  languagePref: "Auto",
  skinType: "Not set",
  faceShape: "Not set",
};

const STARTERS = [
  {
    icon: Sparkles,
    label: "Analyze my face",
    prompt: "Analyze my face. Tell me what photo to upload and what you will check.",
  },
  {
    icon: Dumbbell,
    label: "Get workout plan",
    prompt: "Make me a simple weekly workout plan. Ask for any details you need.",
  },
  {
    icon: Droplets,
    label: "Skincare routine",
    prompt: "Build me a simple AM and PM skincare routine and show the layering chart.",
  },
  {
    icon: BarChart3,
    label: "Improve my looks",
    prompt: "Give me practical steps to improve my grooming, posture and style.",
  },
];

const GREETINGS = new Set([
  "hi", "hii", "hiii", "hello", "helloo", "hey", "heyy", "yo", "sup",
  "namaste", "hola", "bhai", "bro", "gm", "gn", "good morning", "good evening", "new chat",
]);

function isGreetingOnly(text: string): boolean {
  const norm = text.toLowerCase().replace(/[^a-z0-9\s]/g, "").trim();
  if (!norm || GREETINGS.has(norm)) return true;
  const words = norm.split(/\s+/);
  return words.length <= 2 && words.every((w) => GREETINGS.has(w));
}

function shouldAutoTitle(currentTitle: string, messages: ChatMessage[]): boolean {
  const norm = currentTitle.toLowerCase().replace(/[^a-z0-9\s]/g, "").trim();
  if (norm && norm !== "new chat" && !isGreetingOnly(norm)) return false;
  const userMsgs = messages.filter((m) => m.role === "user" && !m.error);
  const substantive = userMsgs.filter((m) => !isGreetingOnly(m.content));
  return substantive.length >= 2 || (userMsgs.length >= 3 && substantive.length >= 1);
}

function makeId(): string {
  return `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
}

export function HollowApp() {
  const [hydrated, setHydrated] = useState(false);
  const [page, setPage] = useState<PageId>("chat");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [chats, setChats] = useState<ChatThread[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [olderExpanded, setOlderExpanded] = useState(false);
  const [prefs, setPrefs] = useState<UserPreferences>(DEFAULT_PREFS);
  const [progressEntries, setProgressEntries] = useState<ProgressEntry[]>([]);

  // Composer state
  const [draft, setDraft] = useState("");
  const [attachedImg, setAttachedImg] = useState<{ dataUrl: string; name: string } | null>(null);
  const [sending, setSending] = useState(false);
  const [showScrollBtn, setShowScrollBtn] = useState(false);

  // Admin portal state
  const [adminUser, setAdminUser] = useState<string | null>(null);
  const [adminShowSources, setAdminShowSources] = useState(true);
  const [showAdminLogin, setShowAdminLogin] = useState(false);
  const [adUsername, setAdUsername] = useState("");
  const [adPassword, setAdPassword] = useState("");
  const [adError, setAdError] = useState<string | null>(null);
  const [adLoading, setAdLoading] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const isAdmin = Boolean(adminUser);
  const activeChat = chats.find((c) => c.id === activeChatId) ?? null;
  const messages = activeChat?.messages ?? [];

  // Hydrate local storage + mobile default sidebar collapsed + ?portal=admin check
  useEffect(() => {
    try {
      const savedChats = localStorage.getItem(LS_CHATS);
      if (savedChats) {
        const parsed = JSON.parse(savedChats) as ChatThread[];
        if (Array.isArray(parsed)) setChats(parsed);
      }
      const savedPrefs = localStorage.getItem(LS_PREFS);
      if (savedPrefs) setPrefs({ ...DEFAULT_PREFS, ...(JSON.parse(savedPrefs) as Partial<UserPreferences>) });
      const savedProg = localStorage.getItem(LS_PROGRESS);
      if (savedProg) {
        const parsed = JSON.parse(savedProg) as ProgressEntry[];
        if (Array.isArray(parsed)) setProgressEntries(parsed);
      }
    } catch {
      // Ignore corrupt localStorage entries
    }

    if (window.innerWidth <= 768) {
      setSidebarOpen(false);
    }

    const params = new URLSearchParams(window.location.search);
    if (params.get("portal") === "admin") {
      setShowAdminLogin(true);
    }

    fetch("/api/admin/auth")
      .then((r) => r.json())
      .then((d: { authenticated?: boolean; username?: string | null }) => {
        if (d.authenticated && d.username) {
          setAdminUser(d.username);
          setShowAdminLogin(false);
          if (params.get("portal") === "admin") setPage("admin");
        }
      })
      .catch(() => {});

    setHydrated(true);
  }, []);

  // Persist to localStorage
  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(LS_CHATS, JSON.stringify(chats.slice(0, 30)));
    } catch {
      // Storage quota full — silently keep in RAM
    }
  }, [chats, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(LS_PREFS, JSON.stringify(prefs));
    } catch {}
  }, [prefs, hydrated]);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(LS_PROGRESS, JSON.stringify(progressEntries));
    } catch {}
  }, [progressEntries, hydrated]);

  // Keep textarea auto-sized neatly
  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(140, el.scrollHeight)}px`;
  }, [draft]);

  function handleScroll() {
    const el = scrollRef.current;
    if (!el) return;
    const dist = el.scrollHeight - el.scrollTop - el.clientHeight;
    setShowScrollBtn(dist > 110);
  }

  function scrollToBottom() {
    const el = scrollRef.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }

  function go(nextPage: PageId) {
    setPage(nextPage);
    if (window.innerWidth <= 768) setSidebarOpen(false);
  }

  function startNewChat() {
    setActiveChatId(null);
    setDraft("");
    setAttachedImg(null);
    setPage("chat");
    if (window.innerWidth <= 768) setSidebarOpen(false);
  }

  function openChat(chatId: string) {
    setActiveChatId(chatId);
    setPage("chat");
    if (window.innerWidth <= 768) setSidebarOpen(false);
  }

  function deleteChat(chatId: string) {
    setChats((prev) => prev.filter((c) => c.id !== chatId));
    if (activeChatId === chatId) setActiveChatId(null);
  }

  async function handleImagePick(file: File | undefined) {
    if (!file) return;
    try {
      const dataUrl = await compressImageToDataUrl(file, 960, 0.82);
      setAttachedImg({ dataUrl, name: file.name });
    } catch {
      alert("Could not read that image. Please choose a JPG, PNG, or WebP photo.");
    }
  }

  async function sendMessage(overrideText?: string) {
    const text = (overrideText ?? draft).trim();
    const img = overrideText ? null : attachedImg;
    if ((!text && !img) || sending) return;

    const promptText = text || "Analyze this photo and give me clear, practical tips.";
    const userMsg: ChatMessage = {
      id: makeId(),
      role: "user",
      content: promptText,
      imageDataUrl: img?.dataUrl,
      imageName: img?.name,
      createdAt: Date.now(),
    };

    let targetChatId = activeChatId;
    let historyBefore: ChatMessage[] = [];
    let currentTitle = "New chat";

    if (!targetChatId || !chats.some((c) => c.id === targetChatId)) {
      targetChatId = makeId();
      const newThread: ChatThread = {
        id: targetChatId,
        title: "New chat",
        messages: [userMsg],
        updatedAt: Date.now(),
      };
      setChats((prev) => [newThread, ...prev]);
      setActiveChatId(targetChatId);
    } else {
      const existing = chats.find((c) => c.id === targetChatId)!;
      historyBefore = existing.messages.filter((m) => !m.error);
      currentTitle = existing.title;
      setChats((prev) =>
        [
          {
            ...existing,
            messages: [...existing.messages, userMsg],
            updatedAt: Date.now(),
          },
          ...prev.filter((c) => c.id !== targetChatId),
        ]
      );
    }

    setPage("chat");
    setDraft("");
    setAttachedImg(null);
    if (fileRef.current) fileRef.current.value = "";
    setSending(true);
    setTimeout(scrollToBottom, 60);

    let botMsg: ChatMessage;
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: promptText,
          history: historyBefore.slice(-8).map((m) => ({ role: m.role, content: m.content })),
          imageDataUrl: img?.dataUrl,
          preferences: prefs,
          adminShowSources: isAdmin ? adminShowSources : false,
        }),
      });
      const data = (await res.json()) as {
        text?: string;
        visualTopic?: VisualTopic;
        error?: string;
      };
      if (!res.ok || !data.text) {
        botMsg = {
          id: makeId(),
          role: "assistant",
          content: data.error ?? "Something went wrong getting a reply. Please try again.",
          error: true,
          createdAt: Date.now(),
        };
      } else {
        botMsg = {
          id: makeId(),
          role: "assistant",
          content: data.text,
          visualTopic: data.visualTopic,
          createdAt: Date.now(),
        };
      }
    } catch {
      botMsg = {
        id: makeId(),
        role: "assistant",
        content: "Network error — please check your connection and send again.",
        error: true,
        createdAt: Date.now(),
      };
    }

    const updatedMsgs = [...historyBefore, userMsg, botMsg];
    setChats((prev) =>
      prev.map((c) =>
        c.id === targetChatId
          ? { ...c, messages: [...c.messages, botMsg], updatedAt: Date.now() }
          : c
      )
    );
    setSending(false);
    setTimeout(scrollToBottom, 80);

    // Smart AI title after 2-3 real user messages (never "Hi")
    if (shouldAutoTitle(currentTitle, updatedMsgs)) {
      fetch("/api/title", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: updatedMsgs.slice(-6).map((m) => ({ role: m.role, content: m.content })),
        }),
      })
        .then((r) => r.json())
        .then((d: { title?: string | null }) => {
          if (d.title) {
            setChats((prev) =>
              prev.map((c) => (c.id === targetChatId ? { ...c, title: d.title! } : c))
            );
          }
        })
        .catch(() => {});
    }
  }

  async function handleAdminLogin(e: React.FormEvent) {
    e.preventDefault();
    setAdLoading(true);
    setAdError(null);
    try {
      const res = await fetch("/api/admin/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: adUsername, password: adPassword }),
      });
      const data = (await res.json()) as { authenticated?: boolean; username?: string; error?: string };
      if (!res.ok || !data.authenticated) {
        setAdError(data.error ?? "Invalid admin credentials.");
        return;
      }
      setAdminUser(data.username ?? adUsername);
      setAdPassword("");
      setShowAdminLogin(false);
      setPage("admin");
    } catch {
      setAdError("Network error. Please try again.");
    } finally {
      setAdLoading(false);
    }
  }

  async function handleAdminLogout() {
    await fetch("/api/admin/auth", { method: "DELETE" }).catch(() => {});
    setAdminUser(null);
    setPage("chat");
  }

  function saveProgressEntry(entry: ProgressEntry) {
    setProgressEntries((prev) => {
      const rest = prev.filter((p) => p.date !== entry.date);
      return [...rest, entry].sort((a, b) => a.date.localeCompare(b.date));
    });
  }

  function deleteProgressEntry(date: string) {
    setProgressEntries((prev) => prev.filter((p) => p.date !== date));
  }

  function clearAllLocalData() {
    setChats([]);
    setActiveChatId(null);
    setProgressEntries([]);
    setPrefs(DEFAULT_PREFS);
    localStorage.removeItem(LS_CHATS);
    localStorage.removeItem(LS_PROGRESS);
    localStorage.removeItem(LS_PREFS);
  }

  // Hidden Admin Login Screen
  if (showAdminLogin && !isAdmin) {
    return (
      <main className="scroll-area" style={{ height: "100dvh", display: "grid", alignItems: "center" }}>
        <div style={{ width: "100%" }}>
          <div className="center-hero" style={{ paddingTop: "2vh" }}>
            <EclipseOrb compact />
            <h2>HOLLOW AI</h2>
            <p style={{ letterSpacing: "0.18em", textTransform: "uppercase", fontSize: 11.5 }}>
              Admin Portal
            </p>
          </div>
          <form className="glass-card auth-card" onSubmit={handleAdminLogin}>
            <div className="field">
              <label htmlFor="ad-u">Admin ID</label>
              <input
                id="ad-u"
                type="text"
                autoComplete="username"
                placeholder="Admin username"
                value={adUsername}
                onChange={(e) => setAdUsername(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="ad-p">Admin Password</label>
              <input
                id="ad-p"
                type="password"
                autoComplete="current-password"
                placeholder="Enter password"
                value={adPassword}
                onChange={(e) => setAdPassword(e.target.value)}
                required
              />
            </div>
            {adError && <div className="alert error">{adError}</div>}
            <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 8 }}>
              <button type="submit" className="pill-btn primary" disabled={adLoading}>
                {adLoading ? "Verifying..." : "Enter Admin Portal"}
              </button>
              <button
                type="button"
                className="pill-btn"
                onClick={() => {
                  setShowAdminLogin(false);
                  const url = new URL(window.location.href);
                  url.searchParams.delete("portal");
                  window.history.replaceState({}, "", url.toString());
                }}
              >
                Back to Hollow AI
              </button>
            </div>
          </form>
        </div>
      </main>
    );
  }

  const recentTop = chats.slice(0, 3);
  const olderChats = chats.slice(3);

  return (
    <div className={`shell ${sidebarOpen ? "" : "sidebar-closed"}`}>
      <div className="backdrop" onClick={() => setSidebarOpen(false)} aria-hidden="true" />

      {/* LEFT SIDEBAR (PC & MOBILE DRAWER) */}
      <aside className="sidebar" aria-label="Navigation sidebar">
        <div className="sb-top">
          <div className="brand">
            <HollowLogo size={22} />
            <span>HOLLOW AI</span>
          </div>
          <button
            type="button"
            className="icon-circle"
            aria-label="Close sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <PanelLeftClose size={16} />
          </button>
        </div>

        <nav className="sb-nav">
          <button type="button" className={`nav-pill ${page === "chat" ? "active" : ""}`} onClick={() => go("chat")}>
            <MessageSquare size={17} /> Chat
          </button>
          <button type="button" className={`nav-pill ${page === "progress" ? "active" : ""}`} onClick={() => go("progress")}>
            <TrendingUp size={17} /> Progress
          </button>
          <button type="button" className={`nav-pill ${page === "analysis" ? "active" : ""}`} onClick={() => go("analysis")}>
            <BarChart3 size={17} /> Analysis
          </button>
          <button type="button" className={`nav-pill ${page === "settings" ? "active" : ""}`} onClick={() => go("settings")}>
            <Settings size={17} /> Settings
          </button>
          {isAdmin && (
            <button type="button" className={`nav-pill ${page === "admin" ? "active" : ""}`} onClick={() => go("admin")}>
              <ShieldCheck size={17} /> Admin Panel
            </button>
          )}
        </nav>

        <div className="sb-section">Recent Chats</div>
        <button
          type="button"
          className="nav-pill"
          style={{ borderColor: "var(--line)", marginBottom: 8 }}
          onClick={startNewChat}
        >
          <Plus size={16} /> New chat
        </button>

        <div className="sb-chats">
          {recentTop.length === 0 ? (
            <div style={{ fontSize: 12.5, color: "var(--muted)", padding: "4px 10px" }}>
              No previous chats yet.
            </div>
          ) : (
            <>
              {recentTop.map((c) => (
                <div key={c.id} className="sb-chat-row">
                  <button
                    type="button"
                    className={`sb-chat-btn ${page === "chat" && activeChatId === c.id ? "active" : ""}`}
                    onClick={() => openChat(c.id)}
                    title={c.title}
                  >
                    <span className="sb-chat-title">{c.title}</span>
                    <span className="sb-chat-meta">
                      {c.messages.length} {c.messages.length === 1 ? "msg" : "msgs"}
                    </span>
                  </button>
                  <button
                    type="button"
                    className="sb-del-btn"
                    aria-label="Delete chat"
                    onClick={() => deleteChat(c.id)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
              {olderChats.length > 0 && (
                <>
                  <button
                    type="button"
                    className="sb-older-toggle"
                    onClick={() => setOlderExpanded((v) => !v)}
                  >
                    {olderExpanded ? "Hide older chats" : `Older chats (${olderChats.length})`}
                  </button>
                  {olderExpanded &&
                    olderChats.map((c) => (
                      <div key={c.id} className="sb-chat-row">
                        <button
                          type="button"
                          className={`sb-chat-btn ${page === "chat" && activeChatId === c.id ? "active" : ""}`}
                          onClick={() => openChat(c.id)}
                        >
                          <span className="sb-chat-title">{c.title}</span>
                          <span className="sb-chat-meta">
                            {c.messages.length} {c.messages.length === 1 ? "msg" : "msgs"}
                          </span>
                        </button>
                        <button
                          type="button"
                          className="sb-del-btn"
                          aria-label="Delete chat"
                          onClick={() => deleteChat(c.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    ))}
                </>
              )}
            </>
          )}
        </div>

        <div className="sb-footer">
          <div className="sb-user">
            <span>{isAdmin ? `@${adminUser}` : "Guest"}</span>
            <span className={`pill-badge ${isAdmin ? "solid" : ""}`}>
              {isAdmin ? "ADMIN" : "FREE"}
            </span>
          </div>
          {!isAdmin && (
            <button
              type="button"
              className="sb-admin-link"
              onClick={() => {
                setSidebarOpen(false);
                setShowAdminLogin(true);
              }}
            >
              <Lock size={12} /> Admin
            </button>
          )}
        </div>
      </aside>

      {/* MAIN AREA */}
      <main className="main">
        <header className="topbar">
          <div className="topbar-left">
            {!sidebarOpen && (
              <button
                type="button"
                className="icon-circle"
                aria-label="Open menu"
                onClick={() => setSidebarOpen(true)}
              >
                <Menu size={18} />
              </button>
            )}
            {!sidebarOpen && (
              <div className="brand">
                <HollowLogo size={20} />
                <span>HOLLOW AI</span>
              </div>
            )}
          </div>

          <div className="topbar-right">
            {page === "chat" && messages.length > 0 && (
              <button type="button" className="pill-btn" style={{ padding: "7px 14px", fontSize: 12.5 }} onClick={startNewChat}>
                <Plus size={14} /> New chat
              </button>
            )}
            <div className="online-pill">
              <span className="online-dot" /> Online
            </div>
          </div>
        </header>

        <div className="scroll-area" ref={scrollRef} onScroll={handleScroll}>
          {page === "chat" && (
            <div className="chat-wrap">
              {messages.length === 0 ? (
                <>
                  <section className="hero">
                    <div>
                      <h1>
                        Look better.
                        <br />
                        Think higher.
                        <br />
                        Ascend.
                      </h1>
                      <p className="hero-sub">
                        {isAdmin ? "Hollow AI · Be Humble" : "Your private AI grooming & glow-up coach"}
                      </p>
                    </div>
                    <EclipseOrb />
                  </section>

                  <div className="starters">
                    {STARTERS.map((s) => {
                      const Icon = s.icon;
                      return (
                        <button
                          key={s.label}
                          type="button"
                          className="starter-pill"
                          onClick={() => sendMessage(s.prompt)}
                        >
                          <Icon size={17} />
                          <span>{s.label}</span>
                        </button>
                      );
                    })}
                  </div>

                  {recentTop.length > 0 && (
                    <div className="recent-strip">
                      <div className="recent-label">Continue Recent Chats</div>
                      <div className="recent-grid">
                        {recentTop.map((c) => (
                          <button
                            key={c.id}
                            type="button"
                            className="recent-chip"
                            onClick={() => openChat(c.id)}
                          >
                            <span style={{ display: "inline-flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                              <History size={14} />
                              <span>{c.title}</span>
                            </span>
                            <small>{c.messages.length} msgs</small>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <>
                  {messages.map((m) =>
                    m.role === "user" ? (
                      <div key={m.id} className="msg-row user">
                        <div className="user-bubble">
                          {m.imageDataUrl && <img src={m.imageDataUrl} alt={m.imageName ?? "Uploaded photo"} />}
                          <span style={{ whiteSpace: "pre-wrap" }}>{m.content}</span>
                        </div>
                      </div>
                    ) : (
                      <div key={m.id} className="msg-row assistant">
                        <div className="ai-avatar">
                          <HollowLogo size={14} />
                        </div>
                        <div className={`ai-bubble ${m.error ? "error-text" : ""}`}>
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                          {m.visualTopic && <VisualGuideCard topic={m.visualTopic} />}
                        </div>
                      </div>
                    )
                  )}
                  {sending && (
                    <div className="msg-row assistant">
                      <div className="ai-avatar">
                        <HollowLogo size={14} />
                      </div>
                      <div className="ai-bubble">
                        <div className="typing-dots" aria-label="Hollow AI is thinking">
                          <i />
                          <i />
                          <i />
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {page === "progress" && (
            <ProgressView
              entries={progressEntries}
              preferences={prefs}
              onSave={saveProgressEntry}
              onDelete={deleteProgressEntry}
            />
          )}

          {page === "analysis" && (
            <div className="center-hero">
              <EclipseOrb compact />
              <h2>Coming Soon</h2>
              <p>
                Analysis Studio is currently being upgraded. In the meantime, track your daily AI ratings in Progress or ask anything in Chat.
              </p>
              <div style={{ display: "flex", justifyContent: "center", gap: 10, flexWrap: "wrap" }}>
                <button type="button" className="pill-btn primary" onClick={() => go("chat")}>
                  <MessageSquare size={15} /> Go to Chat
                </button>
                <button type="button" className="pill-btn" onClick={() => go("progress")}>
                  <TrendingUp size={15} /> Open Progress
                </button>
              </div>
            </div>
          )}

          {page === "settings" && (
            <SettingsView
              preferences={prefs}
              chats={chats}
              onSavePreferences={setPrefs}
              onClearAll={clearAllLocalData}
            />
          )}

          {page === "admin" && isAdmin && adminUser && (
            <AdminView
              adminUser={adminUser}
              showSources={adminShowSources}
              onToggleSources={setAdminShowSources}
              onLogout={handleAdminLogout}
            />
          )}
        </div>

        {/* Scroll-to-bottom floating arrow */}
        {page === "chat" && messages.length > 0 && showScrollBtn && (
          <button
            type="button"
            className="scroll-arrow"
            aria-label="Scroll to latest message"
            onClick={scrollToBottom}
          >
            <ArrowDown size={19} />
          </button>
        )}

        {/* Chat Composer */}
        {page === "chat" && (
          <div className="composer-dock">
            <div className="composer-inner">
              {attachedImg && (
                <div className="attach-preview">
                  <img src={attachedImg.dataUrl} alt={attachedImg.name} />
                  <span>{attachedImg.name}</span>
                  <button
                    type="button"
                    className="sb-del-btn"
                    style={{ width: 22, height: 22 }}
                    aria-label="Remove attachment"
                    onClick={() => setAttachedImg(null)}
                  >
                    <X size={13} />
                  </button>
                </div>
              )}
              <div className="composer-box">
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  style={{ display: "none" }}
                  onChange={(e) => handleImagePick(e.target.files?.[0])}
                />
                <button
                  type="button"
                  className="icon-circle"
                  style={{ borderColor: "transparent", background: "transparent" }}
                  aria-label="Attach photo"
                  title="Attach photo"
                  onClick={() => fileRef.current?.click()}
                >
                  <ImagePlus size={18} />
                </button>
                <textarea
                  ref={textareaRef}
                  rows={1}
                  placeholder="Ask me anything..."
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      sendMessage();
                    }
                  }}
                />
                <button
                  type="button"
                  className="send-btn"
                  aria-label="Send message"
                  disabled={sending || (!draft.trim() && !attachedImg)}
                  onClick={() => sendMessage()}
                >
                  <ArrowUp size={18} />
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
