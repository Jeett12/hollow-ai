"use client";

import { useMemo, useRef, useState } from "react";
import { Sparkles, Trash2, Upload } from "lucide-react";
import { compressImageToDataUrl } from "@/lib/image";
import type { ProgressEntry, UserPreferences } from "@/lib/types";

interface Props {
  entries: ProgressEntry[];
  preferences: UserPreferences;
  onSave: (entry: ProgressEntry) => void;
  onDelete: (date: string) => void;
}

function todayIso(): string {
  const now = new Date();
  const off = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - off).toISOString().slice(0, 10);
}

function formatDay(iso: string): string {
  const d = new Date(`${iso}T12:00:00`);
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short" });
}

function overall(entry: ProgressEntry): number {
  return Math.round(((entry.debloat + entry.skin + entry.grooming) / 3) * 10) / 10;
}

function Moon({ value, label, sub }: { value: number; label: string; sub?: string }) {
  return (
    <div className="moon">
      <div className="disc" style={{ "--v": value } as React.CSSProperties}>
        {Number.isInteger(value) ? value : value.toFixed(1)}
      </div>
      <div className="moon-label">{label}</div>
      {sub && <div className="moon-sub">{sub}</div>}
    </div>
  );
}

export function ProgressView({ entries, preferences, onSave, onDelete }: Props) {
  const sorted = useMemo(
    () => [...entries].sort((a, b) => a.date.localeCompare(b.date)),
    [entries]
  );
  const days = sorted.map((e) => e.date);
  const latest = sorted[sorted.length - 1];
  const recent7 = sorted.slice(-7);
  const avgOverall = recent7.length
    ? Math.round((recent7.reduce((s, r) => s + overall(r), 0) / recent7.length) * 10) / 10
    : 0;

  const [entryDate, setEntryDate] = useState(todayIso());
  const [photoUrl, setPhotoUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [manualOpen, setManualOpen] = useState(false);
  const [mDebloat, setMDebloat] = useState(6);
  const [mSkin, setMSkin] = useState(6);
  const [mGroom, setMGroom] = useState(6);
  const [beforeDate, setBeforeDate] = useState<string>("");
  const [afterDate, setAfterDate] = useState<string>("");
  const fileRef = useRef<HTMLInputElement>(null);

  const effBefore = days.includes(beforeDate) ? beforeDate : days[0];
  const effAfter = days.includes(afterDate) ? afterDate : days[days.length - 1];
  const beforeRow = sorted.find((e) => e.date === effBefore);
  const afterRow = sorted.find((e) => e.date === effAfter);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    setError(null);
    setSuccess(null);
    try {
      const compressed = await compressImageToDataUrl(file, 900, 0.8);
      setPhotoUrl(compressed);
    } catch {
      setError("Could not read that image. Please try another JPG, PNG, or WebP photo.");
    }
  }

  async function handleAiRate() {
    if (!photoUrl) return;
    setLoading(true);
    setError(null);
    setSuccess(null);
    try {
      const prev =
        latest && latest.date !== entryDate
          ? { debloat: latest.debloat, skin: latest.skin, grooming: latest.grooming }
          : null;
      const res = await fetch("/api/progress", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          imageDataUrl: photoUrl,
          previousScores: prev,
          preferences,
        }),
      });
      const data = (await res.json()) as {
        ok?: boolean;
        debloat?: number;
        skin?: number;
        grooming?: number;
        summary?: string;
        tip?: string;
        error?: string;
      };
      if (!res.ok || !data.ok) {
        setError(data.error ?? "AI could not rate this photo.");
        return;
      }
      const saved: ProgressEntry = {
        date: entryDate,
        debloat: data.debloat ?? 6,
        skin: data.skin ?? 6,
        grooming: data.grooming ?? 6,
        summary: data.summary ?? "Solid check-in!",
        tip: data.tip ?? "Stay hydrated and consistent.",
        ratedBy: "AI",
        photoDataUrl: photoUrl,
      };
      onSave(saved);
      setPhotoUrl(null);
      if (fileRef.current) fileRef.current.value = "";
      setSuccess(
        `AI rated ${entryDate}: Debloat ${saved.debloat}/10 · Skin ${saved.skin}/10 · Grooming ${saved.grooming}/10`
      );
    } catch {
      setError("Network error while rating your photo. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function handleManualSave() {
    if (!photoUrl) return;
    onSave({
      date: entryDate,
      debloat: mDebloat,
      skin: mSkin,
      grooming: mGroom,
      summary: "Manually logged check-in.",
      tip: "Try AI rating anytime for instant cosmetic feedback.",
      ratedBy: "Manual",
      photoDataUrl: photoUrl,
    });
    setPhotoUrl(null);
    if (fileRef.current) fileRef.current.value = "";
    setSuccess(`Saved manual scores for ${entryDate}.`);
  }

  function renderDelta(after: number, before: number) {
    const diff = after - before;
    if (diff === 0) return <span className="delta-pos" style={{ color: "var(--muted)" }}>0</span>;
    return <span className={diff > 0 ? "delta-pos" : "delta-neg"}>{diff > 0 ? `+${diff}` : diff}</span>;
  }

  return (
    <div className="content-wrap">
      <div className="page-head">
        <h2>AI Progress</h2>
        <p>Upload a selfie — Hollow AI scores debloat, skin & grooming and tracks your glow-up privately on this device.</p>
      </div>

      {latest && (
        <>
          <div className="moons">
            <Moon value={latest.debloat} label="Debloat" sub="Latest" />
            <Moon value={latest.skin} label="Skin" sub="Latest" />
            <Moon value={latest.grooming} label="Grooming" sub="Latest" />
            <Moon value={avgOverall} label="Overall Avg" sub={`Last ${recent7.length}`} />
          </div>

          <div className="glass-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 10 }}>
              <span className="pill-badge solid">{latest.ratedBy === "AI" ? "AI RATED" : "MANUAL"}</span>
              <span style={{ color: "var(--muted)", fontSize: 12 }}>
                {latest.date} · Overall {overall(latest)}/10
              </span>
            </div>
            <p style={{ margin: "0 0 12px", lineHeight: 1.6, fontSize: 14.5 }}>{latest.summary}</p>
            <div
              style={{
                display: "inline-block",
                padding: "8px 16px",
                borderRadius: 999,
                fontSize: 13,
                color: "var(--accent)",
                background: "rgba(241,234,217,0.07)",
                border: "1px solid var(--line)",
              }}
            >
              Next tip: {latest.tip}
            </div>
          </div>

          <div className="moon-strip">
            {sorted.slice(-14).map((e) => (
              <Moon key={e.date} value={overall(e)} label={formatDay(e.date)} />
            ))}
          </div>
        </>
      )}

      <div className="glass-card">
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
          <Sparkles size={16} color="#f1ead9" />
          <strong className="serif" style={{ fontSize: 17, fontWeight: 400, color: "var(--accent)" }}>
            Scan Today&apos;s Photo with AI
          </strong>
        </div>
        <p style={{ color: "var(--muted)", fontSize: 12.5, margin: "0 0 14px" }}>
          Best accuracy: same lighting, front camera, neutral expression, same time of day.
        </p>

        <div className="field">
          <label htmlFor="prog-date">Date</label>
          <input
            id="prog-date"
            type="date"
            max={todayIso()}
            value={entryDate}
            onChange={(e) => setEntryDate(e.target.value)}
          />
        </div>

        <input
          ref={fileRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          style={{ display: "none" }}
          onChange={(e) => handleFile(e.target.files?.[0])}
        />

        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", marginBottom: 14 }}>
          <button type="button" className="pill-btn" onClick={() => fileRef.current?.click()}>
            <Upload size={15} />
            {photoUrl ? "Change photo" : "Choose selfie photo"}
          </button>
          <button
            type="button"
            className="pill-btn primary"
            disabled={!photoUrl || loading}
            onClick={handleAiRate}
          >
            <Sparkles size={15} />
            {loading ? "Analyzing photo..." : "Analyze & Save with AI"}
          </button>
        </div>

        {photoUrl && (
          <img
            src={photoUrl}
            alt="Selected progress photo"
            style={{
              width: 180,
              maxWidth: "100%",
              borderRadius: 18,
              border: "1px solid var(--line)",
              display: "block",
              marginBottom: 12,
            }}
          />
        )}

        <label style={{ display: "inline-flex", alignItems: "center", gap: 8, fontSize: 13, color: "var(--soft)", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={manualOpen}
            onChange={(e) => setManualOpen(e.target.checked)}
            style={{ accentColor: "#f1ead9" }}
          />
          Adjust or save scores manually instead
        </label>

        {manualOpen && (
          <div style={{ marginTop: 14 }}>
            <div className="field">
              <label>Debloat: {mDebloat}/10</label>
              <input type="range" min={1} max={10} value={mDebloat} onChange={(e) => setMDebloat(Number(e.target.value))} />
            </div>
            <div className="field">
              <label>Skin clarity: {mSkin}/10</label>
              <input type="range" min={1} max={10} value={mSkin} onChange={(e) => setMSkin(Number(e.target.value))} />
            </div>
            <div className="field">
              <label>Grooming: {mGroom}/10</label>
              <input type="range" min={1} max={10} value={mGroom} onChange={(e) => setMGroom(Number(e.target.value))} />
            </div>
            <button type="button" className="pill-btn" disabled={!photoUrl} onClick={handleManualSave}>
              Save manual scores
            </button>
          </div>
        )}

        {error && <div className="alert error">{error}</div>}
        {success && <div className="alert ok">{success}</div>}
      </div>

      {sorted.length > 0 && beforeRow && afterRow && (
        <div className="glass-card">
          <h3 className="serif" style={{ margin: "0 0 14px", fontWeight: 400, color: "var(--accent)", fontSize: 20 }}>
            Before &amp; After Compare
          </h3>
          <div className="compare-grid">
            <div className="compare-card">
              <div className="field">
                <label>Before</label>
                <select value={effBefore} onChange={(e) => setBeforeDate(e.target.value)}>
                  {days.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              {beforeRow.photoDataUrl && <img src={beforeRow.photoDataUrl} alt={`Before ${effBefore}`} />}
              <p style={{ fontSize: 12.5, color: "var(--soft)", margin: 0, lineHeight: 1.5 }}>
                D:{beforeRow.debloat} · S:{beforeRow.skin} · G:{beforeRow.grooming} — {beforeRow.summary}
              </p>
            </div>
            <div className="compare-card">
              <div className="field">
                <label>After</label>
                <select value={effAfter} onChange={(e) => setAfterDate(e.target.value)}>
                  {days.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              {afterRow.photoDataUrl && <img src={afterRow.photoDataUrl} alt={`After ${effAfter}`} />}
              <p style={{ fontSize: 12.5, color: "var(--soft)", margin: 0, lineHeight: 1.5 }}>
                D:{afterRow.debloat} · S:{afterRow.skin} · G:{afterRow.grooming} — {afterRow.summary}
              </p>
            </div>
          </div>

          <div className="metrics-row">
            <div className="metric-card">
              <small>Debloat</small>
              <strong>{afterRow.debloat}/10</strong>
              {renderDelta(afterRow.debloat, beforeRow.debloat)}
            </div>
            <div className="metric-card">
              <small>Skin</small>
              <strong>{afterRow.skin}/10</strong>
              {renderDelta(afterRow.skin, beforeRow.skin)}
            </div>
            <div className="metric-card">
              <small>Grooming</small>
              <strong>{afterRow.grooming}/10</strong>
              {renderDelta(afterRow.grooming, beforeRow.grooming)}
            </div>
          </div>

          <div style={{ marginTop: 18, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <span style={{ fontSize: 12, color: "var(--muted)" }}>
              {sorted.length} saved {sorted.length === 1 ? "entry" : "entries"} (stored locally in your browser)
            </span>
            <button type="button" className="pill-btn" onClick={() => onDelete(latest.date)}>
              <Trash2 size={14} /> Delete latest ({latest.date})
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
