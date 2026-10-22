import { CheckCircle2, XCircle } from "lucide-react"
import type { CompilationResult } from "@/types/api"

export function CompilationBadge({ compilation }: { compilation: CompilationResult }) {
  const passed = compilation.passed
  const accentColor = passed ? "var(--e-stage-executable)" : "var(--e-danger)"

  return (
    <div
      className="flex flex-1 flex-col gap-3 rounded-e-md border border-e-border-subtle bg-e-bg-elevated p-4 border-l-2"
      style={{ borderLeftColor: accentColor }}
    >
      <div className="flex items-center gap-2" style={{ color: accentColor }}>
        {passed ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
        <span className="text-[12.5px] font-semibold text-e-text-primary">Executable</span>
      </div>
      <div className="font-mono text-2xl font-bold text-e-text-primary">{passed ? "PASS" : "FAIL"}</div>
      <p className="text-[11.5px] leading-snug text-e-text-secondary">
        {passed ? "Code compiles and runs successfully." : "Code failed to compile or run."}
      </p>
    </div>
  )
}