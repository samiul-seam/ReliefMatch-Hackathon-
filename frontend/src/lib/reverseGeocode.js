import { apiGet } from "./apiClient.js";

const wait = (milliseconds, signal) => new Promise((resolve, reject) => {
  const cleanup = () => signal?.removeEventListener("abort", abort);
  const timer = setTimeout(() => { cleanup(); resolve(); }, milliseconds);
  const abort = () => { clearTimeout(timer); cleanup(); reject(new DOMException("Aborted", "AbortError")); };
  signal?.addEventListener("abort", abort, { once: true });
});

export async function reverseGeocode(latitude, longitude, signal) {
  const path = `/config/reverse-geocode/?lat=${encodeURIComponent(latitude)}&lon=${encodeURIComponent(longitude)}`;
  try {
    return await apiGet(path, { signal });
  } catch (error) {
    if (!error.message.toLowerCase().includes("busy")) throw error;
    await wait(2200, signal);
    return apiGet(path, { signal });
  }
}
