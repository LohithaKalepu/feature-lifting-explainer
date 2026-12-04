import { describe, expect, it } from 'vitest'
import { featurePlaneScore } from './featureClassifier'
import { featureTransforms } from './featureTransforms'
import { projectedFeatureBoundary } from './projectedFeatureBoundary'

const bounds = { minX: -3, maxX: 3, minY: -3, maxY: 3 }

describe('projected feature boundaries', () => {
  it.each([
    ['linear', [-6, -2, 0, 2, 6]],
    ['interaction', [-9, -2, -0.05, 0, 0.05, 2, 9]],
    ['radial', [0, 0.05, 4, 12, 18]],
  ] as const)('lies on the %s classifier boundary at several heights', (id, heights) => {
    const feature = featureTransforms[id]
    for (const c of heights) {
      const { paths, circularRadius } = projectedFeatureBoundary(id, c, bounds)
      const vertices = paths?.flat() ?? [{ x: circularRadius! / Math.SQRT2, y: circularRadius! / Math.SQRT2 }]
      expect(vertices.length).toBeGreaterThan(0)
      for (const { x, y } of vertices) {
        expect(Math.max(Math.abs(x), Math.abs(y))).toBeLessThanOrEqual(3 + 1e-12)
        expect(featurePlaneScore({ x1: x, x2: y, z: feature.height(x, y) }, { a: 0, b: 0, c })).toBeCloseTo(0, 12)
      }
    }
  })

  it('draws independent interaction branches and both axes at zero', () => {
    for (const height of [-2, 2]) {
      const { paths } = projectedFeatureBoundary('interaction', height, bounds)
      expect(paths?.map(path => [...new Set(path.map(point => Math.sign(point.x)))])).toEqual([[-1], [1]])
    }
    expect(projectedFeatureBoundary('interaction', 0, bounds).paths).toEqual([
      [{ x: 0, y: -3 }, { x: 0, y: 3 }],
      [{ x: -3, y: 0 }, { x: 3, y: 0 }],
    ])
    expect(projectedFeatureBoundary('linear', 6, bounds).paths).toEqual([[{ x: 3, y: 3 }]])
    expect(projectedFeatureBoundary('radial', 0, bounds).circularRadius).toBe(0)
  })

  it('omits empty or non-separating zero sets', () => {
    expect(projectedFeatureBoundary('linear', 6.05, bounds)).toEqual({})
    expect(projectedFeatureBoundary('interaction', -9.05, bounds).paths).toEqual([])
    expect(projectedFeatureBoundary('radial', -0.05, bounds)).toEqual({})
    expect(projectedFeatureBoundary('radial', 18.05, bounds)).toEqual({})
    expect(projectedFeatureBoundary('original', 0, bounds)).toEqual({})
  })
})
