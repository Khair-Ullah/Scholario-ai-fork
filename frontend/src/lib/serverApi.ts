const BASE = (
  process.env.BACKEND_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000"
).replace(/\/$/, "");

const CACHE_TTL_MS = 30_000;
const cache = new Map<string, { value: unknown; expires: number }>();

/**
 * Server-side fetch for public marketing data. Always returns `fallback` when the
 * API is unreachable so the landing page still builds and renders during CI or
 * when the backend is restarting. Successful responses are cached in-process for
 * 30 seconds so the landing page stays fast under repeated requests.
 */
export async function fetchPublic<T>(
  path: string,
  fallback: T,
  options: { revalidate?: number } = {},
): Promise<T> {
  const now = Date.now();
  const ttl = options.revalidate === undefined ? CACHE_TTL_MS : options.revalidate * 1000;
  const hit = cache.get(path);
  if (hit && ttl > 0 && hit.expires > now) return hit.value as T;

  try {
    const response = await fetch(`${BASE}${path}`, {
      next: { revalidate: options.revalidate ?? 60 },
      headers: { Accept: "application/json" },
    });
    if (!response.ok) return fallback;
    const data = (await response.json()) as T;
    if (ttl > 0) cache.set(path, { value: data, expires: now + ttl });
    return data;
  } catch {
    return fallback;
  }
}
