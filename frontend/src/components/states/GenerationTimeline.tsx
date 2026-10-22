import { AnimatePresence, motion } from "motion/react"
import { STAGE_ORDER, type StageKey } from "@/state/useGeneration"

interface GenerationTimelineProps {
  activeStage: StageKey | null
  completedStages: StageKey[]
}

const STAGE_COPY: Record<StageKey, string> = {
  efficient: "Optimizing for efficiency",
  exact: "Verifying correctness",
  executable: "Confirming executability",
}

const STAGE_COLOR: Record<StageKey, string> = {
  efficient: "var(--e-stage-efficient)",
  exact: "var(--e-stage-exact)",
  executable: "var(--e-stage-executable)",
}

export function GenerationTimeline({ activeStage, completedStages }: GenerationTimelineProps) {
  const visibleStages = STAGE_ORDER.filter(
    (stage) => completedStages.includes(stage) || activeStage === stage,
  )

  return (
    <motion.div
      key="loading"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.2 }}
      className="flex min-h-[240px] flex-1 flex-col items-center justify-center gap-4 px-6"
    >
      <div className="flex flex-col gap-2.5">
        <AnimatePresence initial={false}>
          {visibleStages.map((stage) => {
            const done = completedStages.includes(stage)
            return (
              <motion.div
                key={stage}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.25, ease: "easeOut" }}
                className="flex items-center gap-2.5 font-mono text-[13px]"
              >
                <span
                  className="h-1.5 w-1.5 shrink-0 rounded-full"
                  style={{
                    backgroundColor: STAGE_COLOR[stage],
                    opacity: done ? 1 : 0.6,
                  }}
                />
                <span style={{ color: done ? "var(--e-text-primary)" : "var(--e-text-secondary)" }}>
                  {STAGE_COPY[stage]}
                  {!done && <span className="animate-pulse">…</span>}
                </span>
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </motion.div>
  )
}
