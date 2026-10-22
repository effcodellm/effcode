import { motion } from "motion/react"
import { CompilationBadge } from "@/components/evaluation/CompilationBadge"
import { CorrectnessMeter } from "@/components/evaluation/CorrectnessMeter"
import { EfficiencyMeter } from "@/components/evaluation/EfficiencyMeter"
import type { EvaluationResult } from "@/types/api"

export function EvaluationPanel({ evaluation }: { evaluation: EvaluationResult }) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.35, ease: "easeOut", delay: 0.08 }}
      className="rounded-e-lg border border-e-border-subtle bg-e-bg-surface p-6"
    >
      <header className="mb-4 flex items-center gap-3">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-e-executable text-[11px] font-bold text-e-text-primary">
          3
        </span>
        <h2 className="text-[15px] font-semibold text-e-text-primary">Evaluation</h2>
        <span className="text-[12px] text-e-text-tertiary">Full E³ Score in the process rail →</span>
      </header>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <CompilationBadge compilation={evaluation.compilation} />
        <CorrectnessMeter correctness={evaluation.correctness} />
        <EfficiencyMeter efficiency={evaluation.efficiency} />
      </div>
    </motion.section>
  )
}
