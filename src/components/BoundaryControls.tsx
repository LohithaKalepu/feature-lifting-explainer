import { MathText } from './MathText'
import type { Boundary } from '../types'

export function BoundaryControls({ boundary, onChange, onReset }: { boundary: Boundary; onChange: (value: Boundary) => void; onReset: () => void }) {
  return <div className="controls">
    <div className="boundary-slider">
      <label htmlFor="angle">Rotation <MathText tex="\theta" /> <output><MathText tex={String.raw`${Math.round(boundary.angle * 180 / Math.PI)}^{\circ}`} /></output></label>
      <input id="angle" aria-label="Rotation θ" type="range" min="0" max="360" step="1" value={Math.round(boundary.angle * 180 / Math.PI)} onChange={event => onChange({ ...boundary, angle: Number(event.target.value) * Math.PI / 180 })} />
    </div>
    <div className="boundary-slider">
      <label htmlFor="offset">Position <MathText tex="d" /> <output><MathText tex={String.raw`${boundary.offset.toFixed(2)}`} /></output></label>
      <input id="offset" aria-label="Position d" type="range" min="-3" max="3" step="0.05" value={boundary.offset} onChange={event => onChange({ ...boundary, offset: Number(event.target.value) })} />
    </div>
    <button type="button" onClick={onReset}>Reset boundary</button>
    <p className="hint">The angle sets the direction perpendicular to the line. Position moves the line along that direction.</p>
  </div>
}
