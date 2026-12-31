export type ItemType = "screenshot" | "note" | "link" | "drawing";
export type ThemeMode = "dark" | "light" | "system";
export type BgType = "default" | "preset" | "solid" | "gradient" | "custom";
export type TabKey = "home" | "memory" | "search" | "draw" | "profile";

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  theme_mode: ThemeMode;
  bg_type: BgType;
  bg_value: string;
  has_custom_bg: boolean;
  created_at: string;
  updated_at: string;
}

export interface OcrInfo {
  text: string;
  confidence: number;
  engine: string;
  lang: string;
  duration_ms: number;
  low_confidence: boolean;
  warning: string | null;
}

export interface MemoryItem {
  id: number;
  item_type: ItemType;
  title: string;
  content_text: string;
  source_url: string | null;
  user_note: string;
  record_date: string;
  created_at: string;
  updated_at: string;
  tags: string[];
  has_image: boolean;
  image_url: string | null;
  thumb_url: string | null;
  ocr: OcrInfo | null;
}

export interface SearchHit {
  item: MemoryItem;
  score: number;
  semantic: number;
  lexical: number;
  snippet: string;
  matched_in: string;
}

export interface StatsResponse {
  counts: Record<ItemType, number>;
  total_items: number;
  storage: {
    item_count: number;
    total_bytes: number;
    data_dir: string;
  };
  model_status: string;
}

export interface TagCount {
  name: string;
  count: number;
}
