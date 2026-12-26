"use client";

import { useState } from "react";
import { Download, Trash2 } from "lucide-react";
import type { ChatThread, UserPreferences } from "@/lib/types";

interface Props {
  preferences: UserPreferences;
  chats: ChatThread[];
  onSavePreferences: (prefs: UserPreferences) => void;
  onClearAll: () => void;
}

export function SettingsView({ preferences, chats, onSavePreferences, onClearAll }: Props) {
  const [lang, setLang] = useState(preferences.languagePref);
  const [skin, setSkin] = useState(preferences.skinType);
  const [shape, setShape] = useState(preferences.faceShape);
  const [saved, setSaved] = useState(false);

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    onSavePreferences({ languagePref: lang, skinType: skin, faceShape: shape });
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  }

  function exportJson() {
    const clean = chats.map((c) => ({
      title: c.title,
      messages: c.messages.map((m) => ({ role: m.role, content: m.content })),
    }));
    const blob = new Blob([JSON.stringify(clean, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "hollow_ai_chats.json";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="content-wrap">
      <div className="page-head">
        <h2>Settings</h2>
        <p>Personalize how Hollow AI replies and manage your local browser data.</p>
      </div>

      <form className="glass-card" onSubmit={handleSave}>
        <div className="field">
          <label htmlFor="pref-lang">Reply Language</label>
          <select
            id="pref-lang"
            value={lang}
            onChange={(e) => setLang(e.target.value as UserPreferences["languagePref"])}
          >
            <option value="Auto">Auto (match my message)</option>
            <option value="English">English</option>
            <option value="Hinglish">Hinglish</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="pref-skin">Skin Type</label>
          <select
            id="pref-skin"
            value={skin}
            onChange={(e) => setSkin(e.target.value as UserPreferences["skinType"])}
          >
            {["Not set", "Oily", "Dry", "Combination", "Normal", "Sensitive"].map((opt) => (
              <option key={opt} value={opt}>{opt}</option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="pref-shape">Face Shape</label>
          <select
            id="pref-shape"
            value={shape}
            onChange={(e) => setShape(e.target.value as UserPreferences["faceShape"])}
          >
            {["Not set", "Oval", "Round", "Square", "Diamond", "Heart", "Oblong"].map((opt) => (
              <option key={opt} value={opt}>{opt}</option>
            ))}
          </select>
        </div>
        <button type="submit" className="pill-btn primary">
          Save Preferences
        </button>
        {saved && <div className="alert ok">Preferences saved — Hollow AI will use them in every reply!</div>}
      </form>

      <div className="glass-card">
        <h3 className="serif" style={{ margin: "0 0 8px", fontWeight: 400, color: "var(--accent)", fontSize: 18 }}>
          Your Data
        </h3>
        <p style={{ margin: "0 0 14px", fontSize: 13.5, color: "var(--muted)" }}>
          Chats, preferences, and progress photos stay private inside your own browser storage.
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
          <button type="button" className="pill-btn" onClick={exportJson}>
            <Download size={15} /> Export Chats (JSON)
          </button>
          <button
            type="button"
            className="pill-btn"
            style={{ borderColor: "rgba(248,113,113,0.35)", color: "#fca5a5" }}
            onClick={() => {
              if (window.confirm("Clear all saved chats and progress entries from this browser?")) {
                onClearAll();
              }
            }}
          >
            <Trash2 size={15} /> Clear Local Data
          </button>
        </div>
      </div>
    </div>
  );
}
