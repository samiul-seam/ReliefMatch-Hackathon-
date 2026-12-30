import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import NeedFeedCard from "../components/NeedFeedCard.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiPost } from "../lib/apiClient.js";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function NeedDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const need = useApiResource(`/needs/${id}/`);
  const comments = useApiResource(`/needs/${id}/comments/`);
  const people = useApiResource(`/needs/${id}/interests/`);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submitComment(event) {
    event.preventDefault(); setBusy(true); setError("");
    try { await apiPost(`/needs/${id}/comments/`, { body: comment }); setComment(""); await Promise.all([comments.refresh(), need.refresh()]); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  if (need.loading) return <p className="muted-copy">Loading need details…</p>;
  if (need.error || !need.data) return <><PageHeading title="Need not found" description={need.error || "This need may have been removed."} /><Link className="back-link" to="/dashboard">← Back to feed</Link></>;
  const item = need.data;
  const going = (people.data || []).filter((person) => person.state === "going");

  return <div className="need-detail-layout">
    <main className="need-detail-main">
      <Link className="feed-back" to="/dashboard">← Back to community feed</Link>
      <NeedFeedCard need={item} onChanged={need.refresh} />
      {item.media?.length > 1 && <div className="detail-gallery">{item.media.slice(1).map((photo) => <img key={photo.id} src={photo.image} alt={`Additional photo for ${item.title}`} />)}</div>}
      <section className="conversation-panel">
        <div className="conversation-heading"><div><span className="kicker">Community updates</span><h2>Conversation</h2></div><span>{comments.data?.length || 0} updates</span></div>
        <form className="comment-composer" onSubmit={submitComment}><textarea className="feed-textarea" rows="2" value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Share a useful update or ask a question…" required maxLength={1000} /><button className="button button-primary" disabled={busy || !comment.trim()}>{busy ? "Posting…" : "Post update"}</button></form>
        {error && <p className="form-error">{error}</p>}
        {comments.loading ? <p className="muted-copy">Loading updates…</p> : comments.data?.length ? <div className="comment-list">{comments.data.map((entry) => <article className="comment-item" key={entry.id}><div className="mini-avatar">{entry.author_name?.[0]?.toUpperCase() || "R"}</div><div><strong>{entry.author_name}</strong><span className="comment-role">{entry.author_role}</span><p>{entry.body}</p><time>{new Date(entry.created_at).toLocaleString()}</time></div></article>)}</div> : <EmptyState icon="◌" title="No updates yet">Keep coordination details in this thread so people responding can see them.</EmptyState>}
      </section>
    </main>
    <aside className="detail-side">
      <section className="side-card"><span className="kicker">People responding</span><div className="response-numbers"><div><strong>{item.interest_count || 0}</strong><span>interested</span></div><div><strong>{item.going_count || 0}</strong><span>going</span></div><div><strong>{item.helped_count || 0}</strong><span>helped</span></div></div></section>
      <section className="side-card"><span className="kicker">Who is going</span>{going.length ? <div className="people-list">{going.map((person) => <div className="person-row" key={person.id}><span className="mini-avatar">{person.name?.[0]?.toUpperCase() || "R"}</span><div><strong>{person.name}</strong><small>{person.role}</small>{person.note && <p>{person.note}</p>}</div></div>)}</div> : <p className="side-card-copy">No one has marked that they are going yet.</p>}</section>
      <section className="side-card"><span className="kicker">Location</span><strong className="location-title">{item.location_name}</strong><p className="side-card-copy">{[item.upazila, item.district].filter(Boolean).join(", ")}</p></section>
      {user?.role === "admin" && <section className="side-card"><span className="kicker">Admin view</span><p className="side-card-copy">Need #{item.id} · status {item.status}</p></section>}
    </aside>
  </div>;
}
