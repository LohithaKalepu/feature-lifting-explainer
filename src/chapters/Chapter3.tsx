import { MathText } from '../components/MathText'
import { useState } from 'react'
import { ScatterPlot2D } from '../components/ScatterPlot2D'
import { ScatterPlot3D } from '../components/ScatterPlot3D'
import { concentricDataset } from '../data/datasets'
import { classificationSummary, horizontalPlaneScore } from '../math/featureClassifier'
import { featureTransforms, sampleFeatureSurface, transformPoints } from '../math/featureTransforms'
import { radialIntersectionAtHeight } from '../math/radialIntersection'
import { LinearityComparison } from './LinearityComparison'
import { WaterLevelAnalogy } from './WaterLevelAnalogy'

const radius = 3
const minimumHeight = -0.5
const radialHeight = featureTransforms.radial.height
const points = transformPoints(concentricDataset, radialHeight)
const surface = sampleFeatureSurface(radialHeight, radius)
const classifierSurface = {
  ...surface,
  maxZ: radialHeight(radius, 0),
  // Remap the square sample grid onto a disk and evaluate the same feature
  // there. Radius 3 covers the data and the largest intersection, √7.
  vertices: surface.vertices.map(({ x1, x2 }) => {
    const u = x1 * Math.sqrt(1 - (x2 / radius) ** 2 / 2)
    const v = x2 * Math.sqrt(1 - (x1 / radius) ** 2 / 2)
    return { x1: u, x2: v, z: radialHeight(u, v) }
  }),
}

export function Chapter3() {
  const [height, setHeight] = useState(0.4)
  const intersection = radialIntersectionAtHeight(height)
  const { radius: boundaryRadius } = intersection
  const { accuracy, correct, total } = classificationSummary(points, point => horizontalPlaneScore(point, height))

  return <section id="chapter-3" aria-labelledby="linear-model-heading">
    <p className="eyebrow">Chapter 3 — The Linear Model</p>
    <h2 id="linear-model-heading">We lifted our data into a new feature space. But how can a linear classifier use it?</h2>
    <p>In Chapter 2, we saw that the transformation <MathText tex="z = x_1^2 + x_2^2" /> lifts points farther from the origin higher than those near the center. Now we can place a flat plane between the two classes.</p>
    <div className="plot-workspace">
      <fieldset className="lifting-controls plot-controls">
        <legend>Separating plane</legend>
        <div className="plot-control-row">
          <div className="plot-control-slider">
            <label htmlFor="plane-height">Plane height <strong><MathText tex={String.raw`c = ${height.toFixed(2)}`} /></strong></label>
            <input id="plane-height" type="range" min={minimumHeight} max={7} step={0.01} value={height}
              onChange={event => setHeight(event.target.valueAsNumber)} />
          </div>
          <p aria-live="polite">Classification accuracy <strong>{(accuracy * 100).toFixed(1)}%</strong>
            {' '}({correct} of {total} correctly classified)</p>
        </div>
      </fieldset>
      <div className="dataset-views chapter-three-comparison">
        <section>
          <h3>Original 2D dataset</h3>
          <ScatterPlot2D points={concentricDataset} circularRadius={boundaryRadius ?? undefined} />
        </section>
        <section>
          <h3>Lifted dataset and separating plane</h3>
          <ScatterPlot3D points={points} surface={classifierSurface} radius={radius} planeHeight={height}
            minimumPlaneHeight={minimumHeight} intersection={intersection.points} focusClassifier />
        </section>
      </div>
    </div>
    <p>Adjust the plane height and watch how the classification accuracy changes.</p>
    <section className="explanation" aria-labelledby="intersection-heading">
      <h3 id="intersection-heading">How Does a Flat Plane Create a Circle?</h3>
      <p>The separating plane is flat. So why does the decision boundary look curved in the original 2D space?</p>
      <p>Above the bottom of the paraboloid, the horizontal plane intersects the surface in a circle that projects to a circular decision boundary in 2D. At the bottom, the intersection is a single point. Below the bottom, there is no intersection.</p>
      <p>Feature surface <MathText tex="z = x_1^2 + x_2^2" /></p>
      <p>Separating plane <MathText tex="z = c" /></p>
      <p>At the intersection <MathText tex="x_1^2 + x_2^2 = c" accent /></p>
    </section>
    <div className="chapter-three-exploration">
      <WaterLevelAnalogy intersection={intersection} onHeightChange={setHeight} />
      <section className="explanation chapter-three-linearity-section" aria-labelledby="plane-math-heading">
        <h3 id="plane-math-heading">Why Is the Classifier Still Linear?</h3>
        <LinearityComparison points={points} height={height} radius={boundaryRadius} />
        <ol>
          <li>Compare the heights
            <MathText tex="f(x) = z - c" display />
            <p className="math-caption">Point height − plane height</p>
          </li>
          <li>Substitute the transformation
            <MathText tex="z = x_1^2 + x_2^2" display />
            <p>Therefore,</p>
            <MathText tex="f(x) = x_1^2 + x_2^2 - c" display />
          </li>
          <li>Express it as a linear classifier
            <MathText tex="f(x) = w^T\phi(x) + b" display />
            <p>
              <MathText tex="\phi(x) = (x_1, x_2, z),\ w = (0, 0, 1),\ b = -c" /></p>
            <MathText tex="0x_1 + 0x_2 + 1z - c = z - c" display />
          </li>
        </ol>
        <p>The classifier uses a linear combination of the transformed features. Its boundary is a flat plane in 3D, and its intersection projects to a circle in the original 2D space when the plane lies above the bottom of the paraboloid.</p>
      </section>
    </div>
    <p className="chapter-handoff">Now that you've seen how a flat plane creates a curved boundary, can you apply the idea yourself?</p>
  </section>
}
