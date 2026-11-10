export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(
  /\/$/,
  "",
);

async function request<T>(
  path: string,
  options: RequestInit = {},
  params?: Record<string, string | number | boolean | undefined | null>,
): Promise<T> {
  const url = new URL(path.startsWith("/") ? path : `/${path}`, `${API_BASE_URL}/`);

  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        url.searchParams.set(key, String(value));
      }
    });
  }

  try {
    const response = await fetch(url.toString(), {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.headers ?? {}),
      },
    });

    const contentType = response.headers.get("content-type") ?? "";
    const data = contentType.includes("application/json") ? await response.json() : await response.text();

    if (!response.ok) {
      const detail =
        typeof data === "object" && data && "detail" in data ? (data as { detail?: unknown }).detail : undefined;
      const message = typeof detail === "string" ? detail : `API request failed with status ${response.status}.`;
      throw new Error(message);
    }

    return data as T;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        `Cannot reach the FacilityOps API at ${API_BASE_URL}. Check that the FastAPI server is running and CORS is enabled.`,
      );
    }
    throw error;
  }
}

export type QueryParams = {
  skip?: number;
  limit?: number;
  start_date?: string;
  end_date?: string;
};

export const api = {
  health: () => request<{ status: string }>("/api/health"),
  summary: () => request<unknown>("/api/dashboard/summary"),
  readings: (params: QueryParams) => request<unknown>("/api/energy/readings", {}, params),
  anomalies: (params: QueryParams) => request<unknown>("/api/energy/anomalies", {}, params),
  events: (params: Pick<QueryParams, "skip" | "limit">) =>
    request<unknown>("/api/energy/events", {}, params),
};

export function apiErrorMessage(error: unknown) {
  if (error instanceof TypeError) {
    return `Cannot reach the FacilityOps API at ${API_BASE_URL}. Check that the FastAPI server is running and CORS is enabled.`;
  }
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}
