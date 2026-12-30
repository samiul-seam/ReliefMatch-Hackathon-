import { Link } from "react-router-dom";
import Brand from "../components/Brand.jsx";

const features = [
  ["⌖", "See needs clearly", "Bring community requests into one shared view."],
  ["⇄", "Coordinate supplies", "Help organizations find useful nearby stock."],
  ["✓", "Follow each handoff", "Keep the path from request to confirmation visible."],
];

export default function LandingPage() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <Brand />
        <nav className="landing-links" aria-label="Public navigation">
          <Link to="/dashboard">Feed</Link>
          <Link to="/map">Map</Link>
          <Link to="/docs">About the project</Link>
          <Link className="button button-secondary" to="/login">Sign in</Link>
        </nav>
      </header>
      <main className="landing-main">
        <section className="landing-hero">
          <span className="eyebrow"><span className="eyebrow-dot" /> Relief coordination workspace</span>
          <h1>Good relief starts with a clearer picture.</h1>
          <p className="hero-copy">ReliefMatch is being built to connect community needs with available support, so organizations can coordinate their next step with more confidence.</p>
          <div className="button-row">
            <Link className="button button-primary" to="/dashboard">Open workspace <span aria-hidden="true">→</span></Link>
            <Link className="button button-secondary" to="/docs">How this project works</Link>
          </div>
        </section>
        <section className="landing-cards" aria-label="Project goals">
          {features.map(([icon, title, description]) => (
            <article className="feature-card" key={title}>
              <div className="feature-icon" aria-hidden="true">{icon}</div>
              <h2>{title}</h2><p>{description}</p>
            </article>
          ))}
        </section>
      </main>
      <footer className="landing-footer">ReliefMatch · Development foundation · No live relief data is shown</footer>
    </div>
  );
}
