import { useState } from "react";
import EmptyState from "../components/EmptyState.jsx";
import PageHeading from "../components/PageHeading.jsx";
import { useAuth } from "../contexts/AuthContext.jsx";
import useApiResource from "../hooks/useApiResource.js";
import { apiDelete, apiPost } from "../lib/apiClient.js";

export default function AccountsPage() {
  const { user } = useAuth();
  const { data, loading, error, refresh } = useApiResource("/accounts/", { enabled: user?.role === "admin" });
  const [actionError, setActionError] = useState("");
  async function remove(account) {
    if (!window.confirm(`Delete the account ${account.email}? This cannot be undone.`)) return;
    try { await apiDelete(`/accounts/${account.id}/`); await refresh(); } catch (err) { setActionError(err.message); }
  }
  async function verify(account) {
    try { await apiPost(`/accounts/${account.id}/verify-ngo/`, {}); await refresh(); } catch (err) { setActionError(err.message); }
  }
  if (user?.role !== "admin") return <><PageHeading title="Accounts" description="Account administration is restricted to admin users." /><EmptyState title="Admin access required">Sign in with an administrator account to manage accounts.</EmptyState></>;
  return <>
    <PageHeading title="Accounts and NGO verification" description="Review registered accounts, verify NGO organizations, and remove accounts when their records allow it." />
    {actionError && <p className="form-error" role="alert">{actionError}</p>}
    {loading ? <p className="muted-copy">Loading accounts...</p> : error ? <p className="form-error">{error}</p> : data?.length ? <div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Organization</th><th>Verified</th><th>State</th><th>Actions</th></tr></thead><tbody>{data.map((account) => <tr key={account.id}><td>{[account.first_name, account.last_name].filter(Boolean).join(" ") || "-"}</td><td>{account.email}</td><td>{account.role}</td><td>{account.organization_name || "-"}</td><td>{account.is_verified ? "Yes" : "No"}</td><td>{account.is_active ? "Active" : "Inactive"}</td><td className="action-cell">{account.role === "ngo" && !account.is_verified && <button className="table-action" onClick={() => verify(account)}>Verify NGO</button>}<button className="table-action danger-action" onClick={() => remove(account)} disabled={account.id === user.id}>Delete</button></td></tr>)}</tbody></table></div> : <EmptyState title="No registered accounts">New registrations will appear here.</EmptyState>}
  </>;
}
