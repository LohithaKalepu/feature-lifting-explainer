# Offline polynomial spiral experiment

This experiment asks how polynomial degree affects training and held-out accuracy for a linear classifier in lifted feature space. It is separate from the explainer’s Chapter 5 dataset and feasibility audit.

## Reproduce

Run from the repository root with Python 3.11.

```sh
python3.11 -m venv /tmp/cs375-spiral-venv
/tmp/cs375-spiral-venv/bin/python -m pip install -r scripts/spiral_experiment/requirements.txt
/tmp/cs375-spiral-venv/bin/python scripts/spiral_experiment/run.py
```

The default output is `src/data/spiral_polynomial_experiment.json`. Pass `--output /tmp/spiral-results.json` to write a separate copy. Dependencies are pinned and BLAS is limited to one thread. Small floating-point differences can occur across platforms.

## Protocol

- Start with the Chapter 5 geometry. At 150 equally spaced angles per arm from zero through 71π/16, use radius `r = 0.35 + 0.175θ` and coordinates `(x₁, x₂) = s·r·(cos θ, sin θ)`, with `s = +1` for Class 0 and `s = −1` for Class 1. Add independent Gaussian noise with mean zero and standard deviation 0.10 to each coordinate using NumPy seed 375. The export retains these noisy, unscaled input coordinates.
- Use a stratified 70/30 split with seed 42. The main split has 105 training and 45 test observations from each class. Repeat the same protocol with seeds 43, 44, and 45 to check sensitivity to the split. Each split uses the same indices at every degree.
- For degrees 1–15, include every monomial of total degree 1 through the selected degree. The script checks the exponent set and the dimension formula. Standardize those lifted features using training-set means and scales. Fit logistic regression with an intercept, L2 regularization at `C = 1`, and L-BFGS with a tolerance of `1e-9` and at most 20,000 iterations. The settings and seeds are fixed for all degrees. The script records fit warnings and iterations and aborts on convergence or numerical failures.
- Evaluate each main-split model's decision score on a 513 × 513 grid over `[−3.2, 3.2]²`. Trace score-zero paths with marching squares and refine each vertex on its grid edge by evaluating the fitted pipeline. Export each path separately in the original coordinates. The script checks the residual after rounding to nine decimals and reports the largest absolute score at segment midpoints as a measure of polyline approximation.

## JSON contract

- `observations` is the stable observation order. Each record contains its ID, original-space input coordinates, class label, and main-split membership.
- `degrees` is sorted from 1 through 15. Each record contains its feature count, main-split accuracies and gap (all fractions), optimizer diagnostics, per-observation predictions and correctness in observation order, and the additional split metrics.
- `degrees[].boundary.paths` contains separate polylines of `[x₁, x₂]` vertices. Some contours may close within the domain and others may end at its edges. A frontend should draw each path independently. Segments approximate the contour between verified vertices.
- Top-level metadata records the seeds, feature and model settings, contour domain and tolerance, and library versions.

The extra splits reuse the same 300 observations, so they show sensitivity to the partition of this particular sample. The results describe the selected noise level, geometry, and regularization configuration.
