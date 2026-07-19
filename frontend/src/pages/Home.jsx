import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { api } from "../api";
import { Empty, ErrorState, Spinner, WebinarCard } from "../components/ui";

export default function Home() {
  const [params, setParams] = useSearchParams();
  const [categories, setCategories] = useState([]);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [searchInput, setSearchInput] = useState(params.get("q") || "");

  useEffect(() => {
    api.get("/api/categories/").then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    setData(null);
    setError(null);
    api.get(`/api/webinars/?${params.toString()}`)
      .then(setData)
      .catch(() => setError("לא הצלחנו לטעון את הוובינרים. רעננו את העמוד."));
  }, [params]);

  function updateParam(key, value) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value); else next.delete(key);
    next.delete("page");
    setParams(next, { replace: true });
  }

  const activeCat = params.get("category") || "";
  const scope = params.get("scope") || "upcoming";

  return (
    <>
      <section className="hero">
        <div className="hero-beam" aria-hidden="true" />
        <p className="hero-eyebrow">מרקטפלייס הוובינרים של ישראל</p>
        <h1>כל הוובינרים. <span className="hero-accent">במה אחת.</span></h1>
        <p className="hero-sub">גלו וובינרים ממיטב המארגנים, הירשמו בקליק — והקישור למפגש מחכה לכם באזור האישי.</p>
        <form
          className="searchbar"
          role="search"
          onSubmit={(e) => { e.preventDefault(); updateParam("q", searchInput.trim()); }}
        >
          <input
            type="search"
            placeholder="מה מעניין אתכם? נסו ״שיווק״ או ״Docker״"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            aria-label="חיפוש וובינרים"
          />
          <button className="btn" type="submit">חיפוש</button>
        </form>
        <div className="chips" role="group" aria-label="סינון לפי קטגוריה">
          <button
            className={`chip ${!activeCat ? "is-active" : ""}`}
            onClick={() => updateParam("category", "")}
          >
            הכול
          </button>
          {categories.map((c) => (
            <button
              key={c.slug}
              className={`chip ${activeCat === c.slug ? "is-active" : ""}`}
              onClick={() => updateParam("category", activeCat === c.slug ? "" : c.slug)}
            >
              {c.name}
            </button>
          ))}
        </div>
      </section>

      <section className="listing">
        <div className="listing-bar">
          <div className="listing-tabs" role="group" aria-label="תקופה">
            <button className={`tab ${scope === "upcoming" ? "is-active" : ""}`} onClick={() => updateParam("scope", "")}>קרובים</button>
            <button className={`tab ${scope === "past" ? "is-active" : ""}`} onClick={() => updateParam("scope", "past")}>הסתיימו</button>
          </div>
          <div className="listing-controls">
            <select
              value={params.get("price") || ""}
              onChange={(e) => updateParam("price", e.target.value)}
              aria-label="סינון לפי מחיר"
            >
              <option value="">כל מחיר</option>
              <option value="free">ללא עלות</option>
              <option value="paid">בתשלום</option>
            </select>
            <select
              value={params.get("ordering") || "date"}
              onChange={(e) => updateParam("ordering", e.target.value)}
              aria-label="מיון"
            >
              <option value="date">לפי תאריך</option>
              <option value="price">מחיר: מהנמוך</option>
              <option value="-price">מחיר: מהגבוה</option>
            </select>
          </div>
        </div>

        {error ? (
          <ErrorState>{error}</ErrorState>
        ) : !data ? (
          <Spinner />
        ) : data.results.length === 0 ? (
          <Empty>
            לא נמצאו וובינרים שמתאימים לחיפוש.
            <button className="btn btn-ghost btn-sm" onClick={() => { setSearchInput(""); setParams({}); }}>
              ניקוי הסינון
            </button>
          </Empty>
        ) : (
          <div className="grid">
            {data.results.map((w) => <WebinarCard key={w.id} w={w} />)}
          </div>
        )}
      </section>
    </>
  );
}
