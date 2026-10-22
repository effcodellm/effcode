import { Gauge } from "lucide-react"
import type { EfficiencyResult } from "@/types/api"

export function EfficiencyMeter({ efficiency }: { efficiency: EfficiencyResult }) {
  const runtime = efficiency.runtime_ms

  return (
    <div
      className="flex flex-1 flex-col gap-3 rounded-e-md border border-e-border-subtle bg-e-bg-elevated p-4 border-l-2"
      style={{ borderLeftColor: "var(--e-stage-executable)" }}
    >
      <div className="flex items-center gap-2">
        <Gauge className="h-4 w-4" style={{ color: "var(--e-stage-executable)" }} />
        <span className="text-[12.5px] font-semibold text-e-text-primary">
          Efficiency (Average Runtime)
        </span>
      </div>
      <div className="font-mono text-2xl font-bold text-e-text-primary">
        {runtime == null ? "—" : `${runtime.toFixed(2)} ms`}
      </div>
      <p className="text-[11.5px] leading-snug text-e-text-secondary">
        Average execution time across test cases.
      </p>
    </div>
  )
}
