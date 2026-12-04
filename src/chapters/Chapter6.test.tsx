import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import experiment from '../data/chapter6_least_squares_view.json'
import spiralExperiment from '../data/spiral_aware_least_squares_experiment.json'
import { toSvg } from '../math/coordinateTransforms'
import { featurePlaneScore } from '../math/featureClassifier'
import { Chapter6, PolynomialInvestigation, SpiralAwareInvestigation, liftedSpiralPoints, spiralPlane } from './Chapter6'

const renderExperiment = (degree: number, showTest: boolean, dataset: 'circles' | 'spiral' = 'spiral') => renderToStaticMarkup(
  <PolynomialInvestigation degree={degree} dataset={dataset} showTest={showTest}
    onDegreeChange={() => {}} onRevealChange={() => {}} onReset={() => {}} />,
)

function plotMarkup(markup: string) {
  return markup.slice(markup.indexOf('<svg'), markup.indexOf('</svg>'))
}

describe('polynomial investigation', () => {
  it('starts at degree one with the same 210 training observations and the holdout hidden', () => {
    const markup = renderToStaticMarkup(<Chapter6 />)
    expect(markup.match(/<input[^>]*id="(?:circles|spiral)-polynomial-degree"[^>]*value="1"/g)).toHaveLength(2)
    expect(markup).toContain('Reveal unseen test data')
    expect(markup.match(/<dt>Test accuracy<\/dt><dd>—<\/dd>/g)).toHaveLength(3)
    expect(markup.match(/<dt>Generalization gap<\/dt><dd>—<\/dd>/g)).toHaveLength(3)
    expect(markup).not.toContain('<select')
    expect(markup).not.toMatch(/log loss|logistic regression/i)
    expect(markup).toContain('apply no explicit regularization')
    expect(markup).toContain('Lifted 3D space')
    expect(markup.match(/<circle /g)).toHaveLength(630)
    expect(plotMarkup(markup)).not.toContain('class="misclassified-marker"')
  })

  const models = (['circles', 'spiral'] as const).flatMap(dataset =>
    experiment[dataset].degrees.map(model => ({ dataset, ...model })),
  )
  it.each(models)('uses the saved contours, predictions, and scores for $dataset at degree $degree', model => {
    const markup = renderExperiment(model.degree, true, model.dataset)
    const hidden = renderExperiment(model.degree, false, model.dataset)
    expect(hidden).toContain('<dt>Test accuracy</dt><dd>—</dd>')
    expect(plotMarkup(hidden).match(/<circle /g)).toHaveLength(210)
    const plot = plotMarkup(markup)
    expect(markup).toContain(`<dt>Feature dimensions</dt><dd>${model.dimensions}</dd>`)
    expect(markup).toContain(`<dt>Training accuracy</dt><dd>${(model.trainAccuracy * 100).toFixed(1)}%</dd>`)
    expect(markup).toContain(`<dt>Test accuracy</dt><dd>${(model.testAccuracy * 100).toFixed(1)}%</dd>`)
    expect(model.correct).toEqual(model.predictions.map((label, index) => label === experiment[model.dataset].observations[index].label))
    const gap = model.generalizationGap * 100
    const gapLabel = Math.abs(gap) < 0.05 ? '0.0' : `${gap > 0 ? '+' : ''}${gap.toFixed(1)}`
    expect(markup).toContain(`<dt>Generalization gap</dt><dd>${gapLabel} pp</dd>`)
    expect(markup).toContain(`f_{${model.degree}}(x_1,x_2)=0`)
    if (model.degree === 1) expect(markup).toContain('f(x_1,x_2)=w_1 x_1+w_2 x_2+b')
    if (model.degree === 2) expect(markup).toContain('w_3 x_1^2+w_4 x_1x_2+w_5 x_2^2')
    if (model.degree > 2) expect(markup).toContain(String.raw`\sum_{\substack{i,j\ge 0\\1\le i+j\le ${model.degree}}}`)
    expect(plot.match(/<circle /g)).toHaveLength(300)
    expect(plot.match(/stroke-width="1.7"/g)).toHaveLength(90)
    const shownObservations = ['train', 'test'].flatMap(split =>
      experiment[model.dataset].observations.flatMap((point, index) => point.split === split ? [{ point, index }] : []),
    )
    const markers = [...plot.matchAll(/class="misclassified-marker" transform="translate\(([^)]+)\)"/g)].map(match => match[1])
    expect(markers).toEqual(shownObservations.filter(({ index }) => !model.correct[index]).map(({ point }) => {
      const vertex = toSvg({ x: point.x1, y: point.x2 }, experiment[model.dataset].bounds, 500, 42)
      return `${vertex.x} ${vertex.y}`
    }))
    const paths = [...plot.matchAll(/<polyline[^>]*points="([^"]+)"/g)].map(match => match[1])
    expect(paths).toEqual(model.paths.map(path => path.map(([x, y]) => {
      const vertex = toSvg({ x, y }, experiment[model.dataset].bounds, 500, 42)
      return `${vertex.x},${vertex.y}`
    }).join(' ')))
  })
})

