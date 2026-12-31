import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState.jsx";
import NeedComposer from "../components/NeedComposer.jsx";
import NeedFeedCard from "../components/NeedFeedCard.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function DashboardPage() {
  const { user } = useAuth();
  const [searchText, setSearchText] = useState("");
  const [query, setQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setQuery(searchText.trim()), 350);
    return () => clearTimeout(timer);
  }, [searchText]);
  const path = query ? `/needs/smart-search/?q=${encodeURIComponent(query)}` : "/needs/";
  const feed = useApiResource(path);
  useEffect(() => {
    const timer = setInterval(() => feed.refresh(), 20000);
    return () => clearInterval(timer);
  }, [feed.refresh]);
  const rows = Array.isArray(feed.data) ? feed.data : feed.data?.results || [];

  return <div className="feed-page">
    <div className="feed-primary-controls">
      {user?.role === "volunteer" || user?.role === "user" || user?.role === "admin" ? <NeedComposer onCreated={feed.refresh} /> : <Link className="ngo-create-post" to="/stock"><span>+</span><span>Add available stock</span></Link>}
      <button className={`feed-search-toggle${searchOpen ? " active" : ""}`} type="button" aria-label={searchOpen ? "Close feed search" : "Search feed"} aria-expanded={searchOpen} onClick={() => { setSearchOpen((open) => !open); if (searchOpen) { setSearchText(""); setQuery(""); } }}>⌕</button>
    </div>
    {searchOpen && <form className="feed-search" onSubmit={(event) => { event.preventDefault(); setQuery(searchText.trim()); }}>
      <span className="search-icon" aria-hidden="true">⌕</span>
      <input autoFocus value={searchText} onChange={(event) => setSearchText(event.target.value)} placeholder="Find a request, item, or place…" aria-label="Search community needs" />
      {searchText && <button type="button" onClick={() => { setSearchText(""); setQuery(""); }}>Clear</button>}
      {query && <span className={`search-mode${feed.data?.mode === "gemini" ? " search-mode-ai" : ""}`}>{feed.data?.mode === "gemini" ? "AI" : "Search"}</span>}
    </form>}
    <main className="feed-column">
      {feed.loading ? <div className="feed-loading">Loading posts…</div> : feed.error ? <div className="notice"><div><strong>Feed unavailable</strong>{feed.error}</div></div> : rows.length ? <div className="feed-list">{rows.map((need) => <NeedFeedCard key={need.id} need={need} onChanged={feed.refresh} compact />)}</div> : <EmptyState icon="＋" title={query ? "No matching posts" : "No posts yet"}>{query ? "Try another word or place." : "When someone shares a need, it will appear here."}</EmptyState>}
    </main>
  </div>;
}
