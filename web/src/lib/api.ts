const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

async function request(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<Response> {
  const response = await fetch(`${API}${String(input).startsWith("http") ? "" : ""}${input}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  return response;
}

async function asJson<T>(response: Response): Promise<T | null> {
  if (!response.ok) return null;
  return (await response.json()) as T;
}

export { API, request, asJson };