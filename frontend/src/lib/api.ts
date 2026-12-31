export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

const cookie = (name: string) => document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`))?.[1] ?? "";

const send = (path: string, method: string, body?: unknown) =>
  fetch(`/api/v1${path}`, {
    method,
    credentials: "include",
    headers: { ...(body instanceof FormData ? {} : { "Content-Type": "application/json" }), "X-CSRF-Token": cookie("csrf_token") },
    body: body === undefined || body instanceof FormData ? body : JSON.stringify(body),
  });

let pending: Promise<Response> | null = null;

async function renew(path: string, method: string, body?: unknown): Promise<Response> {
  const attempt = async () => {
    const retry = await send(path, method, body);
    if (retry.status !== 401) return retry;
    const refreshed = await send("/auth/refresh", "POST");
    return refreshed.ok ? send(path, method, body) : retry;
  };
  if (navigator.locks) return navigator.locks.request("hrms-refresh", attempt);
  if (pending) { await pending; return send(path, method, body); }
  pending = attempt();
  try { return await pending; } finally { pending = null; }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let res = await send(path, method, body);
  if (res.status === 401 && path !== "/auth/login") res = await renew(path, method, body);
  if (!res.ok) {
    const detail = (await res.json().catch(() => null))?.detail;
    const message = Array.isArray(detail) ? detail.map((d) => d.msg).join(". ") : detail;
    throw new ApiError(res.status, message ?? "The request failed. Try again.");
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}
