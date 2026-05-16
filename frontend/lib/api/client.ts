const API_BASE =
  typeof window === "undefined"
    ? (process.env.INTERNAL_API_BASE ?? "http://backend:8000/api")
    : (process.env.NEXT_PUBLIC_API_BASE ?? "/api");

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers
    }
  });

  if (!response.ok) {
    throw new Error(`API 请求失败：${response.status}`);
  }

  return response.json() as Promise<T>;
}
