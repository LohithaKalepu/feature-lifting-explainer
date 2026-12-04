import { MathText } from '../components/MathText'
import { featureTransforms } from '../math/featureTransforms'
import results from '../data/spiral_feasibility_results.json'

const outcomeLabels: Record<string, string> = {
  feasible: 'Yes',
  infeasible: 'No, there is no separating plane',
  inconclusive: 'Inconclusive',
}

export function SpiralFeasibility() {
  return <>
    <section className="explanation" aria-labelledby="spiral-threshold-heading">
      <h3 id="spiral-threshold-heading">Why Couldn't We Reach 100%?</h3>
      <p>For each of the three features we tried, every horizontal plane misclassifies at least one of these spiral observations.</p>
      <h4>But What If We Tilted the Plane?</h4>
      <p>For each feature, a solver checked whether any linear plane, at any angle or position, could put all {results.dataset.observationCount} transformed observations strictly on the correct sides.</p>
      <table>
        <caption>Can a linear plane perfectly separate these spiral observations?</caption>
        <thead>
          <tr><th scope="col">Transformation</th><th scope="col">Feature</th><th scope="col">Perfect separation possible?</th></tr>
        </thead>
        <tbody>
          {results.transformations.map(result => <tr key={result.id}>
            <th scope="row">{result.label}</th>
            <td><MathText tex={featureTransforms[result.id as keyof typeof featureTransforms].latex} /></td>
            <td>{outcomeLabels[result.outcome] ?? outcomeLabels.inconclusive}</td>
          </tr>)}
        </tbody>
      </table>
      <details>
        <summary>How we checked</summary>
        <p>We used a mathematical solver to check whether any separating plane could place every blue point strictly on one side and every orange point strictly on the other.</p>
        <p>The solver checks whether any choice of plane position and orientation satisfies these constraints. For each of the three tested transformations, no such plane exists for these observations. A different feature representation would be needed to separate these observations perfectly with a plane.</p>
      </details>
    </section>
    <section className="explanation" aria-labelledby="expressivity-heading">
      <h3 id="expressivity-heading">What if we kept adding new features?</h3>
      <p>One derived feature helped with concentric circles and XOR. What happens if we keep adding features? Could a richer representation separate the spirals and help us classify points we haven’t seen?</p>
    </section>
  </>
}
