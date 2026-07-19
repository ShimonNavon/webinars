import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, firstError, fmtDate, fmtPrice, fmtTime } from "../api";
import { useAuth } from "../auth";
import { ErrorState, Spinner, Stars } from "../components/ui";

export default function WebinarPage() {
  const { slug } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [w, setW] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [error, setError] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setW(null);
    api.get(`/api/webinars/${encodeURIComponent(slug)}/`)
      .then(setW)
      .catch((e) => setError(e.status === 404 ? "הוובינר לא נמצא." : "שגיאה בטעינת העמוד."));
    api.get(`/api/webinars/${encodeURIComponent(slug)}/reviews/`).then(setReviews).catch(() => {});
  }, [slug]);

  async function register() {
    if (!user) {
      navigate(`/login?next=/w/${encodeURIComponent(slug)}`);
      return;
    }
    setBusy(true);
    setActionError(null);
    try {
      await api.post(`/api/webinars/${encodeURIComponent(slug)}/register/`);
      navigate(`/w/${encodeURIComponent(slug)}/confirmed`);
    } catch (e) {
      setActionError(firstError(e));
    } finally {
      setBusy(false);
    }
  }

  if (error) return <div className="page"><ErrorState>{error}</ErrorState></div>;
  if (!w) return <div className="page"><Spinner /></div>;

  const soldOut = w.spots_left !== null && w.spots_left <= 0;
  const isFree = Number(w.price) === 0;

  return (
    <div className="page webinar-page">
      <div className="webinar-main">
        <p className="crumb"><Link to="/">וובינרים</Link> / {w.category?.name}</p>
        <h1>{w.title}</h1>
        <p className="webinar-lede">{w.short_description}</p>
        <div className="webinar-byline">
          <Link to={`/org/${w.organizer.id}`} className="org-link">{w.organizer.organization_name}</Link>
          <Stars value={w.average_rating} count={w.review_count || null} />
        </div>
        {w.cover_image && <img className="webinar-cover" src={w.cover_image} alt="" />}
        <div className="webinar-desc">
          {w.full_description.split("\n").map((line, i) =>
            line.trim() ? <p key={i}>{line}</p> : null
          )}
        </div>

        <section className="reviews">
          <h2>ביקורות{reviews.length > 0 && ` (${reviews.length})`}</h2>
          {reviews.length === 0 ? (
            <p className="muted">עדיין אין ביקורות לוובינר הזה.</p>
          ) : (
            reviews.map((r) => (
              <blockquote key={r.id} className="review">
                <div className="review-head">
                  <strong>{r.participant_name}</strong>
                  <span className="stars" aria-label={`${r.rating} מתוך 5`}>
                    {"★".repeat(r.rating)}<span className="stars-off">{"★".repeat(5 - r.rating)}</span>
                  </span>
                </div>
                {r.comment && <p>{r.comment}</p>}
              </blockquote>
            ))
          )}
        </section>
      </div>

      <aside className="webinar-side">
        <div className="side-card">
          <p className="side-price">{fmtPrice(w.price)}</p>
          <dl className="side-facts">
            <div><dt>מועד</dt><dd>{fmtDate(w.start_datetime)}, {fmtTime(w.start_datetime)}</dd></div>
            {w.duration_minutes && <div><dt>משך</dt><dd>{w.duration_minutes} דקות</dd></div>}
            {w.meeting_platform && <div><dt>פלטפורמה</dt><dd>{w.meeting_platform}</dd></div>}
            {w.capacity && (
              <div><dt>מקומות</dt><dd>{soldOut ? "אזלו" : w.spots_left !== null ? `נותרו ${w.spots_left} מתוך ${w.capacity}` : w.capacity}</dd></div>
            )}
            {w.registration_deadline && (
              <div><dt>הרשמה עד</dt><dd>{fmtDate(w.registration_deadline)}, {fmtTime(w.registration_deadline)}</dd></div>
            )}
          </dl>
          {w.status === "completed" ? (
            <p className="side-note">הוובינר הסתיים. אפשר לקרוא את הביקורות של המשתתפים.</p>
          ) : w.registration_open ? (
            <>
              <button className="btn btn-block" onClick={register} disabled={busy}>
                {busy ? "נרשמים…" : isFree ? "הרשמה — ללא עלות" : "הרשמה לוובינר"}
              </button>
              {!isFree && (
                <p className="side-note">התשלום יוסדר מול המארגן — חיבור סליקה יתווסף בהמשך.</p>
              )}
              {!user && <p className="side-note">ההרשמה דורשת חשבון (חינם, פחות מדקה).</p>}
            </>
          ) : (
            <p className="side-note is-closed">{soldOut ? "אזלו המקומות לוובינר הזה." : "ההרשמה לוובינר הזה סגורה."}</p>
          )}
          {actionError && <p className="form-error" role="alert">{actionError}</p>}
        </div>
      </aside>
    </div>
  );
}
