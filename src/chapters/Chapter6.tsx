import { useMemo, useState } from 'react'
import { Vector3 } from 'three'
import { MathText } from '../components/MathText'
import { ScatterPlot2D } from '../components/ScatterPlot2D'
import { ScatterPlot3D } from '../components/ScatterPlot3D'
import experiment from '../data/chapter6_least_squares_view.json'
import type { DataPoint } from '../types'
import type { FeaturePlane } from '../math/featureClassifier'
import { ExplainerConclusion } from './ExplainerConclusion'

const classLabels = ['Class 0', 'Class 1'] as const
const datasetLabels = { circles: 'Concentric circles', spiral: 'Spirals' }
type Dataset = keyof typeof datasetLabels
const degreeLandmarks = { circles: [1, 2, 5, 10, 15], spiral: [1, 5, 10, 11, 15] }
function plotPoints(dataset: Dataset) {
  const indexed = experiment[dataset].observations.map(({ id, x1, x2, label, split }, index) => ({
    point: { id, x1, x2, label: label as DataPoint['label'] }, index, isTest: split === 'test',
  }))
  const training = indexed.filter(({ isTest }) => !isTest)
  const all = [...training, ...indexed.filter(({ isTest }) => isTest)]
  return { all, trainingPoints: training.map(({ point }) => point), allPoints: all.map(({ point }) => point) }
}
const pointsByDataset = { circles: plotPoints('circles'), spiral: plotPoints('spiral') }
const firstDegree = experiment.spiral.degrees[0].degree
const lastDegree = experiment.spiral.degrees[experiment.spiral.degrees.length - 1].degree
const spiralFit = experiment.spiralAware
const [w1, w2, w3] = spiralFit.liftedPlane.weights
// Divide the unscaled affine zero set by its nonzero z coefficient.
export const spiralPlane: FeaturePlane = {
  a: -w1 / w3, b: -w2 / w3, c: -spiralFit.liftedPlane.intercept / w3,
}
export const liftedSpiralPoints = pointsByDataset.spiral.all.map(({ point, index }) => ({
  ...point, z: spiralFit.heights[index],
}))
const trainingCount = pointsByDataset.spiral.trainingPoints.length
const liftedTrainingPoints = liftedSpiralPoints.slice(0, trainingCount)
const spiralCameraDirection = new Vector3(3, 2, 9).normalize()
const circles10 = experiment.circles.degrees[9]
const circles15 = experiment.circles.degrees[14]
const spiral11 = experiment.spiral.degrees[10]
const spiral15 = experiment.spiral.degrees[14]
const bestSpiral = experiment.spiral.degrees.reduce((best, model) => model.testAccuracy > best.testAccuracy ? model : best)
const splitCount = Object.keys(spiralFit.testBySplit).length
const spiralWins = Object.entries(spiralFit.testBySplit).filter(([seed, test]) =>
  experiment.spiral.degrees.every(model => test > model.scoresBySplit[seed as keyof typeof model.scoresBySplit][1]),
).length

function polynomialScore(degree: number) {
  if (degree === 1) return 'f(x_1,x_2)=w_1 x_1+w_2 x_2+b'
  if (degree === 2) {
    return 'f(x_1,x_2)=w_1 x_1+w_2 x_2+w_3 x_1^2+w_4 x_1x_2+w_5 x_2^2+b'
  }
  return String.raw`f_{${degree}}(x_1,x_2)=b+\sum_{\substack{i,j\ge 0\\1\le i+j\le ${degree}}} w_{ij}x_1^i x_2^j`
}

const percent = (value: number) => `${(value * 100).toFixed(1)}%`
const gap = new Intl.NumberFormat('en-US', {
  signDisplay: 'exceptZero', minimumFractionDigits: 1, maximumFractionDigits: 1,
})

type FittedModel = Pick<typeof spiralFit, 'dimensions' | 'trainAccuracy' | 'testAccuracy' | 'generalizationGap' | 'correct' | 'paths'>

