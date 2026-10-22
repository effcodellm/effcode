import { Sparkles } from "lucide-react"
import { Textarea } from "@/components/ui/textarea"
import { Button } from "@/components/ui/button"
import { LanguageSelect } from "@/components/composer/LanguageSelect"
import { CharCounter } from "@/components/composer/CharCounter"

const MAX_LENGTH = 5000

interface ProblemComposerProps {
  problem: string
  onProblemChange: (value: string) => void
  onSubmit: () => void
  isSubmitting: boolean
}

export function ProblemComposer({
  problem,
  onProblemChange,
  onSubmit,
  isSubmitting,
}: ProblemComposerProps) {
  const canSubmit = problem.trim().length > 0 && !isSubmitting

  return (
    <section className="rounded-e-lg border border-e-border-subtle bg-e-bg-surface p-6">
      <header className="mb-4 flex items-center gap-3">
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-e-executable text-[11px] font-bold text-e-text-primary">
          1
        </span>
        <h2 className="text-[15px] font-semibold text-e-text-primary">Problem</h2>
      </header>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-[3fr_2fr]">
        <div className="flex flex-col gap-2">
          <label htmlFor="problem-input" className="text-[12.5px] font-medium text-e-text-secondary">
            Describe the programming problem
          </label>
          <Textarea
            id="problem-input"
            value={problem}
            onChange={(e) => onProblemChange(e.target.value.slice(0, MAX_LENGTH))}
            maxLength={MAX_LENGTH}
            disabled={isSubmitting}
            placeholder="Write a program to find the longest common subsequence (LCS) of two strings."
            className="min-h-[150px]"
            onKeyDown={(e) => {
              if ((e.metaKey || e.ctrlKey) && e.key === "Enter" && canSubmit) {
                e.preventDefault()
                onSubmit()
              }
            }}
          />
          <div className="flex justify-end">
            <CharCounter count={problem.length} max={MAX_LENGTH} />
          </div>
        </div>

        <div className="flex flex-col justify-between gap-3 rounded-e-md border border-e-border-subtle bg-e-bg-elevated p-4">
          <div className="flex flex-col gap-2">
            <label className="text-[12.5px] font-medium text-e-text-secondary">Language</label>
            <LanguageSelect />
          </div>

          <div className="flex flex-col gap-2.5">
            <Button onClick={onSubmit} disabled={!canSubmit} className="w-full">
              <Sparkles className="h-4 w-4" />
              {isSubmitting ? "Generating…" : "Generate code"}
            </Button>
            <p className="text-center text-[11px] text-e-text-tertiary">⌘ / Ctrl + Enter to generate</p>
          </div>
        </div>
      </div>
    </section>
  )
}
