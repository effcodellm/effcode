import * as React from "react"
import { cn } from "@/lib/utils"

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => {
    return (
      <textarea
        ref={ref}
        className={cn(
          "w-full resize-y rounded-e-md border border-e-border-subtle bg-e-bg-recessed px-4 py-3.5 text-[13.5px] leading-relaxed text-e-text-primary outline-none transition-colors placeholder:text-e-text-default focus:border-e-executable disabled:cursor-not-allowed disabled:opacity-60",
          className,
        )}
        {...props}
      />
    )
  },
)
Textarea.displayName = "Textarea"
