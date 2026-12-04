# Offline concentric-circle lifting experiment

Run from the repository root using the pinned Python environment from the [spiral experiment](../spiral_experiment/README.md).

```sh
/tmp/cs375-spiral-venv/bin/python -B scripts/circles_experiment/run_circles.py
```

The default output is `src/data/circles_polynomial_experiment.json`. Use `--output /tmp/circles-repeat.json` for a second copy. The experiment limits numerical library thread pools to one thread. Floating-point results may differ slightly across platforms.

## Dataset and protocol

- The 300 observations are balanced across two classes. Class 0 uses angles uniform on a full turn with radius `0.78 * sqrt(U)` for uniform `U` on [0, 1). Class 1 uses stratified angles with ±0.275 of an angular-bin width of uniform jitter and radii uniform on [2.05, 2.50]. Cartesian coordinates are `(r cos θ, r sin θ)` before noise. These are the geometry and radius ranges used in the explainer.
- Add independent zero-mean Gaussian noise with standard deviation 0.45 to each Cartesian coordinate using NumPy seed 375. The minimum clean radial gap is 1.27, about 2.82 coordinate standard deviations. The noise level was chosen from this geometry before fitting to allow some overlap. The noisy original-space coordinates and true labels are retained in the export.
- Every model uses the same stratified 210/90 split for a given seed, with seed 42 for the main split and seeds 43, 44, and 45 for the robustness check. The additional partitions reuse the same noisy sample.
- Fit complete polynomial degrees 1–25 and a radial quadratic baseline with features `(x1, x2, x1² + x2²)`. Fit the StandardScaler on the training feature matrix only. Both use logistic regression with an intercept, L-BFGS, a tolerance of `1e-9`, and a limit of 20,000 iterations. Run a fixed L2 sweep with C = 1 and C = 100. Feature counts exclude the intercept.
- Compute log loss directly from signed scores using stable `logaddexp`. Report convergence, warnings, and a gradient check of the fitted mean penalized objective. Keep fit and contour diagnostics visible in the export.
- Use the same contour convention as the spiral follow-up. Trace the fitted zero sets on a 513 × 513 grid with both axes fixed to [−4.25, 4.25], refine on grid edges, and check exact pipeline scores at the vertices. Total length is the sum of the exported segment lengths in original coordinate units. Length and path count depend on the domain, so compare circles models on this common grid. Contours approximate the zero set between vertices.

Each L2 condition has a `degrees` array and a `radial` record. Each record contains its main split and the other split records under `robustness`. Predictions and correctness align to `observations`, and `splits[].testIndices` gives explicit held-out membership for each seed. Accuracies and gaps are fractions. No frontend code reads this artifact.
