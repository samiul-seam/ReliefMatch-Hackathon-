import { lazy, Suspense, useState } from "react";
import { useSearchParams } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import ResourceTable from "../components/ui/ResourceTable.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiDelete, apiPatch, apiPost } from "../lib/apiClient.js";
import { useAuth } from "../contexts/AuthContext.jsx";

const LocationPicker = lazy(() => import("../components/LocationPicker.jsx"));

export default function StockPage() {
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const { data, loading, error, refresh } = useApiResource("/stock/");
  const emptyForm = { name: "", category: "food", quantity: 1, unit: "items", expiry_date: "", location_name: "", district: "", upazila: "", latitude: "", longitude: "" };
  const [form, setForm] = useState(emptyForm);
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault(); setBusy(true); setFormError("");
    try {
      const payload = { ...form, quantity: Number(form.quantity), expiry_date: form.expiry_date || null, latitude: form.latitude === "" ? null : Number(form.latitude), longitude: form.longitude === "" ? null : Number(form.longitude) };
      if (editingId) await apiPatch(`/stock/${editingId}/`, payload); else await apiPost("/stock/", payload);
      setEditingId(null);
      setForm(emptyForm);
      await refresh();
    }
    catch (err) { setFormError(err.message); }
    finally { setBusy(false); }
  }

  async function remove(item) {
    if (!window.confirm(`Delete stock “${item.name}”?`)) return;
    try { await apiDelete(`/stock/${item.id}/`); await refresh(); }
    catch (err) { setFormError(err.message); }
  }

  function edit(item) {
    setEditingId(item.id);
    setForm({ name: item.name, category: item.category, quantity: item.quantity, unit: item.unit, expiry_date: item.expiry_date || "", location_name: item.location_name, district: item.district, upazila: item.upazila || "", latitude: item.latitude ?? "", longitude: item.longitude ?? "" });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  const columns = [
    { key: "name", label: "Item" }, { key: "category", label: "Category" },
    { key: "available_quantity", label: "Available", render: (row) => `${row.available_quantity} ${row.unit}` },
    { key: "reserved_quantity", label: "Reserved" },
    { key: "location_name", label: "Location", render: (row) => `${row.location_name}, ${row.district}` },
    { key: "expiry_date", label: "Expiry", render: (row) => row.expiry_date || "Not set" },
  ];

  return <>
    <PageHeading title="Available stock" description="Verified NGO accounts can add and maintain stock. Authenticated users can view listed supplies." />
    {(user?.role === "ngo" || user?.role === "admin") && <section className="form-panel"><h2>{editingId ? "Edit stock" : "Add stock"}</h2><p>Only verified NGO accounts and admins can save stock records.</p>
      <form onSubmit={submit} className="resource-form">
        <label>Item name<input className="text-input" value={form.name} onChange={update("name")} required maxLength={160} /></label>
        <label>Category<select className="text-input" value={form.category} onChange={update("category")}><option value="food">Food</option><option value="water">Drinking water</option><option value="medicine">Medical assistance</option><option value="shelter">Shelter</option><option value="rescue">Rescue</option><option value="clothing">Clothing</option><option value="other">Other</option></select></label>
        <label>Quantity<input className="text-input" type="number" min="1" value={form.quantity} onChange={update("quantity")} required /></label>
        <label>Unit<input className="text-input" value={form.unit} onChange={update("unit")} required /></label>
        <label>Expiry date<input className="text-input" type="date" value={form.expiry_date} onChange={update("expiry_date")} /></label>
        <label>Location<input className="text-input" value={form.location_name} onChange={update("location_name")} required /></label>
        <label>District<input className="text-input" value={form.district} onChange={update("district")} required /></label>
        <label>Upazila<input className="text-input" value={form.upazila} onChange={update("upazila")} /></label>
        <div className="wide-field"><Suspense fallback={<p className="muted-copy">Loading location controls...</p>}><LocationPicker latitude={form.latitude} longitude={form.longitude} onChange={(point) => setForm((current) => ({ ...current, ...point }))} onAddressResolved={(place) => setForm((current) => ({ ...current, location_name: place.location_name || current.location_name, district: place.district || current.district, upazila: place.upazila || current.upazila }))} initiallyOpen={searchParams.get("map") === "1"} /></Suspense></div>
        <div className="form-actions"><button className="button button-primary" disabled={busy}>{busy ? "Saving…" : editingId ? "Save changes" : "Add stock"}</button>{editingId && <button className="button button-secondary" type="button" onClick={() => { setEditingId(null); setForm(emptyForm); }}>Cancel</button>}</div>
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </section>}
    <div className="section-title-row"><h2>Stock records</h2><button className="table-action" onClick={refresh}>Refresh</button></div>
    {loading ? <p className="muted-copy">Loading stock…</p> : error ? <p className="form-error">{error}</p> : data?.length ? <ResourceTable rows={data} columns={columns} onEdit={edit} onDelete={remove} canEdit={(row) => user?.role === "admin" || (user?.role === "ngo" && user?.is_verified && row.organization === user?.id)} canDelete={(row) => user?.role === "admin" || (user?.role === "ngo" && user?.is_verified && row.organization === user?.id)} /> : <EmptyState icon="▤" title="No stock records">Once an approved NGO or admin adds stock, it will be listed here.</EmptyState>}
  </>;
}
