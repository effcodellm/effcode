import type { ApiErrorBody, GenerateRequest, GenerateResponse } from "@/types/api"

/**
 * Base URL is environment-driven so the same build works against a local
 * dev backend and a deployed one, without code changes.
 * Falls back to the FastAPI default dev address.
 */
const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"
const GENERATE_ENDPOINT = `${API_BASE}/api/generate`

export class ApiError extends Error {
  status?: number
  constructor(message: string, status?: number) {
    super(message)
    this.name = "ApiError"
    this.status = status
  }
}

/**
 * Calls the existing backend's single POST /api/generate endpoint.
 * The request/response shapes and validation rules are owned by the
 * backend — this wrapper does not add or infer any fields.
 */
export async function generateCode(request: GenerateRequest, signal?: AbortSignal): Promise<GenerateResponse> {
  let response: Response

  try {
    response = await fetch(GENERATE_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal,
    })
  } catch {
    throw new ApiError("Unable to reach the E Cube backend. Make sure the FastAPI server is running.")
  }

  if (!response.ok) {
    const errorBody: ApiErrorBody = await response.json().catch(() => ({}))
    throw new ApiError(errorBody.detail || "The request failed.", response.status)
  }

  return response.json() as Promise<GenerateResponse>
}
