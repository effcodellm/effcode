import { Cuboid, Moon, Sun } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useTheme } from "@/state/useTheme"

export function TopNav() {
  const { theme, toggleTheme } = useTheme()

  return (
    <header className="flex items-center justify-between border-b border-e-border-subtle px-6 py-4 md:px-8">
      <div className="flex items-center gap-3">
        <div className="flex h-7 w-7 items-center justify-center rounded-e-sm bg-e-executable">
          <Cuboid className="h-4 w-4 text-e-text-primary" strokeWidth={2.2} />
        </div>
        <div className="flex items-baseline gap-2.5">
          <span className="text-[22px] font-bold tracking-tight text-e-text-primary">
            E<sup className="text-[16px] font-bold text-e-executable">3</sup>
          </span>
          <span className="hidden text-[12px] text-e-text-tertiary sm:inline">
            Executable · Exact · Efficient
          </span>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleTheme}
          aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
          title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>

        <div className="flex items-center gap-2 rounded-full border border-e-border-subtle bg-e-bg-surface px-3 py-1.5 text-[11.5px] text-e-text-tertiary">
          <span
            className="h-1.5 w-1.5 rounded-full bg-e-executable"
            style={{ boxShadow: "0 0 4px color-mix(in srgb, #ec5b38 45%, transparent)" }}
          />
          <span className="hidden sm:inline"></span>
          <span className="font-mono">DeepSeek-Coder 1.3B Instruct - LoRA · DC-GRPO</span>
        </div>
      </div>
    </header>
  )
}