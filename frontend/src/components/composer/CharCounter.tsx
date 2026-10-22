import { cn } from "@/lib/utils"

interface CharCounterProps {
  count: number
  max: number
}

export function CharCounter({ count, max }: CharCounterProps) {
  const nearLimit = count > max * 0.9

  return (
    <span className={cn("font-mono text-[11px] tabular-nums text-e-text-tertiary", nearLimit && "text-e-warning")}>
      {count} / {max}
    </span>
  )
}
