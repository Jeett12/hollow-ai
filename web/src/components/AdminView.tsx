"use client";

import { useEffect, useState } from "react";
import { FileText, LogOut, ShieldCheck } from "lucide-react";
import type { KbSummaryItem } from "@/lib/types";

interface Props {
  adminUser: string;
  showSources: boolean;
  onToggleSources: (val: boolean) => void;
  onLogout: () => void;
}

export function AdminView({ adminUser, showSources, onToggleSources, onLogout }: Props) {
  const [summary, setSummary] = useState<{
    totalChunks: number;
    totalPdfs: number;
    sources: KbSummaryItem[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetch("/api/admin/kb")
      .then(async (res) => {
        if (!res.ok) throw new Error("Could not load Knowledge Base stats.");
        return res.json();
      })
      .then((data) => {
        if (active) setSummary(data);
      })
      .catch((e) => {
        if (active) setError(e instanceof Error ? e.message : "Failed to load.");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="content-wrap">
      <div className="page-head" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
        <div>
          <h2>Admin Control Panel</h2>
          <p>Signed in as @{adminUser} · Private server-side Knowledge Base &amp; mode controls.</p>
        </div>
        <button type="button" className="pill-btn" onClick={onLogout}>
          <LogOut size={15} /> Admin Logout
        </button>
      </div>

      <div className="metrics-row" style={{ marginBottom: 18 }}>
        <div className="metric-card">
          <small>Indexed Guides</small>
          <strong>{summary?.totalPdfs ?? "—"}</strong>
        </div>
        <div className="metric-card">
          <small>Verified Chunks</small>
          <strong>{summary?.totalChunks ?? "—"}</strong>
        </div>
        <div className="metric-card">
          <small>RAG Engine</small>
          <strong style={{ fontSize: 18 }}>BM25 Edge</strong>
        </div>
      </div>

      <div className="glass-card">
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
          <ShieldCheck size={17} color="#f1ead9" />
          <strong className="serif" style={{ fontWeight: 400, color: "var(--accent)", fontSize: 17 }}>
            Admin Chat Mode
          </strong>
        </div>
        <label style={{ display: "inline-flex", alignItems: "center", gap: 10, fontSize: 14, color: "var(--soft)", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={showSources}
            onChange={(e) => onToggleSources(e.target.checked)}
            style={{ accentColor: "#f1ead9" }}
          />
          Show inline PDF filename &amp; page citations in my Admin chat replies
        </label>
        <p style={{ margin: "8px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
          Public visitors never see PDF names, page numbers, or this panel — only your verified Admin session does.
        </p>
      </div>

      <div className="glass-card">
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
          <FileText size={16} color="#f1ead9" />
          <strong className="serif" style={{ fontWeight: 400, color: "var(--accent)", fontSize: 17 }}>
            Private Knowledge Base Sources
          </strong>
        </div>
        {error && <div className="alert error">{error}</div>}
        {!summary && !error && <p style={{ color: "var(--muted)", fontSize: 13 }}>Loading...</p>}
        {summary && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {summary.sources.map((item) => (
              <div
                key={item.source}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 10,
                  padding: "10px 14px",
                  borderRadius: 999,
                  background: "rgba(241,234,217,0.04)",
                  border: "1px solid var(--line)",
                  fontSize: 13,
                }}
              >
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {item.source}
                </span>
                <span className="pill-badge">{item.chunks} chunks</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
