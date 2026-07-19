import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, firstError } from "../api";
import { Empty, ErrorState, Spinner } from "../components/ui";

const REG_STATUS = {
  confirmed: "מאושרת",
  pending_payment: "ממתינה לתשלום",
};

export default function Registrations() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get(`/api/organizer/webinars/${id}/registrations/`)
      .then(setData)
      .catch((e) => setError(firstError(e)));
  }, [id]);

  if (error) return <div className="page"><ErrorState>{error}</ErrorState></div>;
  if (!data) return <div className="page"><Spinner /></div>;

  return (
    <div className="page">
      <p className="crumb"><Link to="/dashboard">לוח המארגן</Link> / נרשמים</p>
      <div className="page-head">
        <h1>{data.webinar.title}</h1>
        <a className="btn btn-ghost" href={`/api/organizer/webinars/${id}/registrations/?format=csv`}>
          ייצוא CSV
        </a>
      </div>
      <p className="muted">
        {data.webinar.registration_count} נרשמים
        {data.webinar.capacity ? ` · נותרו ${data.webinar.spots_left} מתוך ${data.webinar.capacity} מקומות` : ""}
      </p>
      {data.registrations.length === 0 ? (
        <Empty>עדיין אין נרשמים לוובינר הזה.</Empty>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr><th>שם</th><th>אימייל</th><th>סטטוס</th><th>נרשמו בתאריך</th></tr>
            </thead>
            <tbody>
              {data.registrations.map((r) => (
                <tr key={r.id}>
                  <td>{r.name}</td>
                  <td dir="ltr">{r.email}</td>
                  <td>{REG_STATUS[r.status] || r.status}</td>
                  <td>{new Intl.DateTimeFormat("he-IL", { dateStyle: "short", timeStyle: "short" }).format(new Date(r.registered_at))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
