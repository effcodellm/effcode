
import { useEffect, useState } from "react"
import { getHighlighter } from "@/lib/highlighter"
import type { SupportedLanguage } from "@/types/api"

const SHIKI_LANG: Record<SupportedLanguage, string> = {
  python: "python",
}

interface CodeSyntaxViewProps {
  code: string
  language: SupportedLanguage
}

export function CodeSyntaxView({ code, language }: CodeSyntaxViewProps) {
  const [html, setHtml] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    const highlightCode = () => {
      const isDark = document.documentElement.classList.contains("dark")
      const theme = isDark
        ? "github-dark-default"
        : "github-light-default"

      getHighlighter()
        .then((highlighter) => {
          if (cancelled) return

          const result = highlighter.codeToHtml(code, {
            lang: SHIKI_LANG[language] ?? "text",
            theme,
            structure: "inline",
          })

          setHtml(result)
        })
        .catch(() => {
          if (!cancelled) setHtml(null)
        })
    }

    highlightCode()

    const observer = new MutationObserver(() => {
      highlightCode()
    })

    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    })

    return () => {
      cancelled = true
      observer.disconnect()
    }
  }, [code, language])

  return (
    <div className="w-full min-w-0 max-w-full overflow-x-auto">
      <pre className="box-border w-full min-w-0 whitespace-pre px-5 py-5 font-mono text-[13px] leading-relaxed">
        {html ? (
          <code dangerouslySetInnerHTML={{ __html: html }} />
        ) : (
          <code className="text-e-text-secondary">{code}</code>
        )}
      </pre>
    </div>
  )
}
