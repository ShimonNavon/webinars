import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, firstError } from "../api";
import { useAuth } from "../auth";
import { Field, Spinner, StatusBadge } from "../components/ui";

const EMPTY = {
  title: "", short_description: "", full_description: "", category_id: "",
  start_datetime: "", duration_minutes: 60, registration_deadline: "",
  price: "0", capacity: "", meeting_platform: "Zoom", meeting_url: "",
};

function toLocalInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

export default function EditWebinar() {
  const { id } = useParams();
  const { user, loading, isOrganizer } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [status, setStatus] = useState(null);
  const [categories, setCategories] = useState([]);
  const [cover, setCover] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(!id);

  useEffect(() => {
    if (!loading && !user) navigate("/login?next=/dashboard");
  }, [user, loading, navigate]);

  useEffect(() => {
    api.get("/api/categories/").then(setCategories).catch(() => {});
    if (id) {
      api.get(`/api/organizer/webinars/${id}/`).then((w) => {
        setForm({
          title: w.title, short_description: w.short_description,
          full_description: w.full_description, category_id: w.category?.id || "",
          start_datetime: toLocalInput(w.start_datetime),
          duration_minutes: w.duration_minutes || 60,
          registration_deadline: toLocalInput(w.registration_deadline),
          price: w.price, capacity: w.capacity ?? "",
          meeting_platform: w.meeting_platform, meeting_url: w.meeting_url,
        });
        setStatus(w.status);
        setReady(true);
      }).catch((e) => setError(firstError(e)));
    }
  }, [id]);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = new FormData();
    for (const [k, v] of Object.entries(form)) {
      if (k === "capacity" && v === "") continue;
      if (k === "registration_deadline" && !v) continue;
      if ((k === "start_datetime" || k === "registration_deadline") && v) {
        body.append(k, new Date(v).toISOString());
      } else {
        body.append(k, v);
      }
    }
    if (cover) body.append("cover_image", cover);
    try {
      if (id) {
        await api.patch(`/api/organizer/webinars/${id}/`, body);
      } else {
        await api.post("/api/organizer/webinars/", body);
      }
      navigate("/dashboard");
    } catch (err) {
      setError(firstError(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading || !user) return <div className="page"><Spinner /></div>;
  if (!isOrganizer) return <div className="page page-narrow"><p className="form-error">נדרש חשבון מארגן מאושר.</p></div>;
  if (!ready) return <div className="page"><Spinner /></div>;

  return (
    <div className="page page-mid">
      <p className="crumb"><Link to="/dashboard">לוח המארגן</Link> / {id ? "עריכת וובינר" : "וובינר חדש"}</p>
      <div className="page-head">
        <h1>{id ? "עריכת וובינר" : "וובינר חדש"}</h1>
        {status && <StatusBadge status={status} />}
      </div>
      {["approved", "published"].includes(status) && (
        <p className="notice">שינוי בפרטי התוכן של וובינר מאושר יחזיר אותו לבדיקת מנהל. שינוי קישור המפגש בלבד אינו דורש אישור מחדש.</p>
      )}
      <form className="form" onSubmit={submit}>
        <Field label="כותרת">
          <input required maxLength={200} value={form.title} onChange={set("title")} />
        </Field>
        <Field label="תיאור קצר" hint="עד 300 תווים — מוצג בכרטיס בעמוד הראשי.">
          <input required maxLength={300} value={form.short_description} onChange={set("short_description")} />
        </Field>
        <Field label="תיאור מלא">
          <textarea required rows={8} value={form.full_description} onChange={set("full_description")} />
        </Field>
        <div className="form-row">
          <Field label="קטגוריה">
            <select required value={form.category_id} onChange={set("category_id")}>
              <option value="">בחירה…</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </Field>
          <Field label="פלטפורמת המפגש">
            <input value={form.meeting_platform} onChange={set("meeting_platform")} placeholder="Zoom / Google Meet…" />
          </Field>
        </div>
        <div className="form-row">
          <Field label="מועד התחלה">
            <input type="datetime-local" required value={form.start_datetime} onChange={set("start_datetime")} />
          </Field>
          <Field label="משך בדקות">
            <input type="number" min={15} max={600} value={form.duration_minutes} onChange={set("duration_minutes")} />
          </Field>
        </div>
        <div className="form-row">
          <Field label="מחיר בש״ח" hint="0 = ללא עלות. סליקה תחובר בהמשך; בינתיים תשלום מוסדר מול המארגן.">
            <input type="number" min={0} step="1" value={form.price} onChange={set("price")} />
          </Field>
          <Field label="קיבולת" hint="ריק = ללא הגבלה.">
            <input type="number" min={1} value={form.capacity} onChange={set("capacity")} />
          </Field>
        </div>
        <div className="form-row">
          <Field label="מועד אחרון להרשמה" hint="לא חובה.">
            <input type="datetime-local" value={form.registration_deadline} onChange={set("registration_deadline")} />
          </Field>
          <Field label="תמונת שער" hint="עד 5MB.">
            <input type="file" accept="image/*" onChange={(e) => setCover(e.target.files[0] || null)} />
          </Field>
        </div>
        <Field label="קישור למפגש" hint="נחשף רק לנרשמים מאושרים — לעולם לא מוצג בעמוד הציבורי.">
          <input type="url" dir="ltr" value={form.meeting_url} onChange={set("meeting_url")} placeholder="https://…" />
        </Field>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button className="btn" disabled={busy}>{busy ? "שומרים…" : id ? "שמירת שינויים" : "שמירה כטיוטה"}</button>
          <Link className="btn btn-ghost" to="/dashboard">ביטול</Link>
        </div>
      </form>
    </div>
  );
}
