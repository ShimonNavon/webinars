import { Link, useParams } from "react-router-dom";

export default function Confirmation() {
  const { slug } = useParams();
  return (
    <div className="page page-narrow">
      <div className="success-box">
        <div className="success-mark" aria-hidden="true">✓</div>
        <h1>נרשמתם!</h1>
        <p>ההרשמה נקלטה. הקישור למפגש זמין באזור האישי, ותקבלו תזכורת לקראת המועד.</p>
        <div className="success-actions">
          <Link className="btn" to="/account">לאזור האישי</Link>
          <Link className="btn btn-ghost" to={`/w/${encodeURIComponent(slug)}`}>חזרה לעמוד הוובינר</Link>
        </div>
      </div>
    </div>
  );
}
