# Polynomial degree and regularization follow-up

This offline experiment reads the existing polynomial export and runs on its exact 300 observations. The original experiments and their exports are left intact. The main split is seed 42, and seeds 43, 44, and 45 are the additional splits. Each uses 210 training and 90 held-out observations. The script checks saved main-split membership and checks the original condition against saved predictions and accuracy metrics at degrees 1–15.

## Reproduce

Use the pinned Python environment in [README.md](README.md). From the repository root, run:

```sh
/tmp/cs375-spiral-venv/bin/python -B scripts/spiral_experiment/run_regularization.py
```

The default output is `src/data/spiral_regularization_experiment.json`. Use `--output /tmp/spiral-regularization-repeat.json` to verify a second export. The script limits library thread pools to one thread. Small floating-point differences are possible across platforms.

## Protocol

All three conditions fit logistic regression with an intercept and L-BFGS (`max_iter=20000`, `tol=1e-9)). Degrees 1–25 use every monomial through the selected total degree, excluding the constant term. StandardScaler is fitted only on the training polynomial features. The settings were fixed before reading the new held-out scores.

| Condition | Penalty | C |
| --- | --- | --- |
| Original | L2 | 1 |
| Weak | L2 | 100 |
| Unregularized | None | Not applicable |

Log loss is calculated directly from the signed decision score using `logaddexp(0, -signed_score)`. It remains finite for extreme finite scores and avoids clipping confidently wrong predictions. Gaps are training accuracy minus test accuracy, stored as fractions.

## Diagnostics and export

- Each condition has a `degrees` array matching the main-split structure used by Chapter 6, with additional split records under `robustness`. Predictions and correctness arrays align with the top-level `observations` order. `splits[].testIndices` records holdout membership for each split.
- Every fit records optimizer convergence, warnings, the largest absolute component of the mean penalized objective gradient, and the fitted weight norm. Non-finite or failed fits are marked `failed`, and fits with optimizer or numerical concerns are marked `questionable`. A gradient norm above 10⁻⁵ triggers a warning flag.
- For unregularized fits, a positive minimum signed training score directly establishes strict separation. Otherwise, a training-only linear program searches for a positive convex combination of the signed design rows equal to zero. A validated positive overlap certificate rules out a separating direction numerically. If that check fails, a bounded max-margin linear program tries to find a strict separator. Strict separation or an unresolved check marks the fit questionable. Strict separation means the likelihood supremum has no finite maximizer. Stored metrics in this case describe the returned optimizer iterate, including its confidence and boundary when verifiable.
- The fitted score is evaluated on the same 513 × 513 original-coordinate grid for every split. A tensor evaluation uses the fitted coefficients after undoing standardization and is checked against the pipeline scores at 1,089 grid locations. The shared marching-squares refinement uses the actual pipeline along grid edges. Vertices that need additional precision are refined again using the pipeline. The export checks an absolute vertex score tolerance of 10⁻⁵ and reports the largest segment-midpoint residual. Any unsuccessful boundary verification is recorded per fit. Contours approximate the fitted zero set between checked vertices.
- `pathCount` and `totalLength` summarize contour geometry in the fixed square. Longer contours indicate more boundary length in that domain. Path count and length describe different geometric properties and can vary with the plot domain and grid.

Comparing the additional splits checks sensitivity to partitioning the same noisy sample. The results do not estimate variability across independently generated datasets.
