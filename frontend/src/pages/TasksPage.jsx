import { useEffect, useState } from "react";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiPost } from "../lib/apiClient.js";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function TasksPage() {
  const { user } = useAuth();
  const { data, loading, error, refresh } = useApiResource("/deliveries/");
  const volunteers = useApiResource("/accounts/?role=volunteer", { enabled: user?.role === "admin" });
  const [assignmentTarget, setAssignmentTarget] = useState({});
  useEffect(() => { const id = setInterval(refresh, 20000); return () => clearInterval(id); }, [refresh]);
  async function update(row, status) { try { await apiPost(`/deliveries/${row.id}/status/`, { status }); await refresh(); } catch (err) { window.alert(err.message); } }
  async function assign(row) {
    const id = assignmentTarget[row.id];
    if (!id) return;
    try { await apiPost(`/deliveries/${row.id}/assign-volunteer/`, { volunteer_id: id }); await refresh(); } catch (err) { window.alert(err.message); }
  }
  async function accept(row) { try { await apiPost(`/deliveries/${row.id}/accept/`, {}); await refresh(); } catch (err) { window.alert(err.message); } }
  return <>
    <PageHeading title={user?.role === "volunteer" ? "My assignments" : "Relief operations"} description="Track reserved resources, task progress, and completion reports." />
    {loading ? <p className="muted-copy">Loading assignments...</p> : error ? <p className="form-error" role="alert">{error}</p> : data?.length ? <div className="operation-list">{data.map((row) => <article className="operation-row" key={row.id}>
      <div><span className={`status-pill status-${row.status}`}>{row.status.replace("_", " ")}</span><h2>{row.need_title}</h2><p>{row.quantity} {row.unit} - {row.stock_name}</p><p className="muted-copy">{row.location_name}, {row.district} · {row.organization_name}{row.volunteer_name ? ` · Volunteer: ${row.volunteer_name}` : ""}</p></div>
      <div className="operation-actions">{user?.role === "volunteer" && row.status === "assigned" && !row.assigned_volunteer && <button className="button button-primary" onClick={() => accept(row)}>Accept assignment</button>}{row.status === "assigned" && (user?.role === "ngo" || user?.role === "admin" || (user?.role === "volunteer" && row.assigned_volunteer === user.id)) && <button className="button button-primary" onClick={() => update(row, "in_progress")}>Start task</button>}{row.status === "in_progress" && (user?.role === "admin" || user?.role === "ngo" || row.assigned_volunteer === user?.id) && <button className="button button-primary" onClick={() => update(row, "resolved")}>Report complete</button>}{user?.role === "admin" && row.status === "assigned" && <><select aria-label={`Assign volunteer to ${row.need_title}`} className="text-input assignment-select" value={assignmentTarget[row.id] || row.assigned_volunteer || ""} onChange={(event) => setAssignmentTarget({ ...assignmentTarget, [row.id]: event.target.value })}><option value="">Choose a volunteer</option>{(volunteers.data || []).filter((person) => person.is_active && person.availability !== "unavailable").map((person) => <option key={person.id} value={person.id}>{[person.first_name, person.last_name].filter(Boolean).join(" ") || person.email}</option>)}</select><button className="button button-secondary" onClick={() => assign(row)}>{row.assigned_volunteer ? "Reassign volunteer" : "Assign volunteer"}</button></>}</div>
    </article>)}</div> : <EmptyState icon="✓" title="No active assignments">When an NGO accepts a verified request, its operation will appear here.</EmptyState>}
  </>;
}
