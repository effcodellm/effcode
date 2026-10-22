import { AnimatePresence, motion } from "motion/react"
import { LanguageBadge } from "@/components/code/LanguageBadge"
import { CopyButton } from "@/components/code/CopyButton"
import { CodeSyntaxView } from "@/components/code/CodeSyntaxView"
import { EmptyState } from "@/components/states/EmptyState"
import { GenerationTimeline } from "@/components/states/GenerationTimeline"
import type { GenerateResponse } from "@/types/api"
import type { GenerationPhase, StageKey } from "@/state/useGeneration"

interface CodeOutputPanelProps {
  phase: GenerationPhase
  activeStage: StageKey | null
  completedStages: StageKey[]
  result: GenerateResponse | null
}

/**
 * The stable "results surface" for the workspace. This frame — border,
 * background, header — stays mounted across every generation phase.
 * Only the content inside it crossfades (Motion AnimatePresence), so the
 * layout never jumps between idle / loading / complete.
 */
export function CodeOutputPanel({ phase, activeStage, completedStages, result }: CodeOutputPanelProps) {
  const showResult = phase === "success" && result

  return (
    <section className="flex min-h-[260px] flex-1 flex-col overflow-hidden rounded-e-lg border border-e-border-subtle bg-e-bg-elevated">
      <header className="flex items-center justify-between border-b border-e-border-subtle px-5 py-3">
        <div className="flex items-center gap-3">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-e-executable text-[11px] font-bold text-e-text-primary">
            2
          </span>
          <h2 className="text-[15px] font-semibold text-e-text-primary">Generated code</h2>
          <AnimatePresence>
            {showResult && (
              <motion.span
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.9 }}
                transition={{ duration: 0.15 }}
              >
                <LanguageBadge language={result.language} />
              </motion.span>
            )}
          </AnimatePresence>
        </div>
        <AnimatePresence>
          {showResult && (
            <motion.span
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.15 }}
            >
              <CopyButton value={result.code} />
            </motion.span>
          )}
        </AnimatePresence>
      </header>

      <div className="flex max-h-[520px] flex-1 overflow-auto bg-e-bg-recessed">
        <AnimatePresence mode="wait" initial={false}>
          {phase === "loading" && (
            <GenerationTimeline key="loading" activeStage={activeStage} completedStages={completedStages} />
          )}
          {showResult && (
            <motion.div
              key="result"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="w-full"
            >
              <CodeSyntaxView key={`${result.language}:${result.code}`} code={result.code} language={result.language} />
            </motion.div>
          )}
          {(phase === "idle" || phase === "error") && <EmptyState key="empty" />}
        </AnimatePresence>
      </div>
    </section>
  )
}
