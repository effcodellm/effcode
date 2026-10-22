import { createHighlighterCore, type HighlighterCore } from "shiki/core"
import { createOnigurumaEngine } from "shiki/engine/oniguruma"

/**
 * Shiki fine-grained core, scoped to exactly the language E Cube
 * supports (python) and a single theme. Using the core API with explicit
 * static imports (rather than the top-level `shiki` package's
 * `createHighlighter`, which references its full language bundle) keeps
 * the production bundle scoped to what this product actually needs
 * instead of code-splitting grammars for every language Shiki ships.
 */
let highlighterPromise: Promise<HighlighterCore> | null = null

export function getHighlighter(): Promise<HighlighterCore> {
  if (!highlighterPromise) {
    highlighterPromise = createHighlighterCore({
      themes: [import("shiki/themes/github-dark-default.mjs"),
        import("shiki/themes/github-light-default.mjs"),
      ],
      langs: [
        import("shiki/langs/python.mjs"),
      ],
      engine: createOnigurumaEngine(import("shiki/wasm")),
    })
  }
  return highlighterPromise
}
