import { RailStage, type RailStageStatus } from "@/components/rail/RailStage"
import { E3ScoreDial } from "@/components/rail/E3ScoreDial"
import { STAGE_ORDER, type GenerationPhase, type StageKey } from "@/state/useGeneration"
import type { EvaluationResult } from "@/types/api"
import { cn } from "@/lib/utils"

interface ProcessRailProps {
  phase: GenerationPhase
  activeStage: StageKey | null
  completedStages: StageKey[]
  evaluation: EvaluationResult | null
  scoreRevealed: boolean
  orientation: "vertical" | "horizontal"
}

const STAGE_DETAIL: Record<StageKey, string> = {
  efficient: "Runtime & resource use",
  exact: "Functional correctness",
  executable: "Compiles and runs",
}

export function ProcessRail({
  phase,
  activeStage,
  completedStages,
  evaluation,
  scoreRevealed,
  orientation,
}: ProcessRailProps) {
  const statusFor = (stage: StageKey): RailStageStatus => {
    if (completedStages.includes(stage)) return "done"
    if (activeStage === stage) return "active"
    return "pending"
  }

  return (
    <aside
      className={cn(
        "flex gap-6 rounded-e-lg border border-e-border-subtle bg-e-bg-surface p-6",
        orientation === "vertical" ? "sticky top-16 h-fit w-full flex-col" : "w-full flex-row items-center justify-between overflow-x-auto",
      )}
      aria-label="Executable, Exact, Efficient process status"
    >
      <div
        className={cn(
          orientation === "vertical" ? "flex flex-col gap-6" : "flex flex-1 items-center justify-between gap-4",
        )}
      >
        {STAGE_ORDER.map((stage) => (
          <RailStage
            key={stage}
            stage={stage}
            status={phase === "idle" ? "pending" : statusFor(stage)}
            detail={STAGE_DETAIL[stage]}
            orientation={orientation}
          />
        ))}
      </div>

      {orientation === "vertical" && <div className="h-px w-full bg-e-border-subtle" />}

      <E3ScoreDial evaluation={evaluation} revealed={scoreRevealed} compact={orientation === "horizontal"} />
    </aside>
  )
}
