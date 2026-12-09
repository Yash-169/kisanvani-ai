const rawApiUrl = (import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");

export function apiUrl(path) {
  return rawApiUrl ? `${rawApiUrl}${path}` : path;
}

export function wsUrl(path) {
  if (rawApiUrl) {
    const wsBase = rawApiUrl.replace(/^http/i, "ws");
    return `${wsBase}${path}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}${path}`;
}
