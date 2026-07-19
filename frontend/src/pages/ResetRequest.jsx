import { useState } from "react";

import { api, firstError } from "../api";
import { Field } from "../components/ui";

export default function ResetRequest() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/api/auth/password-reset/", { email });
      setDone(true);
    } catch (err) {
      setError(firstError(err));
    }
  }

  return (
    <div className="page page-narrow">
      <h1>איפוס סיסמה</h1>
      {done ? (
        <div className="success-box">
          <p>אם האימייל רשום אצלנו, נשלחה אליו הודעת איפוס עם קישור.</p>
          <p className="muted">בסביבת ההדגמה ההודעות נרשמות במערכת הניהול ולא נשלחות במייל.</p>
        </div>
      ) : (
        <form className="form" onSubmit={submit}>
          <Field label="האימייל שאיתו נרשמתם">
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="btn btn-block">שליחת קישור איפוס</button>
        </form>
      )}
    </div>
  );
}
