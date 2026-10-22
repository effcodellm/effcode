import { motion } from "motion/react"
import { Check } from "lucide-react"
import { cn } from "@/lib/utils"
import type { StageKey } from "@/state/useGeneration"

export type RailStageStatus = "pending" | "active" | "done"

interface RailStageProps {
  stage: StageKey
  status: RailStageStatus
  detail: string
  orientation?: "vertical" | "horizontal"
}

const STAGE_META: Record<StageKey, { label: string; color: string }> = {
  efficient: { label: "Efficient", color: "var(--e-stage-executable)" },
  exact: { label: "Exact", color: "var(--e-stage-executable)" },
  executable: { label: "Executable", color: "var(--e-stage-executable)" },
}

export function RailStage({ stage, status, detail, orientation = "vertical" }: RailStageProps) {
  const { label, color } = STAGE_META[stage]

  return (
    <div
      className={cn(
        "flex gap-3",
        orientation === "vertical" ? "flex-row items-start" : "flex-col items-center text-center",
      )}
    >
      <div
        className="relative flex h-7 w-7 shrink-0 items-center justify-center rounded-full border transition-colors duration-300"
        style={{
          borderColor: status === "pending" ? "var(--e-border-subtle)" : color,
          backgroundColor:
            status === "pending" ? "transparent" : `color-mix(in srgb, ${color} 16%, transparent)`,
        }}
      >
        {status === "done" ? (
          <Check className="h-3.5 w-3.5" style={{ color }} />
        ) : (
          <motion.span
            className="h-2 w-2 rounded-full"
            style={{ backgroundColor: status === "pending" ? "var(--e-border-strong)" : color }}
            animate={status === "active" ? { opacity: [0.4, 1, 0.4] } : { opacity: 1 }}
            transition={status === "active" ? { duration: 1.1, repeat: Infinity, ease: "easeInOut" } : undefined}
          />
        )}
      </div>
      <div className={cn("flex flex-col", orientation === "horizontal" && "items-center")}>
        <span
          className="text-[13px] font-semibold transition-colors duration-300"
          style={{ color: status === "pending" ? "var(--e-text-tertiary)" : "var(--e-text-primary)" }}
        >
          {label}
        </span>
        {orientation === "vertical" && (
          <span className="text-[11px] text-e-text-tertiary">{detail}</span>
        )}
      </div>
    </div>
  )
}