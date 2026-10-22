import type { SupportedLanguage } from "@/types/api"

const LABELS: Record<SupportedLanguage, string> = {
  python: "Python",
}

export function LanguageBadge({ language }: { language: SupportedLanguage }) {
  return (
    <span className="rounded-full bg-e-efficient/15 px-2.5 py-1 font-mono text-[11px] font-semibold text-e-efficient">
      {LABELS[language]}
    </span>
  )
}
