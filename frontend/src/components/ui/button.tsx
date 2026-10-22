import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "@/lib/utils"

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-e-md text-sm font-semibold transition-[filter,background-color,border-color,color] duration-150 disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
  {
    variants: {
      variant: {
        primary:
          "text-e-text-primary bg-e-executable hover:brightness-110 active:translate-y-px",
        secondary:
          "bg-e-bg-elevated text-e-text-primary border border-e-border-subtle hover:border-e-border-strong",
        ghost:
          "bg-transparent text-e-text-secondary hover:text-e-text-primary hover:bg-e-text-primary/[0.06]",
      },
      size: {
        default: "h-11 px-5",
        sm: "h-8 px-3 text-xs",
        icon: "h-8 w-8",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "default",
    },
  },
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => {
    return <button ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />
  },
)
Button.displayName = "Button"
