import { useCallback, useEffect, useRef, useState } from "react"
import { ApiError, generateCode } from "@/api/generate"
import type { GenerateResponse } from "@/types/api"

export type GenerationPhase = "idle" | "loading" | "success" | "error"

export type StageKey = "efficient" | "exact" | "executable"

export const STAGE_ORDER: StageKey[] = ["executable", "exact", "efficient"]

/**
 * Delay between each stage lighting up on the process rail once the
 * backend response has arrived. The current backend responds in a single
 * round trip, so this choreographs the reveal of one response across the
 * three E3 pillars instead of dumping everything at once. Kept short
 * (under ~1s total) so it compresses gracefully for fast responses and
 * doesn't feel artificial once a slower real model is plugged in.
 */
const STAGE_REVEAL_MS = 260

interface GenerationState {
  phase: GenerationPhase
  /** Stage currently highlighted as "in progress" while loading. */
  activeStage: StageKey | null
  /** Stages that have visually completed their reveal. */
  completedStages: StageKey[]
  /** Whether the E3 score dial should start its draw-on animation. */
  scoreRevealed: boolean
  result: GenerateResponse | null
  errorMessage: string | null
}

const initialState: GenerationState = {
  phase: "idle",
  activeStage: null,
  completedStages: [],
  scoreRevealed: false,
  result: null,
  errorMessage: null,
}

export function useGeneration() {
  const [state, setState] = useState<GenerationState>(initialState)
  const timeoutsRef = useRef<ReturnType<typeof setTimeout>[]>([])
  const abortRef = useRef<AbortController | null>(null)

  const clearTimers = useCallback(() => {
    timeoutsRef.current.forEach(clearTimeout)
    timeoutsRef.current = []
  }, [])

  useEffect(() => {
    return () => {
      clearTimers()
      abortRef.current?.abort()
    }
  }, [clearTimers])

  const submit = useCallback(
    async (problem: string) => {
      clearTimers()
      abortRef.current?.abort()
      const controller = new AbortController()
      abortRef.current = controller

      setState({
        phase: "loading",
        activeStage: "executable",
        completedStages: [],
        scoreRevealed: false,
        result: null,
        errorMessage: null,
      })

      try {
        const result = await generateCode({ problem, language: "python" }, controller.signal)

        // Choreograph the reveal of the single response across the three
        // stages, then reveal the E3 score dial.
        STAGE_ORDER.forEach((stage, index) => {
          const t = setTimeout(() => {
            setState((prev) => ({
              ...prev,
              activeStage: STAGE_ORDER[index + 1] ?? null,
              completedStages: [...prev.completedStages, stage],
            }))
          }, STAGE_REVEAL_MS * (index + 1))
          timeoutsRef.current.push(t)
        })

        const finalTimeout = setTimeout(
          () => {
            setState((prev) => ({
              ...prev,
              phase: "success",
              activeStage: null,
              scoreRevealed: true,
              result,
            }))
          },
          STAGE_REVEAL_MS * (STAGE_ORDER.length + 1),
        )
        timeoutsRef.current.push(finalTimeout)
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return

        const message = err instanceof ApiError ? err.message : "Something went wrong. Please try again."
        setState({
          phase: "error",
          activeStage: null,
          completedStages: [],
          scoreRevealed: false,
          result: null,
          errorMessage: message,
        })
      }
    },
    [clearTimers],
  )

  const dismissError = useCallback(() => {
    setState((prev) => ({ ...prev, phase: "idle", errorMessage: null }))
  }, [])

  return { state, submit, dismissError }
}
