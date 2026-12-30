import { useEffect, useState } from "react";
import { apiGet } from "../lib/apiClient.js";

export default function useApiHealth() {
  const [state, setState] = useState({ status: "loading", message: "Checking Django API…" });

  useEffect(() => {
    const controller = new AbortController();
    apiGet("/health/", { signal: controller.signal })
      .then((data) => setState({ status: "online", message: `${data.service} connected` }))
      .catch((error) => {
        if (error.name !== "AbortError") {
          setState({ status: "offline", message: "Start Django at 127.0.0.1:8000 to connect." });
        }
      });

    return () => controller.abort();
  }, []);

  return state;
}
