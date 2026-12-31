import { Link } from "react-router-dom";
import Brand from "../components/Brand.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { useAuth } from "../contexts/AuthContext.jsx";

const format = (value) => new Intl.NumberFormat().format(value || 0);
const display = (loading, error, value) => loading ? "..." : error ? "Unavailable" : format(value);

export default function LandingPage() {
  const { user, status } = useAuth();
  const { data, loading, error } = useApiResource("/analytics/summary/");
  const profileName = user?.organization_name || user?.first_name || user?.email?.split("@")[0] || "Profile";
  const initials = profileName.split(/[\s._-]+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase() || "U";
  return <div className="landing">
    <header className="landing-nav">
      <Brand />
      <nav className="landing-links" aria-label="Public navigation"><Link to="/docs">About</Link><Link to="/assistant">Assistant</Link>{status === "loading" ? null : user ? <Link className="profile-avatar" to="/overview" title={profileName} aria-label={`Profile: ${profileName}`}>{initials}</Link> : <><Link className="button button-secondary" to="/login">Sign in</Link><Link className="button button-primary" to="/register">Join ReliefMatch</Link></>}</nav>
    </header>
    <main className="landing-main">
      <section className="landing-hero">
        <span className="eyebrow"><span className="eyebrow-dot" /> Humanitarian coordination for communities</span>
        <h1>Make urgent needs visible. Coordinate the next step.</h1>
        <p className="hero-copy">ReliefMatch brings community requests, verified relief organizations, available supplies, and volunteer operations into one shared workspace.</p>
        <div className="button-row"><Link className="button button-primary" to="/register?role=user">Request emergency help</Link><Link className="button button-secondary" to="/register?role=volunteer">Become a volunteer</Link><Link className="button button-secondary" to="/register?role=ngo">Donate resources</Link></div>
        <p className="landing-disclaimer">Submitting a request does not guarantee immediate rescue. Emergency requests are reviewed before precise locations appear to relief partners.</p>
      </section>
      <section className="landing-feature-grid" aria-label="ReliefMatch features">
        <article><span className="landing-feature-mark" aria-hidden="true">01</span><h2>Community needs</h2><p>Share and follow emergency requests with clear review and response statuses.</p></article>
        <article><span className="landing-feature-mark" aria-hidden="true">02</span><h2>Verified coordination</h2><p>Relief partners can compare requests with available supplies and coordinate distribution.</p></article>
        <article><span className="landing-feature-mark" aria-hidden="true">03</span><h2>Shared operations</h2><p>Volunteers and organizations can follow assignments and keep progress visible.</p></article>
      </section>
      <section className="landing-impact" aria-label="Current platform records"><div><span>Requests recorded</span><strong>{display(loading, error, data?.requests_total)}</strong></div><div><span>Resolved requests</span><strong>{display(loading, error, data?.requests_resolved)}</strong></div><div><span>Verified NGOs</span><strong>{display(loading, error, data?.active_ngos)}</strong></div><div><span>People listed on resolved requests</span><strong>{display(loading, error, data?.people_assisted)}</strong></div></section>
      <section className="landing-section"><header><span className="kicker">How ReliefMatch works</span><h2>A clear path from report to response</h2></header><div className="landing-steps"><article><b>01</b><h3>Report a need</h3><p>Share the category, urgency, affected people, and a place description. Precise coordinates are optional and require consent.</p></article><article><b>02</b><h3>Review and match</h3><p>Administrators review reports. Verified NGOs can compare relevant requests with their available stock.</p></article><article><b>03</b><h3>Track the operation</h3><p>Accepted stock is reserved, tasks can be assigned to volunteers, and progress updates are recorded.</p></article></div></section>
      <section className="landing-live"><div><span className="kicker">Live platform overview</span><h2>See what is recorded right now</h2><p>Counts come from current ReliefMatch records. Reports awaiting review are not presented as verified incidents.</p></div><div className="landing-live-counts"><p><strong>{display(loading, error, data?.requests_pending)}</strong><span>Pending review</span></p><p><strong>{display(loading, error, data?.requests_active)}</strong><span>Active operations</span></p><p><strong>{display(loading, error, data?.stock_available)}</strong><span>Available stock records</span></p></div></section>
      {data?.verified_organizations?.length > 0 && <section className="landing-orgs"><span className="kicker">Verified organizations</span><div>{data.verified_organizations.map((name) => <span key={name}>{name}</span>)}</div></section>}
      <section className="landing-volunteer"><div><span className="kicker">For volunteers</span><h2>Bring your skills where they can help.</h2><p>Register your skills and preferred areas. Administrators can assign eligible volunteers to active relief operations.</p></div><Link className="button button-primary" to="/register?role=volunteer">Become a volunteer</Link></section>
    </main>
    <footer className="landing-footer"><Brand /><p>ReliefMatch · Community needs and relief coordination</p><nav><Link to="/docs">Project information</Link><Link to="/login">Sign in</Link></nav></footer>
  </div>;
}
