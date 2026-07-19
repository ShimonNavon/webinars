import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { api, firstError } from "../api";
import { useAuth } from "../auth";
import { Field } from "../components/ui";

export default function Login() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await api.post("/api/auth/login/", { email, password });
      setUser(user);
      navigate(params.get("next") || "/");
    } catch (err) {
      setError(firstError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page page-narrow">
      <h1>התחברות</h1>
      <form className="form" onSubmit={submit}>
        <Field label="אימייל">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        </Field>
        <Field label="סיסמה">
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        </Field>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="btn btn-block" disabled={busy}>{busy ? "מתחברים…" : "התחברות"}</button>
      </form>
      <p className="form-links">
        <Link to="/reset">שכחתם סיסמה?</Link>
        <Link to="/register">אין לכם חשבון? הרשמה</Link>
      </p>
    </div>
  );
}
