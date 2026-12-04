import { MathText } from '../components/MathText'
import { featureTransforms } from '../math/featureTransforms'

const x = 2
const x1 = 1
const x2 = 2
const z = featureTransforms.radial.height(x1, x2)

export function FeatureLiftingIntroduction() {
  return <div className="lifting-introduction">
    <p>We’ve been representing each observation using two coordinates, <MathText tex="x_1" /> and <MathText tex="x_2" />. But these coordinates can also be used to calculate new quantities.</p>

    <section aria-labelledby="derived-feature-heading">
      <h3 id="derived-feature-heading">A derived feature</h3>
      <p>Given a number <MathText tex="x" />, we can calculate <MathText tex="x^2" />. We haven’t changed <MathText tex="x" />; we’ve calculated something additional from it.</p>
      <MathText tex="x \mapsto (x, x^2)" display accent />
      <dl className="scalar-example">
        <div><dt>Original value</dt><dd><MathText tex={String.raw`x = ${x}`} /></dd></div>
        <div><dt>Derived value</dt><dd><MathText tex={String.raw`x^2 = ${x ** 2}`} /></dd></div>
      </dl>
    </section>

    <section aria-labelledby="lifted-point-heading">
      <h3 id="lifted-point-heading">From two coordinates to three</h3>
      <p>Start with <MathText tex={String.raw`(x_1, x_2) = (${x1}, ${x2})`} />. Define the derived feature <MathText tex="z = x_1^2 + x_2^2" />, so <MathText tex={String.raw`z = ${x1}^2 + ${x2}^2 = ${z}`} />.</p>
      <figure className="lifting-diagram">
        <div className="lifting-diagram-flow">
          <div>
            <span>Original 2D point</span>
            <MathText tex="(x_1, x_2)" />
            <span className="math-caption"><MathText tex={String.raw`(${x1}, ${x2})`} /></span>
          </div>
          <div className="lifting-diagram-arrow">
            <span>Feature transformation</span>
            <svg viewBox="0 0 48 20" aria-hidden="true">
              <path d="M2 10h42m-8-7 8 7-8 7" fill="none" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          </div>
          <div>
            <span>Lifted 3D representation</span>
            <MathText tex="(x_1, x_2, z)" />
            <span className="math-caption"><MathText tex={String.raw`(${x1}, ${x2}, ${z})`} /></span>
          </div>
        </div>
        <figcaption>
          <MathText tex="\phi(x_1, x_2) = (x_1, x_2, x_1^2 + x_2^2)" display accent />
        </figcaption>
      </figure>
      <p>The first two coordinates remain unchanged. We simply add a third coordinate calculated from them. This gives us a new representation of the same observation using the two original measurements.</p>
    </section>
    <p>We can calculate different features from the same original coordinates. Different transformations reveal different patterns. A useful transformation is one that helps distinguish the classes we're trying to separate.</p>
    <p className="chapter-handoff">Now let’s see what happens when we apply this idea to every point in our dataset.</p>
  </div>
}
