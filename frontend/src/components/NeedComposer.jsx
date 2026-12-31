import { lazy, Suspense, useRef, useState } from "react";
import { apiPost } from "../lib/apiClient.js";

const LocationPicker = lazy(() => import("./LocationPicker.jsx"));

export default function NeedComposer({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ title: "", description: "", category: "food", quantity: 1, people_affected: 1, unit: "families", urgency: "normal", location_name: "", district: "", upazila: "", latitude: "", longitude: "" });
  const [image, setImage] = useState(null);
  const [shareLocation, setShareLocation] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef(null);
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const need = await apiPost("/needs/", { ...form, quantity: Number(form.quantity), latitude: shareLocation && form.latitude !== "" ? Number(form.latitude) : null, longitude: shareLocation && form.longitude !== "" ? Number(form.longitude) : null });
      if (image) {
        const body = new FormData();
        body.append("image", image);
        await apiPost(`/needs/${need.id}/media/`, body);
      }
      setForm({ title: "", description: "", category: "food", quantity: 1, people_affected: 1, unit: "families", urgency: "normal", location_name: "", district: "", upazila: "", latitude: "", longitude: "" });
      setImage(null); setShareLocation(false); setOpen(false); if (fileRef.current) fileRef.current.value = "";
      await onCreated?.();
    } catch (err) { setError(err.message || "Could not publish this need."); }
    finally { setBusy(false); }
  }

  return <section className={`composer${open ? " composer-open" : ""}`}>
    {!open ? <button className="composer-start" onClick={() => setOpen(true)}><span className="composer-avatar">+</span><span>Create a post…</span></button> : <>
      <div className="composer-heading"><div className="composer-avatar">+</div><div><strong>Write a need post</strong><small>Add where help is needed so people can respond.</small></div><button className="composer-close" onClick={() => setOpen(false)} aria-label="Close composer">×</button></div>
      <form onSubmit={submit} className="composer-form">
        <input className="feed-input" value={form.title} onChange={update("title")} placeholder="What support is needed?" required maxLength={160} />
        <textarea className="feed-textarea" value={form.description} onChange={update("description")} placeholder="Add context, who is affected, and any useful details…" rows="3" />
        <div className="composer-fields">
          <select className="feed-select" value={form.category} onChange={update("category")}><option value="food">Food</option><option value="water">Drinking water</option><option value="medicine">Medical assistance</option><option value="shelter">Shelter</option><option value="rescue">Rescue</option><option value="clothing">Clothing</option><option value="other">Other emergency need</option></select>
          <label className="composer-labeled-input"><small>Supply amount</small><input className="feed-input compact-input" type="number" min="1" value={form.quantity} onChange={update("quantity")} aria-label="Supply quantity" /></label>
          <label className="composer-labeled-input"><small>People at risk</small><input className="feed-input compact-input" type="number" min="1" value={form.people_affected} onChange={update("people_affected")} aria-label="Number of people affected" required /></label>
          <label className="composer-labeled-input"><small>Unit</small><input className="feed-input compact-input" value={form.unit} onChange={update("unit")} aria-label="Quantity unit" placeholder="families" /></label>
          <select className="feed-select" value={form.urgency} onChange={update("urgency")}><option value="normal">Normal</option><option value="high">High urgency</option><option value="critical">Critical</option><option value="low">Low</option></select>
        </div>
        <div className="composer-fields location-fields">
          <input className="feed-input" value={form.location_name} onChange={update("location_name")} placeholder="Village / location" required />
          <input className="feed-input" value={form.upazila} onChange={update("upazila")} placeholder="Upazila" />
          <input className="feed-input" value={form.district} onChange={update("district")} placeholder="District" required />
        </div>
        <label className="location-consent"><input type="checkbox" checked={shareLocation} onChange={(event) => setShareLocation(event.target.checked)} /> I consent to sharing this pin with verified relief partners after the request is reviewed.</label>
        {shareLocation && <Suspense fallback={<p className="muted-copy">Loading location controls...</p>}><LocationPicker latitude={form.latitude} longitude={form.longitude} onChange={(point) => setForm((current) => ({ ...current, ...point }))} onAddressResolved={(place) => setForm((current) => ({ ...current, location_name: place.location_name || current.location_name, district: place.district || current.district, upazila: place.upazila || current.upazila }))} label="Choose precise request location" /></Suspense>}
        {image && <div className="selected-image">Attached: {image.name}<button type="button" onClick={() => { setImage(null); if (fileRef.current) fileRef.current.value = ""; }}>Remove</button></div>}
        {error && <p className="form-error">{error}</p>}
        <footer className="composer-footer"><label className="attach-image">▧ Add photo<input ref={fileRef} type="file" accept="image/*" onChange={(event) => setImage(event.target.files?.[0] || null)} /></label><button className="button button-primary" disabled={busy}>{busy ? "Publishing…" : "Publish need"}</button></footer>
      </form>
    </>}
  </section>;
}
