import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext.jsx";
import { apiDelete, apiPost } from "../lib/apiClient.js";

function relativeTime(value) {
  const minutes = Math.max(1, Math.floor((Date.now() - new Date(value).getTime()) / 60000));
  if (minutes < 60) return `${minutes}m ago`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)}h ago`;
  return `${Math.floor(minutes / 1440)}d ago`;
}

export default function NeedFeedCard({ need, onChanged, compact = false }) {
  const { user } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const solved = need.is_solved || need.status === "confirmed";
  const owner = user && (user.id === need.created_by || user.role === "admin");
  const place = [need.upazila, need.district].filter(Boolean).join(", ");
  const name = need.created_by_name || "Community member";
  const initials = name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

  async function setInterest(state) {
    setBusy(true); setError("");
    try {
      if (need.my_interest_state === state) await apiDelete(`/needs/${need.id}/interest/`);
      else await apiPost(`/needs/${need.id}/interest/`, { state });
      await onChanged?.();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function markSolved() {
    setBusy(true); setError("");
    try { await apiPost(`/needs/${need.id}/resolve/`, {}); await onChanged?.(); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <article className={`need-post${solved ? " need-post-solved" : ""}`}>
    <header className="post-author-row">
      <div className="post-avatar">{initials || "RM"}</div>
      <div className="post-author"><strong>{name}</strong><span>{place || need.location_name} · {relativeTime(need.created_at)}</span></div>
      {solved ? <span className="solved-badge">✓ Solved</span> : <span className={`urgency-pill urgency-${need.urgency}`}>{need.urgency}</span>}
    </header>
    <Link className="post-title-link" to={`/needs/${need.id}`}><h2>{need.title}</h2></Link>
    {!compact && need.description && <p className="post-copy">{need.description}</p>}
    {compact && need.description && <p className="post-copy">{need.description.length > 140 ? `${need.description.slice(0, 140)}…` : need.description}</p>}
    <div className="post-facts"><span><b>{need.people_affected || 1}</b> people at risk</span><span>{need.quantity} {need.unit} needed</span><span>{need.category}</span><span>📍 {need.location_name}{need.district ? `, ${need.district}` : ""}</span></div>
    {need.media?.length > 0 && <Link className="post-image-link" to={`/needs/${need.id}`}><img className="post-image" src={need.media[0].image} alt={`Photo for ${need.title}`} />{need.media.length > 1 && <span className="image-count">+{need.media.length - 1} photos</span>}</Link>}
    {need.duplicate_candidates?.length > 0 && <p className="duplicate-note">Possible duplicate need nearby. Please review before volunteering.</p>}
    <div className="post-stats"><span>{need.interest_count || 0} interested</span><span>{need.going_count || 0} going</span><Link to={`/needs/${need.id}`}>{need.comment_count || 0} updates</Link>{need.helped_count > 0 && <span>{need.helped_count} reported helped</span>}</div>
    <div className="post-actions">
      <button className={`post-action${need.my_interest_state === "interested" ? " action-active" : ""}`} disabled={busy || solved} onClick={() => setInterest("interested")}>♡ Interested</button>
      <button className={`post-action${need.my_interest_state === "going" ? " action-active" : ""}`} disabled={busy || solved} onClick={() => setInterest("going")}>↗ {need.my_interest_state === "going" ? "I'm going" : "I can help"}</button>
      <button className={`post-action${need.my_interest_state === "helped" ? " action-active" : ""}`} disabled={busy || solved} onClick={() => setInterest("helped")}>✓ I helped</button>
      <Link className="post-action" to={`/needs/${need.id}`}>◌ Discuss</Link>
      {owner && !solved && <button className="post-action solve-action" disabled={busy} onClick={markSolved}>✓ Mark solved</button>}
    </div>
    {error && <p className="form-error" role="alert">{error}</p>}
  </article>;
}
