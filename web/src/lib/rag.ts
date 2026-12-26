import rawChunks from "@/data/knowledge_base.json";

export interface KbChunk {
  s: string; // PDF filename
  p: number; // 1-based page number
  t: string; // chunk text
}

const CHUNKS: KbChunk[] = rawChunks as KbChunk[];

const STOP_WORDS = new Set([
  "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
  "have", "has", "had", "not", "but", "what", "when", "where", "which", "who",
  "how", "can", "will", "just", "your", "you", "about", "into", "more", "some",
  "also", "very", "like", "make", "give", "tell", "show", "build", "best",
  "bhai", "bro", "kya", "kaise", "hai", "hain", "mera", "meri", "mere", "karo",
  "karna", "bata", "batao", "mujhe", "me", "my", "to", "of", "in", "on", "is",
  "it", "or", "an", "a", "at", "by", "as", "be", "do", "if",
]);

const SYNONYMS: Record<string, string[]> = {
  jaw: ["hyoid", "jawline", "submental", "mewing", "throat"],
  jawline: ["hyoid", "submental", "neck", "mewing", "debloat"],
  chin: ["hyoid", "submental", "tuck", "jawline", "posture"],
  pimple: ["acne", "skin", "salicylic", "retinoid", "brighten"],
  acne: ["skin", "salicylic", "niacinamide", "barrier", "pigmentation"],
  dark: ["under", "eye", "hyperpigmentation", "brightening", "melanin"],
  circle: ["under", "eye", "tear", "trough", "sleep"],
  hair: ["hairmaxxing", "scalp", "follicle", "minoxidil", "growth", "dht"],
  balding: ["hair", "scalp", "dht", "thinning", "follicle"],
  dandruff: ["scalp", "ketoconazole", "exfoliate", "sebum"],
  taller: ["height", "igf", "hgh", "growth", "plates", "posture"],
  height: ["heightmaxxing", "hgh", "growth", "sleep", "igf", "posture"],
  hormone: ["estrogen", "hgh", "growth", "cortisol", "testosterone"],
  brow: ["eyebrow", "eyebrows", "density", "castor", "minoxidil"],
  brows: ["eyebrow", "eyebrows", "density", "grooming"],
  puffy: ["debloat", "sodium", "water", "estrogen", "cortisol"],
  bloat: ["debloat", "sodium", "potassium", "water", "estrogen"],
  symmetric: ["symmetry", "asymmetry", "posture", "chewing", "sleeping"],
  lopsided: ["symmetry", "asymmetry", "posture"],
  pill: ["supplement", "vitamins", "zinc", "magnesium", "creatine"],
  vitamins: ["supplement", "zinc", "vitamin", "magnesium", "omega"],
  nose: ["skin", "pore", "sebaceous", "bridge", "massage"],
  neck: ["neckmaxxing", "hyoid", "sternocleidomastoid", "posture"],
};

function tokenize(text: string): string[] {
  return (text || "")
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, " ")
    .split(/\s+/)
    .map((w) => w.trim())
    .filter((w) => w.length >= 2 && !STOP_WORDS.has(w));
}

interface IndexedDoc {
  chunk: KbChunk;
  tf: Map<string, number>;
  len: number;
  srcTokens: Set<string>;
}

const INDEX: IndexedDoc[] = CHUNKS.map((chunk) => {
  const words = tokenize(chunk.t);
  const tf = new Map<string, number>();
  for (const w of words) tf.set(w, (tf.get(w) ?? 0) + 1);
  return {
    chunk,
    tf,
    len: Math.max(1, words.length),
    srcTokens: new Set(tokenize(chunk.s.replace(/\.pdf$/i, ""))),
  };
});

const AVG_LEN = INDEX.reduce((acc, d) => acc + d.len, 0) / Math.max(1, INDEX.length);
const DF = new Map<string, number>();
for (const doc of INDEX) {
  for (const term of doc.tf.keys()) {
    DF.set(term, (DF.get(term) ?? 0) + 1);
  }
}

export function retrieveKnowledge(query: string, topK = 8, includeSources = false): string {
  const baseTokens = tokenize(query);
  if (baseTokens.length === 0) return "";

  const expanded = new Map<string, number>();
  for (const t of baseTokens) {
    expanded.set(t, Math.max(expanded.get(t) ?? 0, 1.0));
    const syns = SYNONYMS[t];
    if (syns) {
      for (const s of syns) {
        expanded.set(s, Math.max(expanded.get(s) ?? 0, 0.55));
      }
    }
  }

  const N = INDEX.length;
  const k1 = 1.4;
  const b = 0.72;

  const scored = INDEX.map((doc) => {
    let score = 0;
    for (const [term, weight] of expanded.entries()) {
      const freq = doc.tf.get(term) ?? 0;
      if (freq > 0) {
        const df = DF.get(term) ?? 1;
        const idf = Math.log(1 + (N - df + 0.5) / (df + 0.5));
        const denom = freq + k1 * (1 - b + b * (doc.len / AVG_LEN));
        score += weight * idf * ((freq * (k1 + 1)) / denom);
      }
      if (doc.srcTokens.has(term)) {
        score += weight * 1.4;
      }
    }
    return { chunk: doc.chunk, score };
  })
    .filter((item) => item.score > 0.25)
    .sort((a, b) => b.score - a.score)
    .slice(0, topK);

  if (scored.length === 0) return "";

  return scored
    .map(({ chunk }) =>
      includeSources ? `[Source: ${chunk.s} | Page ${chunk.p}]\n${chunk.t}` : chunk.t
    )
    .join("\n\n");
}

export function getKnowledgeSummary(): { totalChunks: number; totalPdfs: number; sources: { source: string; chunks: number }[] } {
  const counts = new Map<string, number>();
  for (const c of CHUNKS) {
    counts.set(c.s, (counts.get(c.s) ?? 0) + 1);
  }
  const sources = Array.from(counts.entries())
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([source, chunks]) => ({ source, chunks }));
  return { totalChunks: CHUNKS.length, totalPdfs: sources.length, sources };
}
