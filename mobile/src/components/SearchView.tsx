import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { api, buildMediaUrl } from "../api";
import { searchDemoItems } from "../demoData";
import type { ItemType, SearchHit } from "../types";

interface SearchViewProps {
  initialQuery?: string;
  isGuest?: boolean;
}

const EXAMPLES = ["uygun fiyatlı kafe", "vize çalışma notu", "sqlite arama", "çizim taslak"];

export const SearchView: React.FC<SearchViewProps> = ({ initialQuery = "", isGuest = false }) => {
  const [query, setQuery] = useState(initialQuery);
  const [mode, setMode] = useState<"auto" | "tfidf">("auto");
  const [selectedTypes, setSelectedTypes] = useState<ItemType[]>([
    "screenshot",
    "note",
    "link",
    "drawing",
  ]);
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [usedMode, setUsedMode] = useState("");
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  async function runSearch(q: string) {
    if (!q.trim()) return;
    setSearched(true);
    if (isGuest) {
      setHits(searchDemoItems(q.trim(), selectedTypes));
      setUsedMode("Önizleme araması (örnek kayıtlar)");
      return;
    }
    setLoading(true);
    try {
      const res = await api.search({
        query: q.trim(),
        types: selectedTypes,
        mode,
        k: 40,
      });
      setHits(res.hits);
      setUsedMode(res.mode);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (initialQuery.trim()) {
      setQuery(initialQuery);
      runSearch(initialQuery);
    }
  }, [initialQuery]);

  function toggleType(t: ItemType) {
    setSelectedTypes((prev) =>
      prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]
    );
  }

  return (
    <div>
      <h2 className="serif" style={{ marginTop: 0, marginBottom: 4 }}>
        Hatırladığın İpucuyla Ara
      </h2>
      <p style={{ marginTop: 0, fontSize: 13, color: "var(--text-muted)" }}>
        Günlük konuşma diliyle hibrit anlamsal + kelime araması yap.
      </p>

      <form
        className="pill-search"
        onSubmit={(e) => {
          e.preventDefault();
          runSearch(query);
        }}
      >
        <Search size={18} color="var(--rose)" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Örn: Geçen ay arkadaşımın önerdiği uygun fiyatlı kafe..."
        />
        <button type="submit" className="btn btn-primary btn-pill" disabled={loading}>
          {loading ? "..." : "Ara"}
        </button>
      </form>

      <div className="chips-row" style={{ justifyContent: "flex-start" }}>
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            type="button"
            className="chip"
            onClick={() => {
              setQuery(ex);
              runSearch(ex);
            }}
          >
            {ex}
          </button>
        ))}
      </div>

      <div className="card" style={{ marginTop: 12, padding: 12 }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
          {(["screenshot", "note", "link", "drawing"] as ItemType[]).map((t) => (
            <button
              key={t}
              type="button"
              className={`chip ${selectedTypes.includes(t) ? "active" : ""}`}
              onClick={() => toggleType(t)}
            >
              {t === "screenshot"
                ? "Görsel"
                : t === "note"
                  ? "Not"
                  : t === "link"
                    ? "Bağlantı"
                    : "Çizim"}
            </button>
          ))}
          <select
            className="select"
            style={{ width: "auto", marginLeft: "auto", padding: "6px 10px", fontSize: 12 }}
            value={mode}
            onChange={(e) => setMode(e.target.value as "auto" | "tfidf")}
          >
            <option value="auto">Anlamsal (Hibrit)</option>
            <option value="tfidf">Hızlı (Kelime)</option>
          </select>
        </div>
      </div>

      {searched && (
        <div style={{ marginTop: 14 }}>
          <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
            <strong>{hits.length} sonuç</strong> {usedMode ? `• Mod: ${usedMode}` : ""}
          </p>
          {hits.length === 0 ? (
            <div className="card" style={{ textAlign: "center", padding: 24 }}>
              Eşleşen kayıt bulunamadı. Daha genel bir ifade deneyebilirsin.
            </div>
          ) : (
            <div style={{ display: "grid", gap: 10 }}>
              {hits.map((h) => {
                const thumb = buildMediaUrl(h.item.thumb_url);
                return (
                  <div key={h.item.id} className="card" style={{ display: "flex", gap: 12 }}>
                    {thumb && (
                      <img
                        src={thumb}
                        alt={h.item.title}
                        style={{ width: 64, height: 64, objectFit: "cover", borderRadius: 10 }}
                      />
                    )}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", gap: 8, marginBottom: 4 }}>
                        <span className={`badge badge-${h.item.item_type}`}>{h.item.item_type}</span>
                        <span className="badge badge-note">%{Math.round(h.score * 100)} Eşleşme</span>
                      </div>
                      <div style={{ fontWeight: 700 }}>{h.item.title}</div>
                      <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 3 }}>
                        {h.snippet}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
