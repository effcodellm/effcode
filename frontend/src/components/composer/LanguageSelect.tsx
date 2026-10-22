/**
 * The DC-GRPO adapter is trained on Python only, so there is no longer a
 * language choice to make here. This keeps the same slot in the layout
 * that the old dropdown occupied, styled to match, but as a static,
 * non-interactive indicator.
 */
export function LanguageSelect() {
  return (
    <div
      aria-label="Language"
      className="flex h-11 w-full items-center rounded-e-md border border-e-border-subtle bg-e-bg-recessed px-3.5 text-sm text-e-text-primary"
    >
      Python
    </div>
  )
}
