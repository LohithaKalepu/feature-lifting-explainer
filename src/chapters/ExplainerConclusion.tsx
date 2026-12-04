export function ExplainerConclusion() {
  return <section className="explanation" aria-labelledby="explainer-conclusion-heading">
    <h3 id="explainer-conclusion-heading">What Did We Learn?</h3>
    <p>The lifts we explored kept the original coordinates and added derived features. In the lifted space, a linear classifier could produce a nonlinear boundary when viewed in the original space.</p>
    <p>More features give a linear classifier more flexibility. That can improve classification when the current representation misses a useful pattern. Excessive flexibility can also lead to overfitting and lower accuracy on unseen data. A feature that captures the data’s structure can make the same problem easier to learn.</p>
    <p className="chapter-handoff"><strong>The power of feature lifting lies in finding a representation that makes the underlying structure easier to learn.</strong></p>
  </section>
}