function useExperimentPlot(dataset: Dataset, model: FittedModel, showTest: boolean) {
  const { all, allPoints, trainingPoints } = pointsByDataset[dataset]
  const contours = useMemo(() => model.paths.map(path => path.map(([x, y]) => ({ x, y }))), [model.paths])
  const pointAppearance = useMemo(() => showTest
    ? new Map(all.map(({ point, index, isTest }) => [point.id, { hollow: isTest, misclassified: !model.correct[index] }]))
    : undefined, [all, model.correct, showTest])
  return {
    points: showTest ? allPoints : trainingPoints,
    bounds: experiment[dataset].bounds,
    projectedPaths: contours,
    pointAppearance,
    classLabels,
    plotDescription: showTest
      ? 'Filled points are training observations. Hollow points are held-out observations. A cross marks a misclassified point. Color indicates its true class.'
      : 'Filled blue and orange points are the training observations, colored by true class.',
    legendItems: <>
      <span><i className="dot training-key" /> Training</span>
      {showTest && <>
        <span><i className="dot held-out-key" /> Unseen test</span>
        <span><i className="misclassified-key" aria-hidden="true">×</i> Misclassified</span>
      </>}
    </>,
  }
}

function ExperimentMetrics({ model, showTest }: { model: FittedModel; showTest: boolean }) {
  return <dl className="polynomial-metrics">
    <div><dt>Feature dimensions</dt><dd>{model.dimensions}</dd></div>
    <div><dt>Training accuracy</dt><dd>{percent(model.trainAccuracy)}</dd></div>
    <div><dt>Test accuracy</dt><dd>{showTest ? percent(model.testAccuracy) : '—'}</dd></div>
    <div><dt>Generalization gap</dt><dd>{showTest ? `${gap.format(model.generalizationGap * 100)} pp` : '—'}</dd></div>
  </dl>
}

function RevealTest({ showTest, onRevealChange }: { showTest: boolean; onRevealChange: (enabled: boolean) => void }) {
  return <label className="experiment-reveal">
    <input type="checkbox" checked={showTest} onChange={event => onRevealChange(event.target.checked)} />
    Reveal unseen test data
  </label>
}

export function PolynomialInvestigation({ dataset, degree, showTest, onDegreeChange, onRevealChange, onReset }: {
  dataset: Dataset
  degree: number
  showTest: boolean
  onDegreeChange: (degree: number) => void
  onRevealChange: (enabled: boolean) => void
  onReset: () => void
}) {
  const model = experiment[dataset].degrees[degree - firstDegree]
  const plot = useExperimentPlot(dataset, model, showTest)
  const degreeId = `${dataset}-polynomial-degree`
  return <div className={dataset === 'spiral' ? 'polynomial-workspace polynomial-workspace-reversed' : 'polynomial-workspace'}>
    <div className="polynomial-plot">
      <fieldset className="lifting-controls plot-controls polynomial-controls">
        <legend>{datasetLabels[dataset]} controls</legend>
        <div className="plot-control-row">
          <div className="plot-control-slider">
            <label htmlFor={degreeId}>Polynomial degree <strong>{degree}</strong></label>
            <input type="range" id={degreeId} min={firstDegree} max={lastDegree} step={1} value={degree}
              onChange={event => onDegreeChange(event.target.valueAsNumber)} />
            <div className="degree-landmarks" aria-hidden="true">
              {degreeLandmarks[dataset].map(landmark => <span key={landmark}
                style={{ left: `${100 * (landmark - firstDegree) / (lastDegree - firstDegree)}%` }}>{landmark}</span>)}
            </div>
          </div>
          <button type="button" onClick={onReset}>Reset</button>
        </div>
        <RevealTest showTest={showTest} onRevealChange={onRevealChange} />
      </fieldset>
      <ScatterPlot2D {...plot} plotTitle={`${datasetLabels[dataset]} polynomial classifier, degree ${degree}`} />
    </div>
    <div className="polynomial-context">
      <p>{dataset === 'circles'
        ? 'The classes form a disk and a surrounding ring. Try degrees 1, 2, 5, 10, and 15 to see how much flexibility the classifier uses.'
        : 'The arms wind around one another. Compare degrees 1, 5, 10, 11, and 15 to see where a more expressive boundary helps.'}</p>
      <ExperimentMetrics model={model} showTest={showTest} />
      <MathText tex={polynomialScore(degree)} display accent />
      <p>The plotted boundary is <MathText tex={`f_{${degree}}(x_1,x_2)=0`} />.</p>
    </div>
  </div>
}

