import { Target } from "lucide-react"
import type { CorrectnessResult } from "@/types/api"

export function CorrectnessMeter({ correctness }: { correctness: CorrectnessResult }) {
  const percent = Math.round(correctness.score * 100)
  const hasTestCounts = correctness.passed != null && correctness.total != null

  return (
    <div
      className="flex flex-1 flex-col gap-3 rounded-e-md border border-e-border-subtle bg-e-bg-elevated p-4 border-l-2"
      style={{ borderLeftColor: "var(--e-stage-executable)" }}
    >
      <div className="flex items-center gap-2">
        <Target className="h-4 w-4" style={{ color: "var(--e-stage-executable)" }} />
        <span className="text-[12.5px] font-semibold text-e-text-primary">Exact</span>
      </div>
      <div className="font-mono text-2xl font-bold text-e-text-primary">{percent}%</div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-e-border-subtle">
        <div
          className="h-full rounded-full transition-[width] duration-500 ease-out"
          style={{ width: `${percent}%`, backgroundColor: "var(--e-stage-exact)" }}
        />
      </div>
      <p className="text-[11.5px] leading-snug text-e-text-secondary">
        {hasTestCounts
          ? `Passed ${correctness.passed} / ${correctness.total} test cases.`
          : "Functional correctness score."}
      </p>
    </div>
  )
}