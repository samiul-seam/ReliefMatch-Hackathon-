import { useCallback, useEffect, useState } from "react";
import { apiGet } from "../lib/apiClient.js";

export default function useApiResource(path, { enabled = true } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(enabled);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    if (!enabled) return;
    setLoading(true);
    setError("");
    try {
      setData(await apiGet(path));
    } catch (err) {
      setError(err.message || "Could not load this resource.");
    } finally {
      setLoading(false);
    }
  }, [enabled, path]);

  useEffect(() => { refresh(); }, [refresh]);
  return { data, loading, error, refresh, setData };
}
