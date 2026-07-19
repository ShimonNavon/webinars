import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api";
import { ErrorState, Spinner, WebinarCard } from "../components/ui";

export default function OrganizerPublic() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get(`/api/organizers/${id}/`)
      .then(setData)
      .catch((e) => setError(e.status === 404 ? "המארגן לא נמצא." : "שגיאה בטעינת העמוד."));
  }, [id]);

  if (error) return <div className="page"><ErrorState>{error}</ErrorState></div>;
  if (!data) return <div className="page"><Spinner /></div>;

  const { organizer, webinars } = data;
  return (
    <div className="page">
      <div className="org-head">
        {organizer.logo && <img className="org-logo" src={organizer.logo} alt="" />}
        <div>
          <h1>{organizer.organization_name}</h1>
          {organizer.description && <p className="org-desc">{organizer.description}</p>}
          {organizer.website && (
            <a href={organizer.website} target="_blank" rel="noreferrer">לאתר המארגן ↗</a>
          )}
        </div>
      </div>
      <h2>הוובינרים של {organizer.organization_name}</h2>
      {webinars.length === 0 ? (
        <p className="muted">אין וובינרים מפורסמים כרגע.</p>
      ) : (
        <div className="grid">
          {webinars.map((w) => <WebinarCard key={w.id} w={w} />)}
        </div>
      )}
    </div>
  );
}