function PolynomialStage({ dataset }: { dataset: Dataset }) {
  const [degree, setDegree] = useState(firstDegree)
  const [showTest, setShowTest] = useState(false)
  return <PolynomialInvestigation dataset={dataset} degree={degree} showTest={showTest}
    onDegreeChange={setDegree} onRevealChange={setShowTest} onReset={() => {
      setDegree(firstDegree)
      setShowTest(false)
    }} />
}

export function SpiralAwareInvestigation({ showTest, onRevealChange }: {
  showTest: boolean
  onRevealChange: (enabled: boolean) => void
}) {
  const plot = useExperimentPlot('spiral', spiralFit, showTest)
  return <>
    <div className="plot-controls spiral-aware-controls">
      <RevealTest showTest={showTest} onRevealChange={onRevealChange} />
    </div>
    <div className="dataset-views spiral-experiment-plots">
      <div>
        <h4>Original 2D space</h4>
        <ScatterPlot2D {...plot} plotTitle="Spiral-aware classifier" />
      </div>
      <div>
        <h4>Lifted 3D space</h4>
        <ScatterPlot3D points={showTest ? liftedSpiralPoints : liftedTrainingPoints}
          radius={plot.bounds.maxX} tiltedPlane={spiralPlane} pointAppearance={plot.pointAppearance}
          minimumPlaneHeight={-1}
          cameraViewDirection={spiralCameraDirection} cameraTargetHeight={spiralPlane.c} focusClassifier />
        {showTest && <p className="hint">Wireframe markers show held-out points. A cross marks a misclassification.</p>}
      </div>
    </div>
    <div className="spiral-aware-summary">
      <div>
        <p>Radius measures distance from the center, and angle measures rotation around it.</p>
        <MathText tex={String.raw`r=\sqrt{x_1^2+x_2^2},\quad \theta=\operatorname{atan2}(x_2,x_1)`} display />
        <MathText tex={String.raw`z=\cos(\theta-kr-\phi_0),\quad \phi(x)=(x_1,x_2,z)`} display accent />
        <p>Subtracting the expected winding and reference phase leaves the two arms roughly half a turn apart, and cosine maps them toward positive and negative heights that are easier to separate. The original coordinates stay the same, and the added height uses the displayed cosine with a small adjustment near the origin.</p>
      </div>
      <div>
        <ExperimentMetrics model={spiralFit} showTest={showTest} />
      </div>
    </div>
    {showTest && <p>On the displayed split, the degree-{spiral15.degree} polynomial used {spiral15.dimensions} dimensions and reached {percent(spiral15.testAccuracy)} held-out accuracy. The spiral-aware model used {spiralFit.dimensions} dimensions and reached {percent(spiralFit.testAccuracy)}. Across the polynomial sweep, the best observed held-out accuracy on this split was {percent(bestSpiral.testAccuracy)} at degree {bestSpiral.degree}. The spiral-aware model led on all {spiralWins} of {splitCount} splits.</p>}
  </>
}

function SpiralAwareStage() {
  const [showTest, setShowTest] = useState(false)
  return <section className="investigation-stage spiral-aware-stage" aria-labelledby="spiral-aware-heading">
    <h3 id="spiral-aware-heading">What if we need better features, not more features?</h3>
    <SpiralAwareInvestigation showTest={showTest} onRevealChange={setShowTest} />
  </section>
}

