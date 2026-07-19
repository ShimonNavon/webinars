import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, firstError, fmtDate, fmtTime } from "../api";
import { useAuth } from "../auth";
import { Empty, Spinner, StatusBadge } from "../components/ui";

export default function Dashboard() {
  const { user, loading, isOrganizer } = useAuth();
  const navigate = useNavigate();
  const [webinars, setWebinars] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (loading) return;
    if (!user) { navigate("/login?next=/dashboard"); return; }
    if (!isOrganizer) return;
    load();
  }, [user, loading, isOrganizer]);

  function load() {
    api.get("/api/organizer/webinars/").then(setWebinars).catch((e) => setError(firstError(e)));
  }

  async function action(id, act, confirmText) {
    if (confirmText && !window.confirm(confirmText)) return;
    setError(null);
    try {
      await api.post(`/api/organizer/webinars/${id}/${act}/`);
      load();
    } catch (e) {
      setError(firstError(e));
    }
  }

  if (loading || (!user && !error)) return <div className="page"><Spinner /></div>;

  if (user && !isOrganizer) {
    return (
      <div className="page page-narrow">
        <div className="success-box">
          <h1>לוח המארגן</h1>
          <p>
            {user.organizer_status === "pending"
              ? "חשבון המארגן שלכם עדיין ממתין לאישור מנהל הפלטפורמה."
              : "החשבון הזה אינו חשבון מארגן מאושר."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="page">
      <div className="page-head">
        <h1>לוח המארגן</h1>
        <Link className="btn" to="/dashboard/new">+ וובינר חדש</Link>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      {!webinars ? (
        <Spinner />
      ) : webinars.length === 0 ? (
        <Empty>
          עדיין אין לכם וובינרים.
          <Link className="btn btn-sm" to="/dashboard/new">יצירת הוובינר הראשון</Link>
        </Empty>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>וובינר</th><th>מועד</th><th>נרשמים</th><th>סטטוס</th><th>פעולות</th>
              </tr>
            </thead>
            <tbody>
              {webinars.map((w) => (
                <tr key={w.id}>
                  <td>
                    <Link to={`/dashboard/edit/${w.id}`} className="table-title">{w.title}</Link>
                    {w.status === "rejected" && w.rejection_reason && (
                      <p className="table-reject">סיבת הדחייה: {w.rejection_reason}</p>
                    )}
                  </td>
                  <td className="nowrap">{fmtDate(w.start_datetime)}<br />{fmtTime(w.start_datetime)}</td>
                  <td>
                    <Link to={`/dashboard/registrations/${w.id}`}>
                      {w.registration_count}{w.capacity ? ` / ${w.capacity}` : ""}
                    </Link>
                  </td>
                  <td><StatusBadge status={w.status} /></td>
                  <td className="table-actions">
                    {(w.status === "draft" || w.status === "rejected") && (
                      <button className="btn btn-sm" onClick={() => action(w.id, "submit")}>הגשה לאישור</button>
                    )}
                    {w.status === "approved" && (
                      <button className="btn btn-sm" onClick={() => action(w.id, "publish")}>פרסום</button>
                    )}
                    {w.status === "published" && (
                      <button className="btn btn-ghost btn-sm"
                              onClick={() => action(w.id, "send-link", "לשלוח את קישור המפגש לכל הנרשמים המאושרים?")}>
                        שליחת קישור לנרשמים
                      </button>
                    )}
                    {!["cancelled", "completed"].includes(w.status) && (
                      <button className="btn btn-danger btn-sm"
                              onClick={() => action(w.id, "cancel", "לבטל את הוובינר? כל הנרשמים יקבלו הודעת ביטול.")}>
                        ביטול
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
