import { useEffect, useLayoutEffect, useRef, useState, type ComponentRef, type MutableRefObject, type RefObject } from 'react'
import { Billboard, Line, OrbitControls } from '@react-three/drei'
import { Canvas, useThree } from '@react-three/fiber'
import { BackSide, MathUtils, OrthographicCamera, Vector3 } from 'three'
import { toWorldPosition, type Coordinates3D, type DataPoint3D } from '../math/coordinates3D'
import { observationAtProgress, type FeatureSurfaceData } from '../math/featureTransforms'
import { classColors, plotColors } from './classColors'
import { CoordinateAxes3D } from './CoordinateAxes3D'
import { FeatureSurface3D } from './FeatureSurface3D'
import { IntersectionCurve3D } from './IntersectionCurve3D'
import { SeparatingPlane3D } from './SeparatingPlane3D'
import type { FeaturePlane } from '../math/featureClassifier'
import { TiltedPlane3D } from './TiltedPlane3D'
import { WaterSurface3D } from './WaterSurface3D'
import type { PointAppearance } from '../types'

type OrbitControlsRef = RefObject<ComponentRef<typeof OrbitControls>>

const fieldOfView = 44
const markerSize: [number, number, number] = [0.065, 12, 8]
const viewDirection = new Vector3(5, 7, 7).normalize()

const tiltViewDirection = new Vector3(4, 3, 8).normalize()
const classifierViewDirection = new Vector3(4, 4, 9).normalize()
const bowlViewDirection = new Vector3(4, 12, 8).normalize()
const xorViewDirection = new Vector3(3, 1.5, 9).normalize()

const cameraPresets = {
  Perspective: viewDirection,
  'Top View': new Vector3(0, 1, 0),
  'Side View': new Vector3(0, 0, 1),
}
type CameraPreset = keyof typeof cameraPresets

interface CameraSnapshot {
  position: Vector3
  zoom: number
  framing: string
  preset?: { view: CameraPreset }
}

function PlotCamera({ controls, radius, minZ, maxZ, targetHeight, viewDirectionOverride, preset, savedCamera, bowlView, focusTilt, focusClassifier, focusXor }: {
  controls: OrbitControlsRef
  savedCamera: MutableRefObject<CameraSnapshot | undefined>
  bowlView: boolean
  focusTilt: boolean
  focusClassifier: boolean
  focusXor: boolean
  radius: number
  minZ: number
  maxZ: number
  targetHeight?: number
  viewDirectionOverride?: Vector3
  preset?: { view: CameraPreset }
}) {
  const camera = useThree(state => state.camera)
  const viewportHeight = useThree(state => state.size.height)
  const invalidate = useThree(state => state.invalidate)
  const halfHeight = (maxZ - minZ) / 2
  const boundingRadius = Math.hypot(radius, radius, halfHeight)
  // The viewport is square. Fit an enclosing sphere so orbiting keeps the
  // same geometry in view at the default zoom.
  const halfFov = MathUtils.degToRad(fieldOfView / 2)
  const distance = focusXor
    ? xorCameraDistance(radius, halfHeight, halfFov)
    : 1.08 * boundingRadius / Math.sin(halfFov)

  const direction = viewDirectionOverride ?? (focusXor ? xorViewDirection : focusClassifier ? classifierViewDirection : focusTilt ? tiltViewDirection : bowlView && (!preset || preset.view === 'Perspective')
    ? bowlViewDirection
    : preset ? cameraPresets[preset.view] : viewDirection)
  let viewRadius = boundingRadius
  if (preset?.view === 'Top View') {
    viewRadius = radius
  } else if (bowlView && preset?.view === 'Side View') {
    viewRadius = Math.max(radius, halfHeight)
  } else if (focusTilt || (bowlView && preset?.view === 'Perspective')) {
    const horizontalExtent = radius * Math.SQRT2
    const targetOffset = targetHeight === undefined ? 0 : Math.abs(targetHeight - (minZ + halfHeight))
    const verticalExtent = (halfHeight + targetOffset) * Math.hypot(direction.x, direction.z) + horizontalExtent * direction.y
    viewRadius = Math.max(horizontalExtent, verticalExtent)
  }

  const zoom = camera instanceof OrthographicCamera
    ? Math.max(1, viewportHeight) / ((bowlView || focusTilt ? 2.24 : 2.18) * viewRadius)
    : 1
  const framing = `${radius}:${minZ}:${maxZ}:${zoom}`

  useLayoutEffect(() => {
    const orbit = controls.current
    if (!orbit) return

    const previous = savedCamera.current
    orbit.target.set(...toWorldPosition({ x1: 0, x2: 0, z: targetHeight ?? minZ + halfHeight }))
    camera.position.copy(orbit.target).addScaledVector(direction, distance)
    if (camera instanceof OrthographicCamera) {
      camera.zoom = zoom
      camera.updateProjectionMatrix()
    }
    orbit.update()
    orbit.saveState()

    if (previous?.framing === framing && previous.preset === preset) {
      camera.position.copy(previous.position)
      camera.zoom = previous.zoom
      camera.updateProjectionMatrix()
      orbit.update()
    }
    invalidate()

    return () => {
      savedCamera.current = { position: camera.position.clone(), zoom: camera.zoom, framing, preset }
    }
  }, [camera, controls, direction, distance, framing, halfHeight, invalidate, minZ, preset, savedCamera, targetHeight, zoom])

  return <OrbitControls
    ref={controls}
    enableDamping={false}
    enablePan={false}
    minDistance={boundingRadius * 0.65}
    maxDistance={distance * 2}
    minZoom={zoom / 2}
    maxZoom={zoom * 4}
  />
}