export function Chapter6() {
  return <section id="chapter-6" tabIndex={-1} aria-labelledby="polynomial-heading">
    <p className="eyebrow">Chapter 6 — Feature Lifting Investigation</p>
    <h2 id="polynomial-heading">Is More Always Better?</h2>
    <p>Simple features fell short on the spirals. Does adding more help a linear classifier generalize? We expect extra flexibility to improve the training fit and potentially hurt accuracy on unseen points.</p>
    <details className="investigation-method">
      <summary>How we ran the investigation</summary>
      <p>Each dataset contains {experiment.spiral.observations.length} noisy observations, with {trainingCount} for training and {experiment.spiral.observations.length - trainingCount} for testing. Earlier, you positioned the boundary by hand. Here, the computer learns the weights and intercept from the training examples.</p>
      <p>Blue points have target <MathText tex="-1" /> and orange points have target <MathText tex="+1" />. Least squares minimizes the sum of squared differences between the scores and these targets.</p>
      <MathText tex={String.raw`f(x)=w^T\phi(x)+b,\qquad \min_{w,b}\sum_{i\in\mathrm{train}}\bigl(f(x_i)-t_i\bigr)^2`} display />
      <p>Positive scores predict Class 1. Zero and negative scores predict Class 0. Earlier plane exercises assign zero to Class 1.</p>
      <p>We vary the features while using the same training procedure. We standardize features using only the training observations and apply no explicit regularization. We repeat the comparison across {splitCount} splits of the same observations to see how much the results depend on which points are held out.</p>
      <p>These datasets are synthetic, and high-degree least squares can be numerically unstable. The main comparisons were stable under the numerical checks we ran. The spiral-aware feature assumes a shared center, roughly constant winding, and a half-turn offset between arms.</p>
    </details>
    <p>We can systematically add polynomial features to the original coordinates. Increasing the degree adds higher powers and interactions, giving the classifier more flexibility.</p>
    <p>At degree two, the polynomial model can weight <MathText tex="x_1^2" /> and <MathText tex="x_2^2" /> independently and use <MathText tex="x_1x_2" />. The earlier radial lift adds one feature, <MathText tex="x_1^2+x_2^2" />.</p>
    <section className="investigation-stage" aria-labelledby="circles-investigation-heading">
      <h3 id="circles-investigation-heading">Let’s start with something familiar.</h3>
      <PolynomialStage dataset="circles" />
    </section>
    <section className="explanation" aria-labelledby="polynomial-findings-heading">
      <h3 id="polynomial-findings-heading">More flexibility, worse generalization.</h3>
      <p>At degree {circles15.degree}, the classifier gets {percent(circles15.trainAccuracy)} training accuracy but only {percent(circles15.testAccuracy)} held-out accuracy on the displayed split. This is <strong>overfitting</strong>. The extra flexibility lets the classifier fit the training points with an unnecessarily complex boundary, including disconnected pieces, while generalizing worse to unseen points. From degree {circles10.degree} to {circles15.degree}, training accuracy rose and held-out accuracy fell on all {splitCount} splits.</p>
    </section>
    <section className="investigation-stage" aria-labelledby="spiral-investigation-heading">
      <h3 id="spiral-investigation-heading">What about a more complex problem?</h3>
      <PolynomialStage dataset="spiral" />
    </section>
    <section className="explanation" aria-labelledby="spiral-findings-heading">
      <h3 id="spiral-findings-heading">When does flexibility become harmful?</h3>
      <p>Spiral held-out accuracy reached {percent(spiral11.testAccuracy)} at degree {spiral11.degree} and fell to {percent(spiral15.testAccuracy)} at degree {spiral15.degree}, even as training accuracy rose. The same tradeoff appeared on all {splitCount} splits.</p>
    </section>
    <SpiralAwareStage />
    <ExplainerConclusion />
  </section>
}
