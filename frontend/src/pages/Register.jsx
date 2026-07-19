import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, firstError } from "../api";
import { useAuth } from "../auth";
import { Field } from "../components/ui";

export default function Register() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "participant", organization_name: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [organizerDone, setOrganizerDone] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await api.post("/api/auth/register/", form);
      setUser(user);
      if (form.role === "organizer") setOrganizerDone(true);
      else navigate("/");
    } catch (err) {
      setError(firstError(err));
    } finally {
      setBusy(false);
    }
  }

  if (organizerDone) {
    return (
      <div className="page page-narrow">
        <div className="success-box">
          <h1>החשבון נוצר</h1>
          <p>חשבון המארגן שלכם ממתין לאישור מנהל הפלטפורמה. עד האישור אפשר לגלוש ולהירשם לוובינרים כמשתתפים.</p>
          <Link className="btn" to="/">לעמוד הראשי</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="page page-narrow">
      <h1>הרשמה לבמה</h1>
      <form className="form" onSubmit={submit}>
        <div className="role-toggle" role="group" aria-label="סוג חשבון">
          <button type="button" className={`tab ${form.role === "participant" ? "is-active" : ""}`}
                  onClick={() => setForm({ ...form, role: "participant" })}>
            אני רוצה להשתתף
          </button>
          <button type="button" className={`tab ${form.role === "organizer" ? "is-active" : ""}`}
                  onClick={() => setForm({ ...form, role: "organizer" })}>
            אני מארגן/ת וובינרים
          </button>
        </div>
        <Field label="שם מלא">
          <input required value={form.name} onChange={set("name")} autoComplete="name" />
        </Field>
        {form.role === "organizer" && (
          <Field label="שם הארגון" hint="חשבונות מארגן נבדקים ומאושרים על ידי מנהל הפלטפורמה.">
            <input required value={form.organization_name} onChange={set("organization_name")} />
          </Field>
        )}
        <Field label="אימייל">
          <input type="email" required value={form.email} onChange={set("email")} autoComplete="email" />
        </Field>
        <Field label="סיסמה" hint="לפחות 8 תווים, לא רק ספרות.">
          <input type="password" required minLength={8} value={form.password} onChange={set("password")} autoComplete="new-password" />
        </Field>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="btn btn-block" disabled={busy}>{busy ? "יוצרים חשבון…" : "יצירת חשבון"}</button>
      </form>
      <p className="form-links"><Link to="/login">כבר יש לכם חשבון? התחברות</Link></p>
    </div>
  );
}
