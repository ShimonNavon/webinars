import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, firstError } from "../api";
import { Field } from "../components/ui";

export default function ResetConfirm() {
  const { uid, token } = useParams();
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/api/auth/password-reset/confirm/", { uid, token, password });
      setDone(true);
    } catch (err) {
      setError(firstError(err));
    }
  }

  return (
    <div className="page page-narrow">
      <h1>בחירת סיסמה חדשה</h1>
      {done ? (
        <div className="success-box">
          <p>הסיסמה עודכנה בהצלחה.</p>
          <Link className="btn" to="/login">להתחברות</Link>
        </div>
      ) : (
        <form className="form" onSubmit={submit}>
          <Field label="סיסמה חדשה" hint="לפחות 8 תווים, לא רק ספרות.">
            <input type="password" required minLength={8} value={password}
                   onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
          </Field>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="btn btn-block">עדכון סיסמה</button>
        </form>
      )}
    </div>
  );
}
