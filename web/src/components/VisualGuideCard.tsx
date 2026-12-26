"use client";

import { VISUAL_LABELS, getVisualSvg } from "@/lib/visuals";
import type { VisualTopic } from "@/lib/types";

export function VisualGuideCard({ topic }: { topic: VisualTopic }) {
  const svg = getVisualSvg(topic);
  const label = VISUAL_LABELS[topic];
  const src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  return (
    <div className="visual-card">
      <img src={src} alt={label} style={{ width: "100%", display: "block", borderRadius: 18 }} />
      <span className="visual-caption">{label}</span>
    </div>
  );
}
