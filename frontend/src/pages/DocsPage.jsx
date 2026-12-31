import { Link } from "react-router-dom";
import Brand from "../components/Brand.jsx";
import PageHeading from "../components/PageHeading.jsx";

export default function DocsPage() {
  return <div className="public-docs">
    <header className="landing-nav"><Link to="/"><Brand /></Link><nav className="landing-links"><Link to="/assistant">Relief assistant</Link><Link className="button button-secondary" to="/login">Sign in</Link></nav></header>
    <main className="docs-main">
      <PageHeading eyebrow="Platform guide" title="How ReliefMatch works" description="A shared workflow for reporting community needs, coordinating verified NGO resources, and tracking volunteer operations." />
      <div className="docs-grid">
        <article className="docs-card"><h2>Emergency requests</h2><p>Community members and volunteers can report food, water, medical, shelter, rescue, clothing, and other needs. Requests include quantity, people affected, urgency, and a place description. Reports begin pending administrator review; submitting one does not guarantee immediate rescue.</p></article>
        <article className="docs-card"><h2>Verification and location privacy</h2><p>Only administrators can verify or reject reports. Precise coordinates are optional and require consent. Before verification, only the requester and administrators can see a precise pin. Other users see verified map points at approximate precision.</p></article>
        <article className="docs-card"><h2>NGO matching and stock</h2><p>Verified NGOs can maintain inventory and compare it with verified requests. Deterministic scores explain quantity coverage, location, urgency, and expiry. An NGO must accept a match before stock is reserved; partial allocations can be completed by multiple operations.</p></article>
        <article className="docs-card"><h2>Volunteer operations</h2><p>Volunteers can register skills, preferred areas, and availability, then accept an available task. Administrators can also assign volunteers. The assigned volunteer or NGO records progress and completion.</p></article>
        <article className="docs-card"><h2>Notifications and analytics</h2><p>Request and assignment changes create private notification records. The browser checks for updates every 20 seconds. Platform totals and district summaries are computed from database records, not demonstration figures.</p></article>
        <article className="docs-card"><h2>Bengali and English assistant</h2><p>The assistant answers from verified request and eligible stock records. Gemini is optional and only extracts search intent on the backend. Two to five numbered AI keys can rotate after transient failures; retry count, backoff, and cooldown are bounded. The legacy single Gemini key remains supported. Without usable keys, local keyword parsing is used.</p></article>
        <article className="docs-card"><h2>Public demo accounts</h2><p>These are fictional, demo-only accounts. They contain no personal data and must not be used for real relief work.</p><p><strong>Shared demo password:</strong> <code>DemoOnly-ReliefMatch-26!</code></p><ul><li>Admin: <code>demo.admin@reliefmatch.test</code></li><li>Community: <code>demo.member01@reliefmatch.test</code></li><li>Volunteer: <code>demo.volunteer01@reliefmatch.test</code></li><li>NGO: <code>demo.ngo.river@reliefmatch.test</code></li></ul></article>
        <article className="docs-card"><h2>Map and external services</h2><p>The Leaflet map uses real verified request coordinates at approximate precision and listed stock from verified organizations. OpenStreetMap tiles and Nominatim reverse geocoding require visible attribution and policy-compliant use.</p></article>
        <article className="docs-card"><h2>Limits and setup</h2><p>No emergency-contact directory, disaster-area data feed, testimonials, or rescue guarantee is provided. See the repository README for local setup, environment variables, migrations, and tests.</p><Link className="back-link" to="/assistant">Ask the relief assistant</Link></article>
      </div>
    </main>
    <footer className="landing-footer"><Brand /><span>ReliefMatch · Platform guide</span></footer>
  </div>;
}
