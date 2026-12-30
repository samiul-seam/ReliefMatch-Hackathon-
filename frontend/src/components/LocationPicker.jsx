import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { MapContainer, Marker, TileLayer, useMapEvents } from "react-leaflet";
import { apiGet } from "../lib/apiClient.js";
import { reverseGeocode } from "../lib/reverseGeocode.js";

const bangladeshCenter = [23.8103, 90.4125];
const pinIcon = L.divIcon({ className: "location-picker-pin-wrap", html: '<span class="location-picker-pin"></span>', iconSize: [24, 32], iconAnchor: [12, 30] });

function ClickToChoose({ onChoose }) {
  useMapEvents({ click(event) { onChoose(event.latlng.lat, event.latlng.lng); } });
  return null;
}

export default function LocationPicker({ latitude, longitude, onChange, onAddressResolved, label = "Choose location on map", initiallyOpen = false }) {
  const [open, setOpen] = useState(initiallyOpen);
  const [tileUrl, setTileUrl] = useState("https://tile.openstreetmap.org/{z}/{x}/{y}.png");
  const [attribution, setAttribution] = useState('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors');
  const [lookupStatus, setLookupStatus] = useState("");
  const addressCallback = useRef(onAddressResolved);
  useEffect(() => { addressCallback.current = onAddressResolved; }, [onAddressResolved]);
  const hasCoordinates = latitude !== "" && latitude != null && longitude !== "" && longitude != null;
  const position = hasCoordinates ? [Number(latitude), Number(longitude)] : null;
  useEffect(() => {
    let active = true;
    apiGet("/config/map/").then((config) => {
      if (!active) return;
      setTileUrl((config.tile_url || "https://tile.openstreetmap.org/{z}/{x}/{y}.png").replace("https://{s}.tile.openstreetmap.org", "https://tile.openstreetmap.org"));
      if (config.attribution) setAttribution(config.attribution);
    }).catch(() => {});
    return () => { active = false; };
  }, []);
  useEffect(() => {
    if (!hasCoordinates) return undefined;
    const controller = new AbortController();
    setLookupStatus("Looking up place, district, and upazila…");
    const timer = setTimeout(() => {
      reverseGeocode(Number(latitude), Number(longitude), controller.signal)
        .then((address) => {
          if (controller.signal.aborted) return;
          addressCallback.current?.(address);
          const found = [address.location_name, address.upazila, address.district].filter(Boolean).length;
          setLookupStatus(found ? "Location details filled from the map pin." : "Place details not found. You can enter them manually.");
        })
        .catch((error) => { if (!controller.signal.aborted) setLookupStatus("Place lookup unavailable. You can enter the location details manually."); });
    }, 450);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [latitude, longitude, hasCoordinates]);
  const choose = (lat, lng) => onChange({ latitude: Number(lat.toFixed(6)), longitude: Number(lng.toFixed(6)) });

  return <section className="location-picker">
    <div className="location-picker-summary">
        <div><strong>{hasCoordinates ? "Map pin selected" : "Add a map pin"}</strong><small>{hasCoordinates ? (lookupStatus || `${Number(latitude).toFixed(5)}, ${Number(longitude).toFixed(5)}`) : "Tap the map to place a pin; drag it to adjust."}</small></div>
      <button className="location-picker-toggle" type="button" onClick={() => setOpen((value) => !value)}>{open ? "Close map" : hasCoordinates ? "Change pin" : label}</button>
    </div>
    {open && <div className="location-picker-map-wrap">
      <MapContainer center={position || bangladeshCenter} zoom={position ? 13 : 7} scrollWheelZoom className="location-picker-map">
        <TileLayer url={tileUrl} attribution={attribution} />
        <ClickToChoose onChoose={choose} />
        {position && <Marker position={position} icon={pinIcon} draggable eventHandlers={{ dragend(event) { const point = event.target.getLatLng(); choose(point.lat, point.lng); } }} />}
      </MapContainer>
      <div className="location-picker-help">Tap to place · drag to adjust · address lookup by Nominatim · © OpenStreetMap</div>
    </div>}
  </section>;
}
