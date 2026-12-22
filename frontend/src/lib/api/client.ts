import createClient from "openapi-fetch";
import type { paths } from "./schema";
import type { SessionFilter, SubmitRun } from "./types";

export const DEFAULT_ORIGIN = "http://127.0.0.1:8000";

export function apiOrigin(value = process.env.NEXT_PUBLIC_ALPHASCOPE_API_ORIGIN || DEFAULT_ORIGIN) {
  const origin = new URL(value);
  if (
    origin.protocol !== "http:" ||
    !["127.0.0.1", "localhost", "[::1]"].includes(origin.hostname) ||
    origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash
  ) {
    throw new Error("The API origin must be a loopback HTTP origin.");
  }
  return origin.origin;
}

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export function serverError(status: number, body: unknown): ApiError {
  if (body && typeof body === "object" && "error" in body) {
    const error = body.error;
    if (error && typeof error === "object" && "code" in error && "message" in error &&
        typeof error.code === "string" && typeof error.message === "string") {
      return new ApiError(status, error.code, error.message);
    }
  }
  return new ApiError(status, "http_error", "The local API could not complete this request.");
}

export function messageFor(error: unknown) {
  return error instanceof ApiError ? error.message : "The local API could not complete this request.";
}

async function localFetch(input: RequestInfo | URL, options?: RequestInit) {
  try {
    return await fetch(input, {
      ...options, credentials: "omit", redirect: "error", cache: "no-store",
      signal: AbortSignal.any([
        ...(options?.signal ? [options.signal] : input instanceof Request ? [input.signal] : []),
        AbortSignal.timeout(15_000),
      ]),
    });
  } catch (error) {
    if (options?.signal?.aborted || (input instanceof Request && input.signal.aborted)) throw error;
    throw new ApiError(0, "network_error", "Could not reach the local API. Check that FastAPI is running.");
  }
}

function client() {
  return createClient<paths>({ baseUrl: apiOrigin(), fetch: localFetch });
}

async function data<T>(request: Promise<{ response: Response; data?: T; error?: unknown }>): Promise<T> {
  let result;
  try {
    result = await request;
  } catch (error) {
    if (error instanceof SyntaxError) throw new ApiError(502, "invalid_response", "The local API returned an invalid response.");
    throw error;
  }
  if (!result.response.ok) throw serverError(result.response.status, result.error);
  if (result.data === undefined) throw new ApiError(502, "invalid_response", "The local API returned an empty response.");
  return result.data;
}

export const api = {
  health: (signal?: AbortSignal) => data(client().GET("/api/health", { signal })),
  system: (signal?: AbortSignal) => data(client().GET("/api/system/status", { signal })),
  overview: (signal?: AbortSignal) => data(client().GET("/api/overview", { signal })),
  sessions: (filter: SessionFilter, limit: number, offset: number, signal?: AbortSignal) =>
    data(client().GET("/api/sessions", { params: { query: { filter, limit, offset } }, signal })),
  create: (title: string) => data(client().POST("/api/sessions", { body: { title } })),
  session: (id: string, limit: number, offset: number, signal?: AbortSignal) =>
    data(client().GET("/api/sessions/{session_id}", { params: { path: { session_id: id }, query: { limit, offset } }, signal })),
  rename: (id: string, title: string) =>
    data(client().PATCH("/api/sessions/{session_id}", { params: { path: { session_id: id } }, body: { title } })),
  submit: (id: string, body: SubmitRun) =>
    data(client().POST("/api/sessions/{session_id}/runs", { params: { path: { session_id: id } }, body })),
  run: (id: string, signal?: AbortSignal) =>
    data(client().GET("/api/runs/{run_id}", { params: { path: { run_id: id } }, signal })),
  cancel: (id: string) => data(client().POST("/api/runs/{run_id}/cancel", { params: { path: { run_id: id } } })),
  read: (id: string) => data(client().POST("/api/runs/{run_id}/read", { params: { path: { run_id: id } } })),
  dismiss: (id: string) =>
    data(client().POST("/api/runs/{run_id}/clarification/dismiss", { params: { path: { run_id: id } } })),
  async report(id: string, format: "md" | "json"): Promise<Blob> {
    const result = await client().GET("/api/runs/{run_id}/report", {
      params: { path: { run_id: id }, query: { format } }, parseAs: "blob",
    });
    if (!result.response.ok) throw serverError(result.response.status, result.error);
    if (!result.data) throw new ApiError(502, "invalid_response", "The local API returned an empty report response.");
    return result.data;
  },
};

export async function errorFromResponse(response: Response) {
  return serverError(response.status, await response.json().catch(() => null));
}

export async function downloadReport(id: string, format: "md" | "json") {
  if (!/^[a-f0-9]{32}$/.test(id)) throw new ApiError(422, "invalid_id", "Invalid research run.");
  const blob = await api.report(id, format);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "alphascope-" + id + "." + format;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
