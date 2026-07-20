/** URL base del backend.
 * Lee NEXT_PUBLIC_API_URL (variable de Railway/producción) o usa localhost como fallback. */
function resolveApiBase(): string {
  const raw =
    (typeof process !== "undefined" && process.env?.NEXT_PUBLIC_API_URL) ||
    "http://localhost:8000";
  try {
    const url = new URL(raw);
    if (!["http:", "https:"].includes(url.protocol)) {
      console.warn("API_BASE protocolo inválido:", raw);
      return "http://localhost:8000";
    }
    return url.origin.replace(/\/$/, "");
  } catch {
    console.warn("API_BASE inválida:", raw);
    return "http://localhost:8000";
  }
}

export const API_BASE = resolveApiBase();

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let message = `Error ${res.status}`;
    try {
      const errorBody = await res.json();
      message = errorBody.message || errorBody.error || message;
    } catch {
      // ignore
    }
    throw new ApiError(message, res.status);
  }
  return res.json();
}

export interface SendMessageResponse {
  response: string;
  timestamp?: string;
}

export async function sendMessage(text: string): Promise<SendMessageResponse> {
  return request<SendMessageResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message: text }),
  });
}
