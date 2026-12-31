import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiGet, apiPost } from "../lib/apiClient.js";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function MatchesPage() {
  const { user } = useAuth();
  const { data, loading, error } = useApiResource("/needs/");
  const needs = Array.isArray(data) ? data.filter((need) => ["verified", "assigned"].includes(need.status)) : [];
  const [needId, setNeedId] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [busy, setBusy] = useState(false);
  const [acceptingId, setAcceptingId] = useState(null);
  const [matchError, setMatchError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => { if (needs.length && !needId) setNeedId(String(needs[0].id)); }, [needs, needId]);
  useEffect(() => {
    if (!needId) return;
    let active = true; setBusy(true); setMatchError("");
    apiGet(`/matches/?need_id=${encodeURIComponent(needId)}`).then((rows) => { if (active) setSuggestions(rows); }).catch((err) => { if (active) setMatchError(err.message); }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [needId]);
  const selectedNeed = needs.find((need) => String(need.id) === needId);
  async function accept(suggestion) {
    setAcceptingId(suggestion.id); setMatchError(""); setNotice("");
    try {
      const result = await apiPost(`/matches/${suggestion.id}/accept/`, { need_id: selectedNeed.id });
      setNotice(`Reserved ${result.quantity} ${suggestion.stock.unit} for ${selectedNeed.title}.`);
      setSuggestions(await apiGet(`/matches/?need_id=${encodeURIComponent(needId)}`));
    } catch (err) { setMatchError(err.message); }
    finally { setAcceptingId(null); }
  }
  async function decline(suggestion) {
    setAcceptingId(suggestion.id); setMatchError(""); setNotice("");
    try {
      await apiPost(`/matches/${suggestion.id}/decline/`, { need_id: selectedNeed.id });
      setNotice(`Declined this stock match for ${selectedNeed.title}.`);
      setSuggestions(await apiGet(`/matches/?need_id=${encodeURIComponent(needId)}`));
    } catch (err) { setMatchError(err.message); }
    finally { setAcceptingId(null); }
  }
  return <>
    <PageHeading title="Suggested matches" description="Compare available, verified NGO stock with community requests. Every score shows its factors." />
    {loading ? <p className="muted-copy">Loading requests...</p> : error ? <p className="form-error">{error}</p> : needs.length ? <>
      <section className="match-picker"><label htmlFor="match-need">Verified request</label><select id="match-need" className="text-input" value={needId} onChange={(event) => setNeedId(event.target.value)}>{needs.map((need) => <option key={need.id} value={need.id}>{need.title} - {need.location_name}, {need.district}</option>)}</select>{selectedNeed && <Link to={`/needs/${selectedNeed.id}`}>View request</Link>}</section>
      {busy ? <p className="muted-copy">Scoring available help...</p> : matchError ? <p className="form-error" role="alert">{matchError}</p> : suggestions.length ? <div className="match-list">{suggestions.map((suggestion) => <article className="match-card" key={suggestion.id}>
        <div className="match-score" aria-label={`${suggestion.score} match score`}>{suggestion.score}<small>/100</small></div>
        <div className="match-card-main"><span className="kicker">Verified help centre - {suggestion.stock.category}</span><h2>{suggestion.organization.name}</h2><p>{suggestion.stock.name} - {suggestion.stock.available_quantity} {suggestion.stock.unit} available</p><p className="match-location">{suggestion.stock.location_name}, {suggestion.stock.district}{suggestion.distance_km != null ? ` - ${suggestion.distance_km} km away` : ""}</p><ul>{suggestion.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>{user?.role === "ngo" && user?.is_verified && suggestion.organization.id === user.id && <div className="form-actions"><button type="button" className="button button-primary" disabled={acceptingId === suggestion.id} onClick={() => accept(suggestion)}>{acceptingId === suggestion.id ? "Saving..." : "Accept and reserve stock"}</button><button type="button" className="button button-secondary" disabled={acceptingId === suggestion.id} onClick={() => decline(suggestion)}>Decline match</button></div>}</div>
      </article>)}</div> : <EmptyState icon="↔" title="No suitable stock found">No available, unexpired stock records match this request category.</EmptyState>}
      {notice && <p className="form-success" role="status">{notice}</p>}
      <p className="match-note">Suggestions do not reserve stock. A reservation is made only when the verified NGO accepts the match.</p>
    </> : <EmptyState icon="+" title="No verified requests to match">Requests appear here after an administrator verifies them.</EmptyState>}
  </>;
}