function xorCameraDistance(radius: number, halfHeight: number, halfFov: number) {
  // Fit the usable plane sweep from this angle, including its near corners.
  const right = new Vector3(0, 1, 0).cross(xorViewDirection).normalize()
  const up = xorViewDirection.clone().cross(right)
  const paddedSlope = Math.tan(halfFov) * 0.88
  let distance = 0
  for (const x of [-radius, radius]) {
    for (const y of [-halfHeight, halfHeight]) {
      for (const z of [-radius, radius]) {
        const corner = new Vector3(x, y, z)
        const extent = Math.max(Math.abs(corner.dot(right)), Math.abs(corner.dot(up)))
        distance = Math.max(distance, corner.dot(xorViewDirection) + extent / paddedSlope)
      }
    }
  }
  return distance
}

export function ScatterPlot3D({ points, radius = 3, surface, progress = 1, selectedId, onSelect, tiltedPlane, planeHeight, minimumPlaneHeight, maximumPlaneHeight, intersection, water, showCameraPresets = false, bowlView = false, focusTilt = false, focusClassifier = false, focusXor = false, cameraTargetHeight, cameraViewDirection, pointAppearance }: {
  points: readonly DataPoint3D[]
  radius?: number
  surface?: FeatureSurfaceData
  planeHeight?: number
  tiltedPlane?: FeaturePlane
  minimumPlaneHeight?: number
  maximumPlaneHeight?: number
  intersection?: readonly Coordinates3D[]
  water?: { height: number; radius: number | null }
  showCameraPresets?: boolean
  bowlView?: boolean
  focusTilt?: boolean
  focusClassifier?: boolean
  focusXor?: boolean
  cameraTargetHeight?: number
  cameraViewDirection?: Vector3
  pointAppearance?: PointAppearance
  progress?: number
  selectedId?: string
  onSelect?: (id: string) => void
}) {
  const controls = useRef<ComponentRef<typeof OrbitControls>>(null)
  const savedCamera = useRef<CameraSnapshot>()
  const viewport = useRef<HTMLDivElement>(null)
  const [nearViewport, setNearViewport] = useState(false)

  useEffect(() => {
    const element = viewport.current
    if (!element) return

    const observer = new IntersectionObserver(([entry]) => {
      setNearViewport(entry.isIntersecting)
    }, { rootMargin: '240px 0px' })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])
  const [preset, setPreset] = useState<{ view: CameraPreset }>({ view: 'Perspective' })
  const minZ = points.reduce((min, point) => Math.min(min, point.z), Math.min(water?.height ?? 0, planeHeight ?? 0, minimumPlaneHeight ?? 0, focusXor ? 0 : surface?.minZ ?? 0))
  const maxZ = points.reduce((max, point) => Math.max(max, point.z), Math.max(3, focusXor ? 0 : surface?.maxZ ?? 0, planeHeight ?? 0, maximumPlaneHeight ?? 0, water?.height ?? 0))

  return <>
    <div ref={viewport} className="scatter-3d" role="group" aria-label="3D scatter plot with x₁, x₂, and z axes">
      {nearViewport && <Canvas
        flat
        frameloop="demand"
        orthographic={showCameraPresets || focusTilt}
        camera={showCameraPresets || focusTilt ? undefined : { fov: fieldOfView }}
        gl={focusTilt ? { localClippingEnabled: true } : undefined}
        fallback={<p>WebGL is required for the interactive 3D view.</p>}
      >
        <color attach="background" args={[plotColors.background]} />
        <ambientLight intensity={1.1} />
        <directionalLight position={[4, 8, 3]} intensity={2.1} />
        <CoordinateAxes3D radius={radius} minZ={minZ} maxZ={maxZ} />
        {surface && <FeatureSurface3D surface={surface} progress={progress} opacity={focusXor ? 0.1 : focusClassifier ? 0.14 : bowlView ? 0.43 : undefined} />}
        {planeHeight !== undefined && <SeparatingPlane3D height={planeHeight} radius={radius} outlined={focusClassifier || focusXor} />}
        {tiltedPlane && <TiltedPlane3D plane={tiltedPlane} radius={radius} clipBelow={focusTilt ? minimumPlaneHeight : undefined} />}
        {water && water.radius !== null && water.radius > 0 &&
          <WaterSurface3D height={water.height} radius={water.radius} />}
        {intersection && <IntersectionCurve3D points={intersection} lineWidth={focusTilt ? 3.75 : focusClassifier || bowlView ? 3.25 : undefined} />}
        {points.map(point => {
          const selected = point.id === selectedId
          const appearance = pointAppearance?.get(point.id)
          return <group key={point.id} position={toWorldPosition(observationAtProgress(point, progress))}>
            <mesh renderOrder={2} scale={selected ? 1.5 : focusTilt || focusClassifier || focusXor ? 1.6 : 1} onClick={onSelect && (event => {
              if (event.delta > 3) return
              event.stopPropagation()
              onSelect(point.id)
            })}>
              <sphereGeometry args={markerSize} />
              {/* Draw markers after the translucent surface to preserve their class colors. */}
              <meshBasicMaterial color={classColors[point.label]} wireframe={appearance?.hollow} transparent />
            </mesh>
            {appearance?.misclassified && <Billboard position={[0, 0.14, 0]}>
              <Line points={[[-0.04, -0.04, 0], [0.04, 0.04, 0]]} color={plotColors.selection} lineWidth={1.5} />
              <Line points={[[-0.04, 0.04, 0], [0.04, -0.04, 0]]} color={plotColors.selection} lineWidth={1.5} />
            </Billboard>}
            {selected && <mesh renderOrder={1} scale={1.85}>
              <sphereGeometry args={markerSize} />
              <meshBasicMaterial color={plotColors.selection} side={BackSide} transparent />
            </mesh>}
          </group>
        })}
        <PlotCamera controls={controls} savedCamera={savedCamera} radius={radius} minZ={minZ} maxZ={maxZ} targetHeight={cameraTargetHeight} viewDirectionOverride={cameraViewDirection}
          preset={showCameraPresets ? preset : undefined} bowlView={bowlView} focusTilt={focusTilt} focusClassifier={focusClassifier} focusXor={focusXor} />
      </Canvas>}
    </div>
    {showCameraPresets && <div className="camera-actions" role="group" aria-label="Camera presets">
      {(Object.keys(cameraPresets) as CameraPreset[]).map(view =>
        <button key={view} type="button" onClick={() => setPreset({ view })}>{view}</button>)}
    </div>}
    <div className="camera-actions">
      <button type="button" onClick={() => controls.current?.reset()}>Reset Camera</button>
      <span className="hint">Drag to rotate. Scroll or pinch to zoom.</span>
    </div>
  </>
}
