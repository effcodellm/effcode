import { useEffect, useRef } from "react"
import type { EvaluationResult } from "@/types/api"
import { playScoreDialTimeline, resetScoreDial, type DialArcGeometry } from "@/lib/animeTimelines"

interface E3ScoreDialProps {
  evaluation: EvaluationResult | null
  revealed: boolean
  compact?: boolean
}

const SIZE = 132
const COMPACT_SIZE = 76
const CENTER = SIZE / 2
const STROKE = 7

const RADII = {
  efficient: 34,
  exact: 46,
  executable: 58,
}

function circumference(r: number) {
  return 2 * Math.PI * r
}

const GEOMETRY: DialArcGeometry = {
  efficientCircumference: circumference(RADII.efficient),
  exactCircumference: circumference(RADII.exact),
  executableCircumference: circumference(RADII.executable),
}

export function E3ScoreDial({ evaluation, revealed, compact = false }: E3ScoreDialProps) {
  const efficientRef = useRef<SVGCircleElement>(null)
  const exactRef = useRef<SVGCircleElement>(null)
  const executableRef = useRef<SVGCircleElement>(null)
  const scoreRef = useRef<HTMLSpanElement>(null)
  const displaySize = compact ? COMPACT_SIZE : SIZE

  useEffect(() => {
    if (!efficientRef.current || !exactRef.current || !executableRef.current || !scoreRef.current) return

    const targets = {
      efficientEl: efficientRef.current,
      exactEl: exactRef.current,
      executableEl: executableRef.current,
      scoreEl: scoreRef.current,
    }

    if (!revealed || !evaluation) {
      resetScoreDial(targets, GEOMETRY)
      return
    }

    const values = {
      efficient: clamp01(evaluation.efficiency.score),
      exact: clamp01(evaluation.correctness.score),
      executable: evaluation.compilation.passed ? 1 : 0,
      overall: clamp01(evaluation.overall),
    }

    const timeline = playScoreDialTimeline(targets, values, GEOMETRY)
    return () => {
      timeline.pause()
    }
  }, [revealed, evaluation])

  return (
    <div
      className={
        compact
          ? "flex shrink-0 flex-col items-center gap-1.5"
          : "flex flex-col items-center gap-4 rounded-e-lg border border-e-border-subtle bg-e-bg-elevated px-5 py-7"
      }
    >
      {!compact && (
        <span className="text-[11px] font-semibold uppercase tracking-wider text-e-text-secondary">
          E³ Score
        </span>
      )}
      <div className="relative" style={{ width: displaySize, height: displaySize }}>
        <svg width={displaySize} height={displaySize} viewBox={`0 0 ${SIZE} ${SIZE}`} className="-rotate-90">
          <circle
            cx={CENTER}
            cy={CENTER}
            r={RADII.efficient}
            fill="none"
            stroke="var(--e-border-subtle)"
            strokeWidth={STROKE}
          />
          <circle
            cx={CENTER}
            cy={CENTER}
            r={RADII.exact}
            fill="none"
            stroke="var(--e-border-subtle)"
            strokeWidth={STROKE}
          />
          <circle
            cx={CENTER}
            cy={CENTER}
            r={RADII.executable}
            fill="none"
            stroke="var(--e-border-subtle)"
            strokeWidth={STROKE}
          />

          <circle
            ref={efficientRef}
            cx={CENTER}
            cy={CENTER}
            r={RADII.efficient}
            fill="none"
            stroke="var(--e-stage-executable)"
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={GEOMETRY.efficientCircumference}
            strokeDashoffset={GEOMETRY.efficientCircumference}
          />
          <circle
            ref={exactRef}
            cx={CENTER}
            cy={CENTER}
            r={RADII.exact}
            fill="none"
            stroke="var(--e-stage-executable)"
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={GEOMETRY.exactCircumference}
            strokeDashoffset={GEOMETRY.exactCircumference}
          />
          <circle
            ref={executableRef}
            cx={CENTER}
            cy={CENTER}
            r={RADII.executable}
            fill="none"
            stroke="var(--e-stage-executable)"
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={GEOMETRY.executableCircumference}
            strokeDashoffset={GEOMETRY.executableCircumference}
          />
        </svg>

        <span
          ref={scoreRef}
          className="absolute inset-0 flex items-center justify-center font-mono text-xl font-bold tabular-nums text-e-text-primary"
        >
          —
        </span>
      </div>

      {!compact && (
        <div className="flex w-full flex-col gap-1.5 text-[11px]">
          <LegendRow color="var(--e-text-primary)" label="Executable" />
          <LegendRow color="var(--e-text-primary)" label="Exact" />
          <LegendRow color="var(--e-text-primary)" label="Efficient" />
        </div>
      )}
    </div>
  )
}

function LegendRow({ color, label }: { color: string; label: string }) {
  return (
    <div className="flex items-center gap-2 text-e-text-secondary">
      <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
      <span>{label}</span>
    </div>
  )
}

function clamp01(n: number) {
  return Math.min(1, Math.max(0, n))
}