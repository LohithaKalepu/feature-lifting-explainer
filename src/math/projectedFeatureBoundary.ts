import type { Bounds, Point2D } from '../types'
import type { FeatureTransformId } from './featureTransforms'
import { radialIntersectionRadius } from './radialIntersection'

interface ProjectedFeatureBoundary {
  paths?: readonly (readonly Point2D[])[]
  circularRadius?: number
}

// The horizontal classifier scores g(x, y) − height. Solve its zero set
// on the same rectangle used by the original-space plot.
export function projectedFeatureBoundary(
  transform: FeatureTransformId,
  height: number,
  { minX, maxX, minY, maxY }: Bounds,
): ProjectedFeatureBoundary {
  if (transform === 'radial') {
    const nearest = Math.max(minX, 0, -maxX) ** 2 + Math.max(minY, 0, -maxY) ** 2
    const farthest = Math.max(minX ** 2, maxX ** 2) + Math.max(minY ** 2, maxY ** 2)
    if (height < nearest || height > farthest) return {}
    return { circularRadius: radialIntersectionRadius(height) ?? undefined }
  }

  if (transform === 'linear') {
    const start = Math.max(minX, height - maxY)
    const end = Math.min(maxX, height - minY)
    if (start > end) return {}
    return { paths: [(start === end ? [start] : [start, end]).map(x => ({ x, y: height - x }))] }
  }

  // The original feature is constant and has no separating curve.
  if (transform !== 'interaction') return {}
  if (height === 0) {
    const paths: Point2D[][] = []
    if (minX <= 0 && maxX >= 0) paths.push([{ x: 0, y: minY }, { x: 0, y: maxY }])
    if (minY <= 0 && maxY >= 0) paths.push([{ x: minX, y: 0 }, { x: maxX, y: 0 }])
    return { paths }
  }

  const paths: Point2D[][] = []
  const magnitude = Math.abs(height)
  for (const xSign of [-1, 1]) {
    const ySign = Math.sign(height) * xSign
    const maxAbsY = ySign > 0 ? maxY : -minY
    if (maxAbsY <= 0) continue
    const minAbsY = Math.max(0, ySign > 0 ? minY : -maxY)
    const start = Math.max(magnitude / maxAbsY, xSign > 0 ? minX : -maxX)
    const end = Math.min(minAbsY === 0 ? Infinity : magnitude / minAbsY, xSign > 0 ? maxX : -minX)
    if (start > end) continue

    // Sample each branch independently; logarithmic spacing follows both
    // near-axis portions without joining across the asymptote.
    const segments = 96
    paths.push(Array.from({ length: start === end ? 1 : segments + 1 }, (_, index) => {
      const absX = index === segments ? end : start * (end / start) ** (index / segments)
      const x = xSign * absX
      return { x, y: height / x }
    }))
  }
  return { paths }
}
