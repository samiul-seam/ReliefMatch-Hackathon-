import { useMemo, useState } from "react";
import EmptyState from "../components/EmptyState.jsx";
import NeedFeedCard from "../components/NeedFeedCard.jsx";
import PageHeading from "../components/PageHeading.jsx";
import useApiResource from "../hooks/useApiResource.js";

const filters = [
  ["all", "All activity"],
  ["interested", "Interested"],
  ["going", "I’m going"],
  ["helped", "I helped"],
];

const stateLabels = { interested: "Interested", going: "I’m going", helped: "I helped" };

export default function MyActivityPage() {
  const { data, loading, error, refresh } = useApiResource("/needs/");
  const [filter, setFilter] = useState("all");
  const entries = useMemo(() => {
    const needs = Array.isArray(data) ? data : [];
    return needs
      .filter((need) => need.my_interest_state && (filter === "all" || need.my_interest_state === filter))
      .sort((a, b) => new Date(b.my_interest_updated_at || b.updated_at) - new Date(a.my_interest_updated_at || a.updated_at));
  }, [data, filter]);
  const counts = useMemo(() => {
    const needs = Array.isArray(data) ? data : [];
    return Object.fromEntries(filters.map(([key]) => [key, key === "all" ? needs.filter((need) => need.my_interest_state).length : needs.filter((need) => need.my_interest_state === key).length]));
  }, [data]);

  return <div className="activity-page">
    <PageHeading title="My activity" description="Posts you’ve responded to, ordered by your latest update." />
    <nav className="activity-filters" aria-label="Filter your activity">
      {filters.map(([key, label]) => <button type="button" key={key} className={filter === key ? "activity-filter active" : "activity-filter"} onClick={() => setFilter(key)}>{label}<span>{counts[key] || 0}</span></button>)}
    </nav>
    {loading ? <p className="muted-copy">Loading your activity…</p> : error ? <p className="form-error">{error}</p> : entries.length ? <div className="activity-list">{entries.map((need) => <div className="activity-entry" key={need.id}>
      <header><span className={`activity-state activity-state-${need.my_interest_state}`}>{stateLabels[need.my_interest_state]}</span><time>{need.my_interest_updated_at ? new Date(need.my_interest_updated_at).toLocaleString() : "Activity recorded"}</time></header>
      <NeedFeedCard need={need} onChanged={refresh} compact />
    </div>)}</div> : <EmptyState icon="◷" title={filter === "all" ? "No activity yet" : `No “${stateLabels[filter]}” posts`}>Posts you mark Interested or I’m going will be collected here so you can find them again.</EmptyState>}
  </div>;
}
