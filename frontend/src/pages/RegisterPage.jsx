import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import Brand from "../components/Brand.jsx";
import { useAuth } from "../contexts/AuthContext.jsx";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const initialRole = ["user", "volunteer", "ngo"].includes(searchParams.get("role")) ? searchParams.get("role") : "user";
  const [form, setForm] = useState({ email: "", password: "", first_name: "", last_name: "", role: initialRole, organization_name: "", phone: "", skills: "", preferred_areas: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await register(form);
      navigate("/login", { replace: true, state: { registered: true } });
    } catch (err) { setError(err.message || "Account creation failed."); }
    finally { setBusy(false); }
  }

  return (
    <main className="login-wrap">
      <section className="login-card register-card">
        <Brand />
        <h1>Create an account</h1>
        <p>Create a community account, join as a volunteer, or register an NGO for administrator review.</p>
        <form onSubmit={submit}>
          <div className="form-grid">
            <div><label className="field-label" htmlFor="first-name">First name</label><input className="text-input" id="first-name" value={form.first_name} onChange={update("first_name")} /></div>
            <div><label className="field-label" htmlFor="last-name">Last name</label><input className="text-input" id="last-name" value={form.last_name} onChange={update("last_name")} /></div>
          </div>
          <label className="field-label" htmlFor="reg-email">Email</label><input className="text-input" id="reg-email" type="email" value={form.email} onChange={update("email")} required autoComplete="email" />
          <label className="field-label" htmlFor="reg-password">Password</label><input className="text-input" id="reg-password" type="password" value={form.password} onChange={update("password")} required minLength={8} autoComplete="new-password" />
          <label className="field-label" htmlFor="role">Account type</label>
          <select className="text-input" id="role" value={form.role} onChange={update("role")}><option value="user">Community member</option><option value="volunteer">Volunteer</option><option value="ngo">NGO</option></select>
          {form.role === "ngo" && <><label className="field-label" htmlFor="organization">Organization name</label><input className="text-input" id="organization" value={form.organization_name} onChange={update("organization_name")} required /></>}
          {form.role === "volunteer" && <><label className="field-label" htmlFor="skills">Skills (optional)</label><input className="text-input" id="skills" value={form.skills} onChange={update("skills")} placeholder="First aid, logistics, driving" /><label className="field-label" htmlFor="areas">Preferred working areas</label><input className="text-input" id="areas" value={form.preferred_areas} onChange={update("preferred_areas")} placeholder="Districts or upazilas" /></>}
          <label className="field-label" htmlFor="phone">Phone (optional)</label><input className="text-input" id="phone" value={form.phone} onChange={update("phone")} />
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button-primary" type="submit" disabled={busy}>{busy ? "Creating…" : "Create account"}</button>
        </form>
        <p className="login-signup">Already registered? <Link className="back-link" to="/login">Sign in</Link></p>
      </section>
    </main>
  );
}
