let _sessionToken: string | null =
  typeof window !== "undefined" ? localStorage.getItem("session_token") : null;

export function setSessionToken(token: string | null) {
  _sessionToken = token;
  if (typeof window !== "undefined") {
    if (token) localStorage.setItem("session_token", token);
    else localStorage.removeItem("session_token");
  }
}

export function getSessionToken(): string | null {
  return _sessionToken;
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function fetchApi(
  path: string,
  init: RequestInit = {},
): Promise<Response> {
  const url = path.startsWith("http") ? path : `${API_BASE}${path}`;
  const headers = new Headers(init.headers);
  if (_sessionToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${_sessionToken}`);
  }
  return fetch(url, { ...init, headers, credentials: "include" });
}
