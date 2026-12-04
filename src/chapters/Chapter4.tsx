import { MathText } from '../components/MathText'
import { useState } from 'react'
import { ScatterPlot2D } from '../components/ScatterPlot2D'
import { ScatterPlot3D } from '../components/ScatterPlot3D'
import { shiftedConcentricDataset } from '../data/datasets'
import { classificationSummary, featurePlaneScore, type FeaturePlane } from '../math/featureClassifier'
import { featureTransforms, sampleFeatureSurface, transformPoints } from '../math/featureTransforms'
import { tiltedIntersection } from '../math/tiltedIntersection'
import { XorChallenge } from './XorChallenge'

const radius = 4
const bounds = { minX: -radius, maxX: radius, minY: -radius, maxY: radius }
const radialHeight = featureTransforms.radial.height
const points = transformPoints(shiftedConcentricDataset, radialHeight)
const initialPlane: FeaturePlane = { a: 0, b: 0, c: 1 }
const cameraTargetHeight = (initialPlane.c + Math.max(...points.map(point => point.z))) / 2
const maxTiltX1 = 2.4
const maxTiltX2 = 1.8
const minimumIntercept = -3
const maximumIntercept = 5
const maximumPlaneHeight = maximumIntercept + radius * (maxTiltX1 + maxTiltX2)
const minimumPlaneHeight = minimumIntercept - 0.1

// The farthest intersection point is at most the maximum center offset plus
// the maximum circle radius. Include the observations and leave rim clearance.
const maximumCenterOffset = Math.hypot(maxTiltX1, maxTiltX2) / 2
const surfaceRadius = Math.max(
  maximumCenterOffset + Math.sqrt(maximumIntercept + maximumCenterOffset ** 2),
  ...points.map(point => Math.hypot(point.x1, point.x2)),
) + 0.1
const squareSurface = sampleFeatureSurface(radialHeight, surfaceRadius, 64)
const surface = {
  ...squareSurface,
  maxZ: radialHeight(surfaceRadius, 0),
  // Map the square parameter grid onto a disk. Evaluate the original feature
  // at each mapped input so only the visible domain changes.
  vertices: squareSurface.vertices.map(({ x1, x2 }) => {
    const u = x1 * Math.sqrt(1 - (x2 / surfaceRadius) ** 2 / 2)
    const v = x2 * Math.sqrt(1 - (x1 / surfaceRadius) ** 2 / 2)
    return { x1: u, x2: v, z: radialHeight(u, v) }
  }),
}

export function Chapter4() {
  return <section id="chapter-4" aria-label="Chapter 4 — Apply Your Understanding">
    <p className="eyebrow">Chapter 4 — Apply Your Understanding</p>
    <TiltChallenge />
    <p>When the projected boundary is a circle, tilting the plane shifts its center. The next challenge asks you to choose a feature that fits a different pattern.</p>
    <XorChallenge />
    <p className="chapter-handoff">Different patterns require different transformations. But can feature lifting solve every classification problem?</p>
  </section>
}

