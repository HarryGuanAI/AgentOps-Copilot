const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "/api";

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

