import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiGet } from "../lib/apiClient.js";

export default function MatchesPage() {
  const { data, loading, error } = useApiResource("/needs/");
  const needs = Array.isArray(data) ? data.filter((need) => need.status !== "confirmed") : [];
  const [needId, setNeedId] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [busy, setBusy] = useState(false);
  const [matchError, setMatchError] = useState("");
  useEffect(() => { if (needs.length && !needId) setNeedId(String(needs[0].id)); }, [needs, needId]);
  useEffect(() => {
    if (!needId) return;
    let active = true; setBusy(true); setMatchError("");
    apiGet(`/matches/?need_id=${encodeURIComponent(needId)}`).then((rows) => { if (active) setSuggestions(rows); }).catch((err) => { if (active) setMatchError(err.message); }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [needId]);
  const selectedNeed = needs.find((need) => String(need.id) === needId);
  return <>
    <PageHeading title="Suggested matches" description="Compare available, verified NGO stock with community requests. Every score shows the factors used." />
    {loading ? <p className="muted-copy">Loading requests…</p> : error ? <p className="form-error">{error}</p> : needs.length ? <>
      <section className="match-picker"><label htmlFor="match-need">Request to match</label><select id="match-need" className="text-input" value={needId} onChange={(event) => setNeedId(event.target.value)}>{needs.map((need) => <option key={need.id} value={need.id}>{need.title} · {need.location_name}, {need.district}</option>)}</select>{selectedNeed && <Link to={`/needs/${selectedNeed.id}`}>View request →</Link>}</section>
      {busy ? <p className="muted-copy">Scoring available help…</p> : matchError ? <p className="form-error">{matchError}</p> : suggestions.length ? <div className="match-list">{suggestions.map((suggestion) => <article className="match-card" key={suggestion.id}>
        <div className="match-score" aria-label={`${suggestion.score} match score`}>{suggestion.score}<small>/100</small></div>
        <div className="match-card-main"><span className="kicker">Verified help centre · {suggestion.stock.category}</span><h2>{suggestion.organization.name}</h2><p>{suggestion.stock.name} · {suggestion.stock.available_quantity} {suggestion.stock.unit} available</p><p className="match-location">⌖ {suggestion.stock.location_name}, {suggestion.stock.district}{suggestion.distance_km != null ? ` · ${suggestion.distance_km} km away` : ""}</p><ul>{suggestion.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul></div>
      </article>)}</div> : <EmptyState icon="⇄" title="No suitable stock found">There is no available, unexpired stock in this request category yet.</EmptyState>}
      <p className="match-note">These are suggestions only. Stock is not reserved and no NGO has accepted a handoff yet.</p>
    </> : <EmptyState icon="＋" title="No open requests to match">Create a need first. Compatible verified stock will be scored here.</EmptyState>}
  </>;
}
