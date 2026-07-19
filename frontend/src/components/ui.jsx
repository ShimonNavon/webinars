import { Link } from "react-router-dom";

import { fmtDate, fmtPrice, fmtTime } from "../api";

export function Stars({ value, count }) {
  if (value == null) return null;
  return (
    <span className="stars" title={`${value} מתוך 5`}>
      <span aria-hidden="true">★</span> {value}
      {count != null && <span className="stars-count">({count})</span>}
    </span>
  );
}

const STATUS_LABELS = {
  draft: "טיוטה",
  pending_approval: "ממתין לאישור",
  approved: "מאושר — מוכן לפרסום",
  published: "מפורסם",
  rejected: "נדחה",
  cancelled: "בוטל",
  completed: "הסתיים",
};

export function StatusBadge({ status }) {
  return <span className={`badge badge-${status}`}>{STATUS_LABELS[status] || status}</span>;
}

export function WebinarCard({ w }) {
  const soldOut = w.spots_left !== null && w.spots_left <= 0;
  return (
    <Link to={`/w/${encodeURIComponent(w.slug)}`} className="card">
      <div className="card-light" aria-hidden="true" />
      <div className="card-top">
        <span className="card-cat">{w.category?.name}</span>
        <Stars value={w.average_rating} count={w.review_count || null} />
      </div>
      <h3 className="card-title">{w.title}</h3>
      <p className="card-desc">{w.short_description}</p>
      <div className="card-meta">
        <span>{fmtDate(w.start_datetime)} · {fmtTime(w.start_datetime)}</span>
        <span className="card-org">{w.organizer?.organization_name}</span>
      </div>
      <div className="card-foot">
        <span className={`card-price ${Number(w.price) === 0 ? "is-free" : ""}`}>{fmtPrice(w.price)}</span>
        {w.status === "completed" ? (
          <span className="card-note">הסתיים</span>
        ) : soldOut ? (
          <span className="card-note is-full">אזלו המקומות</span>
        ) : w.spots_left !== null && w.spots_left <= 10 ? (
          <span className="card-note is-low">נותרו {w.spots_left} מקומות</span>
        ) : null}
      </div>
    </Link>
  );
}

export function Spinner() {
  return <div className="state state-loading" role="status">טוען…</div>;
}

export function Empty({ children }) {
  return <div className="state state-empty">{children}</div>;
}

export function ErrorState({ children }) {
  return <div className="state state-error" role="alert">{children}</div>;
}

export function Field({ label, children, hint }) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}