function TiltChallenge() {
  const [plane, setPlane] = useState<FeaturePlane>(initialPlane)
  const { center, radius: boundaryRadius, radiusSquared, points: intersection } = tiltedIntersection(plane)
  const { correct, total, accuracy } = classificationSummary(points, point => featurePlaneScore(point, plane))

  return <section aria-labelledby="tilt-heading">
    <h2 id="tilt-heading">Exercise 1 — The Tilt Challenge</h2>
    <p>In the previous example, adjusting the plane's height was enough to separate the classes. But what happens when the data is shifted away from the origin?</p>
    <p>When the plane cuts the surface in a circle, changing its height changes the radius while the center stays put. To shift the center, we can tilt the plane.</p>
    <div className="plot-workspace">
      <fieldset className="tilt-toolbar plot-controls">
        <legend>Plane controls</legend>
        <div className="tilt-toolbar-row">
          <div>
            <label htmlFor="tilt-intercept">Plane height, <MathText tex={String.raw`c = ${plane.c.toFixed(2)}`} /></label>
            <input id="tilt-intercept" aria-label="Plane height c" type="range" min={minimumIntercept} max={maximumIntercept} step={0.05} value={plane.c}
              onChange={event => setPlane({ ...plane, c: event.target.valueAsNumber })} />
          </div>
          <div>
            <label htmlFor="tilt-x1">Tilt along <MathText tex="x_1" />, <MathText tex={String.raw`a = ${plane.a.toFixed(2)}`} /></label>
            <input id="tilt-x1" aria-label="Tilt along x₁, a" type="range" min={-maxTiltX1} max={maxTiltX1} step={0.05} value={plane.a}
              onChange={event => setPlane({ ...plane, a: event.target.valueAsNumber })} />
          </div>
          <div>
            <label htmlFor="tilt-x2">Tilt along <MathText tex="x_2" />, <MathText tex={String.raw`b = ${plane.b.toFixed(2)}`} /></label>
            <input id="tilt-x2" aria-label="Tilt along x₂, b" type="range" min={-maxTiltX2} max={maxTiltX2} step={0.05} value={plane.b}
              onChange={event => setPlane({ ...plane, b: event.target.valueAsNumber })} />
          </div>
          <p className="tilt-toolbar-score" aria-live="polite" aria-atomic="true">Classification accuracy <strong>{(100 * accuracy).toFixed(1)}%</strong>
            <span>{correct} of {total} correctly classified</span>
          </p>
        </div>
      </fieldset>
      <div className="dataset-views">
        <section>
          <h3>Shifted dataset in 2D</h3>
          <ScatterPlot2D points={shiftedConcentricDataset} bounds={bounds} circularCenter={center}
            circularRadius={boundaryRadius ?? undefined} />
        </section>
        <section>
          <h3>Lifted dataset and separating plane</h3>
          <ScatterPlot3D points={points} surface={surface} radius={radius} tiltedPlane={plane}
            minimumPlaneHeight={minimumPlaneHeight} maximumPlaneHeight={maximumPlaneHeight}
            intersection={intersection} focusTilt cameraTargetHeight={cameraTargetHeight} />
        </section>
      </div>
    </div>
    <div className="tilt-plane-notes">
      <p>Plane <MathText tex="z = a\cdot x_1 + b\cdot x_2 + c" />, with <MathText tex={String.raw`(a, b, c) = \left(${plane.a.toFixed(2)}, ${plane.b.toFixed(2)}, ${plane.c.toFixed(2)}\right)`} />.</p>
      <p>Projected boundary <MathText tex={String.raw`\left(x_1-\frac{a}{2}\right)^2+\left(x_2-\frac{b}{2}\right)^2=c+\frac{a^2+b^2}{4}=${radiusSquared.toFixed(3)}`} display accent />.</p>
      {boundaryRadius === null
        ? <p>The plane has no real intersection with the paraboloid at these settings.</p>
        : <p>Boundary center <MathText tex={String.raw`(${center.x.toFixed(3)}, ${center.y.toFixed(3)})`} />, radius <MathText tex={String.raw`${boundaryRadius.toFixed(3)}`} />.
          {boundaryRadius === 0 && ' The intersection is a single point.'}</p>}
      <h3>How Does the Tilted Plane Classify Points?</h3>
      <MathText tex="f(x) = \left(x_1^2 + x_2^2\right) - \left(ax_1 + bx_2 + c\right)" display />
      <p className="math-caption">Point height <MathText tex="(x_1^2 + x_2^2)" /> − Plane height <MathText tex="(ax_1 + bx_2 + c)" /></p>
      <ul>
        <li><MathText tex="f(x) \ge 0" /> → Class 1 (outer), at or above the plane</li>
        <li><MathText tex="f(x) < 0" /> → Class 0 (inner), below the plane</li>
        <li><MathText tex="f(x) = 0" /> → decision boundary</li>
      </ul>
    </div>
  </section>
}
