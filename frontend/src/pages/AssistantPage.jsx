import { useState } from "react";
import PageHeading from "../components/PageHeading.jsx";
import { apiPost } from "../lib/apiClient.js";

export default function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError("");
    try { setResult(await apiPost("/assistant/", { message: question })); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <main className="docs-main assistant-main">
    <PageHeading title="Relief assistant" description="Ask in Bengali or English about verified requests, listed NGO stock, and how to use ReliefMatch." />
    <section className="assistant-panel">
      <p>Availability answers use current verified platform records. Submitting a request does not guarantee immediate rescue.</p>
      <form onSubmit={submit}>
        <label htmlFor="assistant-question">Your question</label>
        <textarea id="assistant-question" className="text-input text-area" rows="4" maxLength="2000" value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Which verified food support is available in my district?" required />
        <button className="button button-primary" disabled={busy || !question.trim()}>{busy ? "Checking current records..." : "Ask assistant"}</button>
      </form>
      {error && <p className="form-error" role="alert">{error}</p>}
      {result && <div className="assistant-answer" aria-live="polite">
        <p className="assistant-user-message"><span>You asked</span>{question}</p>
        <div className="assistant-response">
          <strong><span aria-hidden="true">R</span> ReliefMatch assistant</strong>
          <p>{result.answer}</p>
          {result.stock?.length > 0 && <section><h2>Matching listed stock</h2>{result.stock.map((item, index) => <p key={`${item.item}-${index}`}><b>{item.item}</b> — {item.available} {item.unit} at {item.organization}, {item.location}.</p>)}</section>}
          {result.verified_requests?.length > 0 && <section><h2>Verified requests</h2>{result.verified_requests.map((item, index) => <p key={`${item.title}-${index}`}><b>{item.title}</b> — {item.people_affected} people, {item.location}.</p>)}</section>}
          <small>Data checked {new Date(result.data_as_of).toLocaleString()}. Records may be incomplete.</small>
        </div>
      </div>}
    </section>
  </main>;
}
