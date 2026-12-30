import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import L from "leaflet";
import { MapContainer, Marker, TileLayer, useMap } from "react-leaflet";
import MarkerClusterGroup from "react-leaflet-cluster";
import "leaflet/dist/leaflet.css";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet.markercluster/dist/MarkerCluster.Default.css";
import useApiResource from "../hooks/useApiResource.js";
import { apiGet } from "../lib/apiClient.js";

const urgencyColor = { low: "#df7544", normal: "#e85b42", high: "#d83932", critical: "#a91d29" };
const needIcon = (need) => L.divIcon({ className: "relief-marker-wrap", html: `<div class="need-map-marker" style="--marker-color:${urgencyColor[need.urgency] || urgencyColor.normal}"><span>${need.people_affected} people</span></div>`, iconSize: [104, 42], iconAnchor: [52, 40] });
const stockIcon = () => L.divIcon({ className: "relief-marker-wrap", html: '<div class="stock-map-marker" aria-label="Help centre">✚</div>', iconSize: [34, 34], iconAnchor: [17, 17] });

function ResizeMap() { const map = useMap(); useEffect(() => { const id = setTimeout(() => map.invalidateSize(), 150); return () => clearTimeout(id); }, [map]); return null; }

export default function MapPage() {
  const navigate = useNavigate();
  const { data: needsData, loading: needsLoading, error: needsError } = useApiResource("/needs/");
  const { data: stockData, loading: stockLoading, error: stockError } = useApiResource("/stock/");
  const { data: config } = useApiResource("/config/map/");
  const [selected, setSelected] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [showNeeds, setShowNeeds] = useState(true);
  const [showStock, setShowStock] = useState(true);
  const [addOpen, setAddOpen] = useState(false);
  const needs = Array.isArray(needsData) ? needsData.filter((n) => n.latitude != null && n.longitude != null && n.status !== "confirmed") : [];
  const stock = Array.isArray(stockData) ? stockData.filter((s) => s.latitude != null && s.longitude != null && Number(s.available_quantity ?? s.quantity) > 0) : [];
  const tileUrl = (config?.tile_url || "https://tile.openstreetmap.org/{z}/{x}/{y}.png").replace("https://{s}.tile.openstreetmap.org", "https://tile.openstreetmap.org");
  const center = [23.8103, 90.4125];
  const selectedNeed = selected?.kind === "need";
  useEffect(() => {
    if (!selectedNeed) { setSuggestions([]); return; }
    let active = true;
    apiGet(`/matches/?need_id=${encodeURIComponent(selected.item.id)}`).then((rows) => { if (active) setSuggestions(rows); }).catch(() => { if (active) setSuggestions([]); });
    return () => { active = false; };
  }, [selected?.kind, selected?.item?.id, selectedNeed]);
  const loading = needsLoading || stockLoading;
  return <section className="map-page" aria-label="Relief needs and help centres map">
    <div className="map-canvas">
      <MapContainer center={center} zoom={7} minZoom={5} maxZoom={18} scrollWheelZoom className="leaflet-relief-map">
        <ResizeMap />
        <TileLayer attribution={config?.attribution || '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'} url={tileUrl} />
        <MarkerClusterGroup chunkedLoading showCoverageOnHover={false} maxClusterRadius={44}>
          {showNeeds && needs.map((need) => <Marker key={`need-${need.id}`} position={[Number(need.latitude), Number(need.longitude)]} icon={needIcon(need)} eventHandlers={{ click: () => setSelected({ kind: "need", item: need }) }} />)}
          {showStock && stock.map((item) => <Marker key={`stock-${item.id}`} position={[Number(item.latitude), Number(item.longitude)]} icon={stockIcon()} eventHandlers={{ click: () => setSelected({ kind: "stock", item }) }} />)}
        </MarkerClusterGroup>
      </MapContainer>
      <div className="map-floating map-heading"><span className="map-heading-dot" />Live coordination map <small>{needs.length} needs · {stock.length} help points</small></div>
      <div className="map-add-wrap">
        <button className="map-add-button" type="button" aria-expanded={addOpen} onClick={() => setAddOpen((open) => !open)}>＋ Add</button>
        {addOpen && <div className="map-add-menu"><strong>Add to the map</strong><button type="button" onClick={() => navigate("/needs?new=1&map=1")}>🔴 Need / emergency</button><button type="button" onClick={() => navigate("/stock?new=1&map=1")}>🟢 Help centre / stock</button></div>}
      </div>
      <div className="map-floating map-filter-box" aria-label="Map marker filters">
        <label><input type="checkbox" checked={showNeeds} onChange={(event) => setShowNeeds(event.target.checked)} /><i className="legend-need" />Needs</label>
        <label><input type="checkbox" checked={showStock} onChange={(event) => setShowStock(event.target.checked)} /><i className="legend-stock" />Help centres</label>
      </div>
      {loading && <div className="map-loading">Loading relief locations…</div>}
      {(needsError || stockError) && <div className="map-loading map-error">Map data could not be loaded. {needsError || stockError}</div>}
      {!loading && needs.length + stock.length === 0 && <div className="map-loading map-empty">No mapped records yet. Add coordinates to a need or stock item to place it here.</div>}
      {selected && <>
        <button className="map-drawer-scrim" aria-label="Close map details" onClick={() => setSelected(null)} />
        <aside className="map-detail-drawer" aria-label={`${selectedNeed ? "Need" : "Help centre"} details`}>
          <button className="map-drawer-close" onClick={() => setSelected(null)} aria-label="Close details">×</button>
          <span className={`map-detail-kicker ${selectedNeed ? "need-kicker" : "stock-kicker"}`}>{selectedNeed ? `${selected.item.urgency} priority need` : "Help centre · available stock"}</span>
          <h2>{selectedNeed ? selected.item.title : selected.item.organization_name || selected.item.location_name}</h2>
          <p className="map-drawer-location">⌖ {selected.item.location_name}{selected.item.upazila ? `, ${selected.item.upazila}` : ""}, {selected.item.district}</p>
          {selectedNeed ? <>
            {selected.item.media?.[0]?.image && <img className="map-drawer-photo" src={selected.item.media[0].image} alt="Need location" />}
            <div className="map-detail-quantity">{selected.item.people_affected} <small>people affected / at risk</small></div>
            <p className="map-request-amount">Relief needed: <strong>{selected.item.quantity} {selected.item.unit}</strong></p>
            {selected.item.description && <p className="map-detail-description">{selected.item.description}</p>}
            <div className="map-detail-stats"><span><b>{selected.item.interest_count || 0}</b> interested</span><span><b>{selected.item.going_count || 0}</b> going</span><span><b>{selected.item.helped_count || 0}</b> helped</span></div>
            {suggestions.length > 0 && <section className="map-suggestions"><h3>Suggested nearby help</h3>{suggestions.slice(0, 3).map((match) => <div className="map-suggestion" key={match.id}><strong>{match.organization.name}</strong><span>{match.stock.name} · {match.stock.available_quantity} {match.stock.unit}</span><small>{match.score}/100 match{match.distance_km != null ? ` · ${match.distance_km} km` : ""}</small></div>)}<Link to="/matches">See all matches →</Link></section>}
            <Link className="button button-primary map-detail-action" to={`/needs/${selected.item.id}`}>View full details →</Link>
          </> : <>
            <div className="map-detail-quantity">{selected.item.available_quantity ?? selected.item.quantity} <small>{selected.item.unit} available · {selected.item.name}</small></div>
            <dl className="map-stock-meta"><dt>Support category</dt><dd>{selected.item.category}</dd><dt>Expiry</dt><dd>{selected.item.expiry_date || "Not provided"}</dd><dt>Contact</dt><dd>{selected.item.organization_email || "Not provided"}</dd><dt>Coordinates</dt><dd>{Number(selected.item.latitude).toFixed(4)}, {Number(selected.item.longitude).toFixed(4)}</dd></dl>
            <Link className="button button-primary map-detail-action" to="/stock">Browse stock records →</Link>
          </>}
        </aside>
      </>}
      <div className="map-attribution">{config?.attribution || "© OpenStreetMap contributors"}</div>
    </div>
  </section>;
}
