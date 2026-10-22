import { motion } from "motion/react"
import { AlertTriangle, X } from "lucide-react"

interface ErrorBannerProps {
  message: string
  onDismiss: () => void
}

export function ErrorBanner({ message, onDismiss }: ErrorBannerProps) {
  return (
    <motion.div
      initial={{ opacity: 0, height: 0, marginBottom: 0 }}
      animate={{ opacity: 1, height: "auto", marginBottom: 20 }}
      exit={{ opacity: 0, height: 0, marginBottom: 0 }}
      transition={{ duration: 0.2, ease: "easeOut" }}
      className="flex items-start gap-3 overflow-hidden rounded-e-md border border-e-danger/40 bg-e-danger/10 px-4 py-3"
      role="alert"
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-e-danger" />
      <p className="flex-1 text-[13px] leading-snug text-e-danger">{message}</p>
      <button
        onClick={onDismiss}
        aria-label="Dismiss error"
        className="shrink-0 cursor-pointer text-e-danger/70 transition-colors hover:text-e-danger"
      >
        <X className="h-4 w-4" />
      </button>
    </motion.div>
  )
}
