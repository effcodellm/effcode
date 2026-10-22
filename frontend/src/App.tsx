import { useState } from "react"
import { TooltipProvider } from "@/components/ui/tooltip"
import { TopNav } from "@/components/layout/TopNav"
import { WorkspaceLayout } from "@/components/layout/WorkspaceLayout"
import { useGeneration } from "@/state/useGeneration"

function App() {
  const [problem, setProblem] = useState("")
  const generation = useGeneration()

  const handleSubmit = () => {
    if (!problem.trim() || generation.state.phase === "loading") return
    generation.submit(problem.trim())
  }

  return (
    <TooltipProvider delayDuration={150}>
      <div className="flex min-h-screen flex-col bg-e-bg-base">
        <TopNav />
        <WorkspaceLayout
          problem={problem}
          onProblemChange={setProblem}
          onSubmit={handleSubmit}
          generation={generation}
        />
      </div>
    </TooltipProvider>
  )
}

export default App
