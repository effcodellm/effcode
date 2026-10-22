import { AnimatePresence } from "motion/react"
import { ProblemComposer } from "@/components/composer/ProblemComposer"
import { CodeOutputPanel } from "@/components/code/CodeOutputPanel"
import { EvaluationPanel } from "@/components/evaluation/EvaluationPanel"
import { ErrorBanner } from "@/components/states/ErrorBanner"
import { ProcessRail } from "@/components/rail/ProcessRail"
import { useMediaQuery } from "@/lib/useMediaQuery"
import type { useGeneration } from "@/state/useGeneration"

interface WorkspaceLayoutProps {
  problem: string
  onProblemChange: (value: string) => void
  onSubmit: () => void
  generation: ReturnType<typeof useGeneration>
}

export function WorkspaceLayout({
  problem,
  onProblemChange,
  onSubmit,
  generation,
}: WorkspaceLayoutProps) {
  const { state, dismissError } = generation
  const { phase, activeStage, completedStages, result, errorMessage, scoreRevealed } = state
  const isDesktop = useMediaQuery("(min-width: 1024px)")

  const rail = (
    <ProcessRail
      phase={phase}
      activeStage={activeStage}
      completedStages={completedStages}
      evaluation={result?.evaluation ?? null}
      scoreRevealed={scoreRevealed}
      orientation={isDesktop ? "vertical" : "horizontal"}
    />
  )

  return (
    <div className="mx-auto flex w-full max-w-[1400px] flex-col gap-5 px-6 py-6 md:px-8">
      {/* Mobile / narrow: single rail instance, horizontal orientation */}
      {!isDesktop && rail}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[4fr_1fr]">
        {/* Main workspace ~80% */}
        <main className="flex flex-col gap-5">
          <AnimatePresence>
            {phase === "error" && errorMessage && (
              <ErrorBanner message={errorMessage} onDismiss={dismissError} />
            )}
          </AnimatePresence>

          <ProblemComposer
            problem={problem}
            onProblemChange={onProblemChange}
            onSubmit={onSubmit}
            isSubmitting={phase === "loading"}
          />

          <CodeOutputPanel
            phase={phase}
            activeStage={activeStage}
            completedStages={completedStages}
            result={result}
          />

          <AnimatePresence>
            {phase === "success" && result && <EvaluationPanel evaluation={result.evaluation} />}
          </AnimatePresence>
        </main>

        {/* E3 process rail ~20%, desktop only: same single instance, vertical orientation */}
        {isDesktop && <div>{rail}</div>}
      </div>
    </div>
  )
}
