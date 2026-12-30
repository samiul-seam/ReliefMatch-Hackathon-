import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Brand from "../components/Brand.jsx";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function LoginPage() {
  const { login, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try { await login(email, password); navigate("/dashboard", { replace: true }); }
    catch (err) { setError(err.message || "Sign in failed."); }
    finally { setBusy(false); }
  }

  useEffect(() => { if (user) navigate("/dashboard", { replace: true }); }, [user, navigate]);
  return (
    <main className="login-wrap">
      <section className="login-card">
        <Brand />
        <h1>Welcome back</h1>
        <p>{location.state?.registered ? "Your account was created. Sign in to continue." : "Sign in to your ReliefMatch workspace."}</p>
        <form onSubmit={submit}>
          <label className="field-label" htmlFor="email">Email</label>
          <input className="text-input" id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
          <label className="field-label" htmlFor="password">Password</label>
          <input className="text-input" id="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="current-password" />
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button-primary" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <p className="login-signup">New to ReliefMatch? <Link className="back-link" to="/register">Create an account</Link></p>
        <Link className="back-link" to="/">← Back to home</Link>
      </section>
    </main>
  );
}
