import { useEffect } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiPost } from "../lib/apiClient.js";

export default function NotificationsPage() {
  const { data, loading, error, refresh } = useApiResource("/notifications/");
  useEffect(() => { const id = setInterval(refresh, 20000); return () => clearInterval(id); }, [refresh]);
  const unread = Array.isArray(data) ? data.filter((item) => !item.is_read).length : 0;
  async function markAllRead() { await apiPost("/notifications/read-all/", {}); await refresh(); }
  async function markRead(item) { if (!item.is_read) { await apiPost(`/notifications/${item.id}/read/`, {}); await refresh(); } }
  return <>
    <PageHeading title="Notifications" description="Request and assignment updates for your account." action={unread > 0 && <button className="button button-secondary" onClick={markAllRead}>Mark all read</button>} />
    {loading ? <p className="muted-copy">Loading notifications...</p> : error ? <p className="form-error" role="alert">{error}</p> : data?.length ? <div className="notification-list">{data.map((item) => <article key={item.id} className={`notification-row${item.is_read ? "" : " notification-unread"}`}>
      <button className="notification-content" type="button" onClick={() => markRead(item)}><span className="notification-kind">{item.kind}</span><strong>{item.title}</strong><p>{item.body}</p><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></button>
      {item.target && <Link to={item.target} onClick={() => markRead(item)}>Open</Link>}
    </article>)}</div> : <EmptyState icon="•" title="No notifications yet">Updates will appear here when requests or assignments change.</EmptyState>}
  </>;
}
