import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, firstError, fmtDate, fmtTime } from "../api";
import { useAuth } from "../auth";
import { Empty, Field, Spinner } from "../components/ui";

function MeetingLink({ slug }) {
  const [link, setLink] = useState(undefined);
  useEffect(() => {
    api.get(`/api/webinars/${encodeURIComponent(slug)}/meeting-link/`)
      .then((d) => setLink(d.meeting_url))
      .catch(() => setLink(null));
  }, [slug]);
  if (link === undefined) return <span className="muted">טוען קישור…</span>;
  if (!link) return <span className="muted">הקישור יישלח לפני המפגש</span>;
  return <a className="btn btn-sm" href={link} target="_blank" rel="noreferrer">כניסה למפגש</a>;
}

function ReviewForm({ slug, onDone }) {
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState("");
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      await api.post(`/api/webinars/${encodeURIComponent(slug)}/review/`, { rating, comment });
      onDone();
    } catch (err) {
      setError(firstError(err));
    }
  }

  return (
    <form className="review-form" onSubmit={submit}>
      <div className="rate-stars" role="radiogroup" aria-label="דירוג">
        {[1, 2, 3, 4, 5].map((n) => (
          <button key={n} type="button"
                  className={`rate-star ${n <= rating ? "is-on" : ""}`}
                  aria-label={`${n} כוכבים`} aria-pressed={n === rating}
                  onClick={() => setRating(n)}>★</button>
        ))}
      </div>
      <textarea placeholder="איך היה? (לא חובה)" value={comment}
                onChange={(e) => setComment(e.target.value)} rows={2} />
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="btn btn-sm" disabled={!rating}>שליחת ביקורת</button>
    </form>
  );
}

export default function Account() {
  const { user, loading, setUser } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState("upcoming");
  const [regs, setRegs] = useState(null);
  const [reviewed, setReviewed] = useState({});
  const [profile, setProfile] = useState({ name: "", password: "" });
  const [profileMsg, setProfileMsg] = useState(null);

  useEffect(() => {
    if (!loading && !user) navigate("/login?next=/account");
    if (user) setProfile((p) => ({ ...p, name: user.name }));
  }, [user, loading, navigate]);

  useEffect(() => {
    if (!user || tab === "profile") return;
    setRegs(null);
    api.get(`/api/me/registrations/?scope=${tab}`).then(setRegs).catch(() => setRegs([]));
  }, [user, tab]);

  async function saveProfile(e) {
    e.preventDefault();
    setProfileMsg(null);
    try {
      const body = { name: profile.name };
      if (profile.password) body.password = profile.password;
      const updated = await api.patch("/api/auth/me/", body);
      setUser(updated);
      setProfile((p) => ({ ...p, password: "" }));
      setProfileMsg({ ok: true, text: "הפרטים נשמרו." });
    } catch (err) {
      setProfileMsg({ ok: false, text: firstError(err) });
    }
  }

  if (loading || !user) return <div className="page"><Spinner /></div>;

  return (
    <div className="page">
      <h1>האזור שלי</h1>
      <div className="listing-tabs" role="group" aria-label="תצוגה">
        <button className={`tab ${tab === "upcoming" ? "is-active" : ""}`} onClick={() => setTab("upcoming")}>וובינרים קרובים</button>
        <button className={`tab ${tab === "past" ? "is-active" : ""}`} onClick={() => setTab("past")}>וובינרים שהיו</button>
        <button className={`tab ${tab === "profile" ? "is-active" : ""}`} onClick={() => setTab("profile")}>הפרטים שלי</button>
      </div>

      {tab === "profile" ? (
        <form className="form form-narrow" onSubmit={saveProfile}>
          <Field label="שם מלא">
            <input required value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          </Field>
          <Field label="סיסמה חדשה" hint="השאירו ריק אם אין צורך בשינוי.">
            <input type="password" value={profile.password} autoComplete="new-password"
                   onChange={(e) => setProfile({ ...profile, password: e.target.value })} />
          </Field>
          {profileMsg && (
            <p className={profileMsg.ok ? "form-ok" : "form-error"} role="alert">{profileMsg.text}</p>
          )}
          <button className="btn">שמירה</button>
        </form>
      ) : !regs ? (
        <Spinner />
      ) : regs.length === 0 ? (
        <Empty>
          {tab === "upcoming" ? "אין הרשמות קרובות. בואו למצוא וובינר!" : "עוד לא השתתפתם בוובינרים."}
          <Link className="btn btn-sm" to="/">לכל הוובינרים</Link>
        </Empty>
      ) : (
        <ul className="reg-list">
          {regs.map((r) => {
            const w = r.webinar;
            const ended = new Date(w.start_datetime) < new Date();
            return (
              <li key={r.id} className="reg-item">
                <div className="reg-info">
                  <Link to={`/w/${encodeURIComponent(w.slug)}`} className="reg-title">{w.title}</Link>
                  <span className="reg-meta">
                    {fmtDate(w.start_datetime)}, {fmtTime(w.start_datetime)} · {w.organizer?.organization_name}
                  </span>
                  {r.status === "pending_payment" && <span className="badge badge-pending_approval">ממתין להסדרת תשלום</span>}
                </div>
                <div className="reg-actions">
                  {tab === "upcoming" && r.status === "confirmed" && <MeetingLink slug={w.slug} />}
                  {tab === "past" && r.status === "confirmed" && (
                    reviewed[w.slug] ? (
                      <span className="form-ok">תודה על הביקורת!</span>
                    ) : (
                      ended && <ReviewForm slug={w.slug} onDone={() => setReviewed({ ...reviewed, [w.slug]: true })} />
                    )
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
