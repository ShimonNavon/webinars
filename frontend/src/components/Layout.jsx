import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";

export default function Layout() {
  const { user, isOrganizer, logout, loading } = useAuth();
  const navigate = useNavigate();

  return (
    <>
      <a className="skip-link" href="#main">דילוג לתוכן</a>
      <header className="site-header">
        <Link to="/" className="brand" aria-label="במה — עמוד הבית">
          <span className="brand-mark" aria-hidden="true" />
          במה
        </Link>
        <nav className="site-nav" aria-label="ניווט ראשי">
          <NavLink to="/" end>וובינרים</NavLink>
          {user && !isOrganizer && <NavLink to="/account">האזור שלי</NavLink>}
          {isOrganizer && <NavLink to="/dashboard">לוח המארגן</NavLink>}
        </nav>
        <div className="header-auth">
          {loading ? null : user ? (
            <>
              <span className="header-name">שלום, {user.name.split(" ")[0]}</span>
              <button
                className="btn btn-ghost btn-sm"
                onClick={async () => { await logout(); navigate("/"); }}
              >
                התנתקות
              </button>
            </>
          ) : (
            <>
              <Link className="btn btn-ghost btn-sm" to="/login">התחברות</Link>
              <Link className="btn btn-sm" to="/register">הרשמה</Link>
            </>
          )}
        </div>
      </header>
      <main id="main">
        <Outlet />
      </main>
      <footer className="site-footer">
        <p><strong>במה</strong> — כל הוובינרים. במה אחת.</p>
        <p className="footer-note">
          זהו אתר הדגמה. המארגנים, הוובינרים, המחירים והביקורות המוצגים בו בדויים.
        </p>
      </footer>
    </>
  );
}
