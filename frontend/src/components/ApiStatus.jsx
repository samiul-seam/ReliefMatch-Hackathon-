import useApiHealth from "../hooks/useApiHealth.js";

export default function ApiStatus() {
  const api = useApiHealth();
  return (
    <div className="notice" role="status">
      <span className="notice-icon">●</span>
      <div><strong>API: {api.status}</strong>{api.message}</div>
    </div>
  );
}
