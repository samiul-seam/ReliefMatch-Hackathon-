import { lazy, Suspense, useState } from "react";
import { useSearchParams } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import ResourceTable from "../components/ui/ResourceTable.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiDelete, apiPatch, apiPost } from "../lib/apiClient.js";
import { useAuth } from "../contexts/AuthContext.jsx";

const LocationPicker = lazy(() => import("../components/LocationPicker.jsx"));

export default function NeedsPage() {
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const { data, loading, error, refresh } = useApiResource("/needs/");
  const emptyForm = { title: "", description: "", category: "food", quantity: 1, people_affected: 1, unit: "families", urgency: "normal", location_name: "", district: "", upazila: "", latitude: "", longitude: "" };
  const [form, setForm] = useState(emptyForm);
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [shareLocation, setShareLocation] = useState(false);
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault(); setBusy(true); setFormError("");
    try {
      const payload = { ...form, quantity: Number(form.quantity), latitude: shareLocation && form.latitude !== "" ? Number(form.latitude) : null, longitude: shareLocation && form.longitude !== "" ? Number(form.longitude) : null };
      if (editingId) await apiPatch(`/needs/${editingId}/`, payload); else await apiPost("/needs/", payload);
      setEditingId(null);
      setForm(emptyForm);
      setShareLocation(false);
      await refresh();
    }
    catch (err) { setFormError(err.message); }
    finally { setBusy(false); }
  }

  async function remove(need) {
    if (!window.confirm(`Delete need “${need.title}”?`)) return;
    try { await apiDelete(`/needs/${need.id}/`); await refresh(); }
    catch (err) { setFormError(err.message); }
  }

  function edit(need) {
    setEditingId(need.id);
    setForm({ title: need.title, description: need.description || "", category: need.category, quantity: need.quantity, people_affected: need.people_affected || 1, unit: need.unit, urgency: need.urgency, location_name: need.location_name, district: need.district, upazila: need.upazila || "", latitude: need.latitude ?? "", longitude: need.longitude ?? "" });
    setShareLocation(need.latitude != null && need.longitude != null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  const columns = [
    { key: "title", label: "Need", render: (row) => <><strong>{row.title}</strong>{row.duplicate_candidates?.length > 0 && <small className="duplicate-note">Possible duplicate: {row.duplicate_candidates.map((item) => item.title).join(", ")}</small>}</> },
    { key: "category", label: "Category" },
    { key: "quantity", label: "Quantity", render: (row) => `${row.quantity} ${row.unit}` },
    { key: "location_name", label: "Location", render: (row) => `${row.location_name}, ${row.district}` },
    { key: "urgency", label: "Urgency" },
    { key: "status", label: "Status" },
    ...(user?.role === "admin" ? [{ key: "review", label: "Review", render: (row) => row.status === "pending" ? <div className="action-cell"><button className="table-action" onClick={async () => { try { await apiPost(`/needs/${row.id}/verify/`, {}); await refresh(); } catch (err) { setFormError(err.message); } }}>Verify</button><button className="table-action danger-action" onClick={async () => { try { await apiPost(`/needs/${row.id}/reject/`, {}); await refresh(); } catch (err) { setFormError(err.message); } }}>Reject</button></div> : "—" }] : []),
  ];

  return <>
    <PageHeading title="Emergency requests" description="Submit and track urgent needs. New reports remain pending until an administrator reviews them. Submission does not guarantee immediate rescue." />
    {user?.role === "ngo" && <section className="notice"><div><strong>NGO request review</strong>Use Suggested matches to review and accept verified community requests for your available stock.</div></section>}
    {user?.role !== "ngo" && <section className="form-panel"><h2>{editingId ? "Edit request" : "Submit a need"}</h2><p>Tell the community what is needed, how urgent it is, and where to find the people affected.</p>
      <form onSubmit={submit} className="resource-form">
        <label>Need title<input className="text-input" value={form.title} onChange={update("title")} required maxLength={160} placeholder="Food support for families" /></label>
        <label>Category<select className="text-input" value={form.category} onChange={update("category")}><option value="food">Food</option><option value="water">Drinking water</option><option value="medicine">Medical assistance</option><option value="shelter">Shelter</option><option value="rescue">Rescue</option><option value="clothing">Clothing</option><option value="other">Other emergency need</option></select></label>
        <label>Quantity<input className="text-input" type="number" min="1" value={form.quantity} onChange={update("quantity")} required /></label>
        <label>People affected / at risk<input className="text-input" type="number" min="1" value={form.people_affected} onChange={update("people_affected")} required /></label>
        <label>Unit<input className="text-input" value={form.unit} onChange={update("unit")} required placeholder="families, packs, litres" /></label>
        <label>Urgency<select className="text-input" value={form.urgency} onChange={update("urgency")}><option value="low">Low</option><option value="normal">Normal</option><option value="high">High</option><option value="critical">Critical</option></select></label>
        <label>Location<input className="text-input" value={form.location_name} onChange={update("location_name")} required placeholder="Village or shelter" /></label>
        <label>District<input className="text-input" value={form.district} onChange={update("district")} required /></label>
        <label>Upazila<input className="text-input" value={form.upazila} onChange={update("upazila")} /></label>
        <label className="location-consent wide-field"><input type="checkbox" checked={shareLocation} onChange={(event) => setShareLocation(event.target.checked)} /> I consent to sharing this precise pin with verified relief partners after request review.</label>
        {shareLocation && <div className="wide-field"><Suspense fallback={<p className="muted-copy">Loading location controls...</p>}><LocationPicker latitude={form.latitude} longitude={form.longitude} onChange={(point) => setForm((current) => ({ ...current, ...point }))} onAddressResolved={(place) => setForm((current) => ({ ...current, location_name: place.location_name || current.location_name, district: place.district || current.district, upazila: place.upazila || current.upazila }))} initiallyOpen={searchParams.get("map") === "1"} /></Suspense></div>}
        <label className="wide-field">Details<textarea className="text-input text-area" value={form.description} onChange={update("description")} rows="3" /></label>
      <div className="form-actions"><button className="button button-primary" disabled={busy}>{busy ? "Saving…" : editingId ? "Save changes" : "Submit need"}</button>{editingId && <button className="button button-secondary" type="button" onClick={() => { setEditingId(null); setForm(emptyForm); setShareLocation(false); }}>Cancel</button>}</div>
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </section>}
    <div className="section-title-row"><h2>Submitted needs</h2><button className="table-action" onClick={refresh}>Refresh</button></div>
    {loading ? <p className="muted-copy">Loading needs…</p> : error ? <p className="form-error">{error}</p> : data?.length ? <ResourceTable rows={data} columns={columns} onEdit={edit} onDelete={remove} canEdit={(row) => user?.role === "admin" || row.created_by === user?.id} canDelete={(row) => user?.role === "admin" || row.created_by === user?.id} /> : <EmptyState icon="＋" title="No needs submitted">Create a request above. No dummy records are included.</EmptyState>}
  </>;
}
