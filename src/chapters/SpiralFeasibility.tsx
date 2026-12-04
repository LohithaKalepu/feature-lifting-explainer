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
          <tr><th scope="col">Transformation</th><th scope="col">Feature</th><th scope="col">Audit result</th></tr>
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
        <p>For <MathText tex="f(x) = w_1 x_1 + w_2 x_2 + w_3 g(x_1, x_2) + b" />, the solver varied all three weights and the intercept to look for <MathText tex="y_i f(x_i) \ge 1" /> for every observation, where <MathText tex="y" /> is <MathText tex="+1" /> for Class 1 and <MathText tex="-1" /> for Class 0. Any strict separator for a finite dataset can be scaled to meet this unit-margin constraint. An infeasible result means no coefficients satisfy it.</p>
      </details>
    </section>
    <section className="explanation" aria-labelledby="expressivity-heading">
      <h3 id="expressivity-heading">What if we kept adding new features?</h3>
      <p>One derived feature helped with concentric circles and XOR. What happens if we keep adding features? Could a richer representation separate the spirals and help us classify points we haven’t seen?</p>
    </section>
  </>
}
