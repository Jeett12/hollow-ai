export type VisualTopic =
  | "skincare_layering"
  | "face_shapes"
  | "debloat_protocol"
  | "posture_alignment";

export type PageId = "chat" | "progress" | "analysis" | "settings" | "admin";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  imageDataUrl?: string;
  imageName?: string;
  visualTopic?: VisualTopic;
  error?: boolean;
  createdAt: number;
}

export interface ChatThread {
  id: string;
  title: string;
  messages: ChatMessage[];
  updatedAt: number;
}

export interface UserPreferences {
  languagePref: "Auto" | "English" | "Hinglish";
  skinType: "Not set" | "Oily" | "Dry" | "Combination" | "Normal" | "Sensitive";
  faceShape: "Not set" | "Oval" | "Round" | "Square" | "Diamond" | "Heart" | "Oblong";
}

export interface ProgressEntry {
  date: string; // YYYY-MM-DD
  debloat: number;
  skin: number;
  grooming: number;
  summary: string;
  tip: string;
  ratedBy: "AI" | "Manual";
  photoDataUrl?: string;
}

export interface KbSummaryItem {
  source: string;
  chunks: number;
}