describe('spiral-aware investigation', () => {
  const fit = spiralExperiment.fits.find(fit => fit.splitSeed === spiralExperiment.mainSplitSeed)!

  it('uses the same split and reproduces the exported predictions from the unscaled plane', () => {
    expect(fit.observations.map(({ id, x1, x2, label, split }) => ({ id, x1, x2, label, split })))
      .toEqual(experiment.spiral.observations)
    const byId = new Map(fit.observations.map(point => [point.id, point]))
    for (const point of liftedSpiralPoints) {
      const expected = byId.get(point.id)!
      expect(point.z).toBe(expected.z)
      const score = featurePlaneScore(point, spiralPlane) * fit.liftedPlane.weights[2]
      expect(Number(score > 0)).toBe(expected.predictedLabel)
    }
  })

  it.each([false, true])('shows the fitted contours and coordinates with holdout visibility %s', showTest => {
    const markup = renderToStaticMarkup(<SpiralAwareInvestigation showTest={showTest} onRevealChange={() => {}} />)
    const plot = plotMarkup(markup)
    const polynomialPlot = plotMarkup(renderExperiment(15, showTest))
    const points = (svg: string) => [...svg.matchAll(/<circle[^>]*cx="([^"]+)" cy="([^"]+)"/g)].map(match => match.slice(1))
    expect(points(plot)).toEqual(points(polynomialPlot))
    expect(markup).toContain('Lifted 3D space')
    expect(markup).not.toContain('type="range"')
    expect(markup).not.toContain('id="polynomial-regularization"')
    expect(markup).toContain(`<dt>Feature dimensions</dt><dd>${fit.dimensions}</dd>`)
    expect(markup).toContain(`<dt>Training accuracy</dt><dd>${(100 * fit.trainAccuracy).toFixed(1)}%</dd>`)
    expect(markup.includes('<dt>Test accuracy</dt><dd>—</dd>')).toBe(!showTest)
    expect(markup.includes('135 dimensions and reached 81.1%')).toBe(showTest)
    expect(markup.includes('3 dimensions and reached 97.8%')).toBe(showTest)
    expect(markup.includes('92.2% at degree 11')).toBe(showTest)
    if (showTest) {
      expect(markup).toContain(`<dt>Test accuracy</dt><dd>${(100 * fit.testAccuracy).toFixed(1)}%</dd>`)
      expect(plot.match(/class="misclassified-marker"/g)).toHaveLength(fit.observations.filter(point => !point.correct).length)
    }
    const paths = [...plot.matchAll(/<polyline[^>]*points="([^"]+)"/g)].map(match => match[1])
    expect(paths).toEqual(fit.boundary.paths.map(path => path.map(([x, y]) => {
      const vertex = toSvg({ x, y }, experiment.spiral.bounds, 500, 42)
      return `${vertex.x},${vertex.y}`
    }).join(' ')))
  })
})
