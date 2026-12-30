import { Link } from "react-router-dom";
import Brand from "../components/Brand.jsx";
import PageHeading from "../components/PageHeading.jsx";

export default function DocsPage() {
  return <div className="public-docs">
    <header className="landing-nav"><Brand /><Link className="button button-secondary" to="/login">Sign in</Link></header>
    <main className="docs-main">
      <PageHeading eyebrow="Public project docs" title="How ReliefMatch works" description="Community posts, help responses, project setup, and clear limits for this build." />
      <div className="docs-grid">
        <article className="docs-card"><h2>Community feed</h2><p>Authenticated users can browse needs, search items and places, open a detail page, respond that they are interested or going, and post updates. Owners can confirm a need as solved; solved posts appear muted.</p></article>
        <article className="docs-card"><h2>Needs and photos</h2><p>Volunteers can create, edit, and delete need posts with relief quantity, a separate count of people affected, urgency, location, optional photos, and a category. Picking a map pin fills place, district, and upazila from OpenStreetMap Nominatim; these names remain editable.</p></article>
        <article className="docs-card"><h2>Roles and stock</h2><p>NGOs can browse stock. An admin verifies an NGO before it can add, update, or delete stock. Volunteers can submit needs and respond to posts.</p></article>
        <article className="docs-card"><h2>Smart search</h2><p>When <code>GEMINI_API_KEY</code> is set, Gemini interprets search text into category, place, urgency, and keywords. Without a key or if the provider is unavailable, local Bangla/English keyword parsing runs and the UI labels that mode.</p></article>
        <article className="docs-card"><h2>Communication</h2><p>Each need detail page has a comments thread and a list of users who marked that they are going. “Helped” counts are self-reported; the owner’s solved confirmation remains a separate step.</p></article>
        <article className="docs-card"><h2>My activity</h2><p>Use the account menu’s My activity list to revisit posts you marked Interested, I’m going, or I helped. Entries are sorted by your latest response and can be filtered by status.</p></article>
        <article className="docs-card"><h2>Relief map</h2><p>The Feed and Map are the two top-level views. The responsive, draggable Leaflet map uses OpenStreetMap tiles, clusters close locations, labels red need markers with the number of people at risk, and opens need or green help-centre details when selected. Use Add on the map to start a need or stock record, then tap a point to set its location.</p></article>
        <article className="docs-card"><h2>Libraries and AI</h2><p>Django, Django REST Framework, CORS headers, SimpleJWT, python-dotenv, Pillow, Google GenAI SDK, React, React Router, Vite, Leaflet, React Leaflet, and React Leaflet Cluster. Gemini is optional and server-side; no key is bundled. Map tiles and reverse geocoding use OpenStreetMap services with attribution and request limits.</p></article>
        <article className="docs-card"><h2>Match suggestions and limits</h2><p>Matching suggestions compare category, available quantity, location distance, and expiry, then show a score breakdown in Matches and on the map. Suggestions do not reserve stock or represent accepted offers. Multi-NGO allocation, stock reservation, delivery workflow, and receiver confirmation remain to build.</p></article>
        <article className="docs-card"><h2>Local setup</h2><p>Run Django in <code>backend</code> and Vite in <code>frontend</code> in separate terminals. See the repository README for exact PowerShell commands.</p></article>
      </div>
    </main>
    <footer className="landing-footer">ReliefMatch · Public project documentation</footer>
  </div>;
}
