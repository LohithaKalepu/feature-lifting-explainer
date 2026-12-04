# Unregularized least squares on the saved circles

Run from the repository root using the pinned Python environment in [the spiral experiment README](../spiral_experiment/README.md).

```sh
/tmp/cs375-spiral-venv/bin/python -B scripts/circles_experiment/run_least_squares.py
```

The command reads `src/data/circles_polynomial_experiment.json` and writes `src/data/circles_least_squares_experiment.json`. Use `--output /tmp/circles-ls-repeat.json` to write a second copy. The source hash, noisy coordinates, labels, and exact saved split assignments are included in the output. The solver uses one library thread. Numerical results, especially at high degrees, can depend on the platform and LAPACK implementation.

## Protocol

- Use the same complete monomial basis at degrees 1–25 and the same three-feature radial baseline, `(x1,x2,x1²+x2²)`. Fit StandardScaler exclusively on the training features. Encode Class 0 as −1 and Class 1 as +1.
- Center the scaled training features and training targets before solving. Restore the intercept as the mean training target minus the dot product of the training feature means and the fitted slopes. The basis excludes a constant feature. The fixed decision rule is Class 1 for score > 0 and Class 0 otherwise. MSE is averaged over squared errors between the raw signed score and the ±1 target.
- Use an economy SVD with the GESDD LAPACK driver. Retain singular values greater than `float64 epsilon × max(n, D) × largest singular value`, where D excludes the intercept. Solve by pseudoinverse using the retained singular vectors. This selects the minimum Euclidean norm of the standardized slopes among solutions of the retained system. Minimum norm and the numerical rank cutoff introduce an implicit preference without an explicit coefficient penalty.
- Report the effective rank of the centered slope design, the largest-to-smallest retained singular-value ratio, and the norm of the standardized slopes. A ratio of 10¹⁰ or more is flagged as ill-conditioned. Rerun the pseudoinverse with 0.1× and 10× the cutoff on the same training SVD as a sensitivity diagnostic. A changed held-out prediction or a relative held-out MSE change greater than 5% flags the default fit as rank-sensitive. These checks do not select a cutoff. Stability at these cutoffs alone cannot rule out sensitivity to new data or all numerical perturbations.
- Evaluate the actual fitted score on the same 513 × 513 original-coordinate grid as the circles logistic experiment. Extract separate zero-level paths and refine each vertex by bisection on its original sign-changing grid edge. Export at full float precision. Because high-degree scores can involve cancellation of large terms, require the residual relative to the sum of absolute score terms (floored at 1) to be at most 10⁻¹⁰, and verify root bracket width at most 10⁻¹² coordinate units. Record absolute residuals and midpoint scores as diagnostics. Segments approximate the zero set between verified vertices.

`degrees` and `radial` report the main split with additional split records under `robustness`. Accuracy and gap values are fractions, predictions align with the `observations` order, and `splits[].testIndices` specifies each holdout. MSE is an error in raw score units and does not represent a probability score.
