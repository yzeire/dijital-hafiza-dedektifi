import type { ItemType, MemoryItem, SearchHit, StatsResponse } from "./types";

export const DEMO_ITEMS: MemoryItem[] = [
  {
    id: -1,
    item_type: "note",
    title: "Selin'in önerdiği Moda kafesi",
    content_text:
      "Kadıköy Moda'da sakin, filtre kahvesi güzel ve prizli çalışma kafesi. Hafta içi öğleden sonra oldukça ferah.",
    source_url: null,
    user_note: "Hafta sonu ders çalışmak ve kitap okumak için harika bir yer.",
    record_date: "2026-12-27",
    created_at: "2026-12-27T10:00:00Z",
    updated_at: "2026-12-27T10:00:00Z",
    tags: ["kafe", "moda", "öneri"],
    has_image: false,
    image_url: null,
    thumb_url: null,
    ocr: null,
  },
  {
    id: -2,
    item_type: "note",
    title: "Vize çalışma notu — Lineer Cebir",
    content_text:
      "Özdeğer ve özvektör hesabı: det(A - lambda*I) = 0 karakteristik denklemi çözülür.",
    source_url: null,
    user_note: "Çarşamba 14:00 sınavı öncesi tekrar et.",
    record_date: "2026-12-27",
    created_at: "2026-12-27T11:30:00Z",
    updated_at: "2026-12-27T11:30:00Z",
    tags: ["ders", "sınav", "matematik"],
    has_image: false,
    image_url: null,
    thumb_url: null,
    ocr: null,
  },
  {
    id: -3,
    item_type: "link",
    title: "SQLite FTS5 resmi dokümantasyonu",
    content_text:
      "Tam metin arama (FTS5) sanal tablo yapılandırması, Türkçe normalizasyon ve BM25 sıralama.",
    source_url: "https://www.sqlite.org/fts5.html",
    user_note: "Hibrit arama motoru referans bağlantısı.",
    record_date: "2026-12-27",
    created_at: "2026-12-27T12:15:00Z",
    updated_at: "2026-12-27T12:15:00Z",
    tags: ["sqlite", "arama", "teknoloji"],
    has_image: false,
    image_url: null,
    thumb_url: null,
    ocr: null,
  },
];

export const DEMO_STATS: StatsResponse = {
  total_items: DEMO_ITEMS.length,
  counts: {
    screenshot: 0,
    note: 2,
    link: 1,
    drawing: 0,
  },
  storage: {
    item_count: DEMO_ITEMS.length,
    total_bytes: 0,
    data_dir: "preview",
  },
  model_status: "READY",
};

export function searchDemoItems(query: string, types: ItemType[]): SearchHit[] {
  const tokens = query
    .toLocaleLowerCase("tr-TR")
    .split(/\s+/)
    .filter((t) => t.length >= 2);
  if (tokens.length === 0) return [];

  const hits: SearchHit[] = [];
  for (const item of DEMO_ITEMS) {
    if (types.length > 0 && !types.includes(item.item_type)) continue;
    const haystack = [item.title, item.content_text, item.user_note, item.tags.join(" ")]
      .join(" ")
      .toLocaleLowerCase("tr-TR");
    let matched = 0;
    for (const tok of tokens) {
      if (haystack.includes(tok)) matched += 1;
    }
    if (matched === 0) continue;
    const score = Math.min(0.98, 0.45 + (matched / tokens.length) * 0.5);
    hits.push({
      item,
      score,
      semantic: score,
      lexical: score,
      snippet: item.content_text.slice(0, 140),
      matched_in: item.title.toLocaleLowerCase("tr-TR").includes(tokens[0]) ? "Başlık" : "İçerik",
    });
  }
  return hits.sort((a, b) => b.score - a.score);
}
