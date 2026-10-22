import { motion } from "motion/react"
import { Cuboid } from "lucide-react"

export function EmptyState() {
  return (
    <motion.div
      key="empty"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.2 }}
      className="relative flex min-h-[240px] flex-1 flex-col items-center justify-center overflow-hidden px-6 text-center"
    >
      <img
        src="/assets/empty-state-bg.svg"
        alt=""
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-70"
      />
      <div className="relative flex flex-col items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-full border border-e-border-strong bg-e-bg-surface">
          <Cuboid className="h-5 w-5 text-e-text-secondary" />
        </div>
        <h3 className="text-[15px] font-semibold text-e-text-primary">Describe a problem to begin</h3>
        <p className="max-w-sm text-[13px] leading-relaxed text-e-text-secondary">
          E Cube generates code and evaluates it against the E³ pillars — Executable, Exact, Efficient.
        </p>
      </div>
    </motion.div>
  )
}
