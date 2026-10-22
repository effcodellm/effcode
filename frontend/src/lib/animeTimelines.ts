import { createTimeline } from "animejs"

export interface DialArcTargets {
  efficientEl: SVGCircleElement
  exactEl: SVGCircleElement
  executableEl: SVGCircleElement
  scoreEl: HTMLElement
}

export interface DialArcValues {
  efficient: number // 0..1
  exact: number // 0..1
  executable: number // 0..1
  overall: number // 0..1
}

export interface DialArcGeometry {
  efficientCircumference: number
  exactCircumference: number
  executableCircumference: number
}

/**
 * Anime.js v4 owns exactly one job in this app: precise SVG arc drawing
 * and the composed score count-up for the E3 dial. Everything else in the
 * UI is animated with Motion.
 */
export function playScoreDialTimeline(
  targets: DialArcTargets,
  values: DialArcValues,
  geometry: DialArcGeometry,
) {
  const { efficientEl, exactEl, executableEl, scoreEl } = targets
  const { efficientCircumference, exactCircumference, executableCircumference } = geometry

  const efficientOffset = efficientCircumference * (1 - values.efficient)
  const exactOffset = exactCircumference * (1 - values.exact)
  const executableOffset = executableCircumference * (1 - values.executable)

  const counter = { value: 0 }
  const overallPercent = Math.round(values.overall * 100)

  const timeline = createTimeline({
    defaults: { ease: "outCubic" },
  })

  timeline
    .add(
      executableEl,
      { strokeDashoffset: [executableCircumference, executableOffset], duration: 820 },
      0,
    )
    .add(exactEl, { strokeDashoffset: [exactCircumference, exactOffset], duration: 820 }, 140)
    .add(
      efficientEl,
      { strokeDashoffset: [efficientCircumference, efficientOffset], duration: 820 },
      280,
    )
    .add(
      counter,
      {
        value: [0, overallPercent],
        duration: 900,
        ease: "outExpo",
        onUpdate: () => {
          scoreEl.textContent = `${Math.round(counter.value)}%`
        },
      },
      260,
    )

  return timeline
}

/** Resets the three arcs to their fully-hidden state (used before idle / on new submission). */
export function resetScoreDial(targets: DialArcTargets, geometry: DialArcGeometry) {
  targets.efficientEl.style.strokeDashoffset = `${geometry.efficientCircumference}`
  targets.exactEl.style.strokeDashoffset = `${geometry.exactCircumference}`
  targets.executableEl.style.strokeDashoffset = `${geometry.executableCircumference}`
  targets.scoreEl.textContent = "—"
}
