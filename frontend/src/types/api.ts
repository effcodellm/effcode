/**
 * Types mirroring the existing FastAPI backend contract exactly.
 * Source of truth: backend/main.py — do not diverge from this shape.
 */

/**
 * The DC-GRPO adapter was trained on Python only, so this is intentionally
 * a single-member union rather than a plain string — it keeps every
 * consumer type-checked against "python" without reintroducing a language
 * choice.
 */
export type SupportedLanguage = "python"

export interface GenerateRequest {
  problem: string
  language: SupportedLanguage
}

export interface CompilationResult {
  passed: boolean
}

export interface CorrectnessResult {
  score: number
  /** Optional — not always present in the response, render defensively. */
  passed?: number
  /** Optional — not always present in the response, render defensively. */
  total?: number
}

export interface EfficiencyResult {
  /** Scaled runtime score used internally for the E³ score calculation. */
  score: number
  /** Average execution time across test cases, in milliseconds. */
  runtime_ms?: number | null
}

export interface EvaluationResult {
  compilation: CompilationResult
  correctness: CorrectnessResult
  efficiency: EfficiencyResult
  overall: number
}

export interface GenerateResponse {
  success: boolean
  code: string
  language: SupportedLanguage
  evaluation: EvaluationResult
}

/** Shape of FastAPI's default error body, e.g. { "detail": "..." } */
export interface ApiErrorBody {
  detail?: string
}
