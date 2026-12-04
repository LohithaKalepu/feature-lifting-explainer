# Spiral-aware feature experiment

The experiment reads `src/data/spiral_polynomial_experiment.json` in place and writes a separate `src/data/spiral_aware_experiment.json`. Use the pinned environment in [README.md](README.md), then run from the repository root.

```sh
/tmp/cs375-spiral-venv/bin/python -B scripts/spiral_experiment/run_spiral_aware.py
```

Use `--output /tmp/spiral-aware-repeat.json` for a second copy. The command checks the main split against the saved membership and reconstructs the other three splits with the original splitter and seeds. It reads the saved coordinates and labels without generating observations.

## Feature and fitting

An ideal Archimedean arm has radius affine in its unwrapped angle. Rearranging gives angle affine in radius, with wrapped angle differing by multiples of 2π. The opposite arm adds π. This motivates the lifted representation (x₁, x₂, z), where r = hypot(x₁, x₂), θ = atan2(x₂, x₁), and z = cos(θ − kr − φ₀). The cosine puts points on opposite ideal arms near opposite values.

The origin and family of curves are explicit prior assumptions. The generator’s numerical winding rate and phase are excluded from estimation. For each split, the script maximizes the magnitude of the mean of exp(2i(θ − kr)) on training coordinates with r ≥ 0.05. Doubling the angle aligns the two arms modulo π. The search evaluates 401 equally spaced rates from 0 to 20 radians per coordinate unit, then refines within the neighboring grid interval around the best rate using a bounded scalar minimizer with x tolerance 10⁻¹⁰. The phase is half the argument of the resulting mean, reduced modulo π. Either phase representative can flip the sign of z, which the classifier can absorb in its weight.

To handle the origin, the implementation computes the cosine by a dot product and divides by max(r, 0.05). This is equivalent to the cosine for r ≥ 0.05 and attenuates it by r/0.05 inside that disk. The origin maps to z = 0 continuously. The radius is a fixed numerical convention in original coordinate units.

After lifting, each fit uses the same training-only standardization, L-BFGS solver, and L2 logistic regression configuration as its polynomial baseline. Labels enter the logistic fit only on the training split. The held-out observations are used for evaluation. The retrospective best polynomial result is the highest saved test accuracy for that split, including all tied degrees.

## Export contract and checks

Each record in `fits` includes the split seed, fitted geometry, standardization means and scales in (x₁, x₂, z) order, standardized classifier coefficients, unscaled plane, metrics, and per-observation records in the original order. Accuracy fields are fractions and `generalizationGapPp` is in percentage points. For the unscaled plane, evaluate the dot product of `liftedPlane.weights` and (x₁, x₂, z), then add `liftedPlane.intercept`. A positive score predicts the second saved class. At zero, scikit-learn selects the first class.

The shared contour exporter evaluates the actual fitted pipeline on the original 513 × 513 grid, traces each disconnected path separately, and refines vertices on grid edges. The script verifies that the unscaled plane reproduces the pipeline scores and predictions and that the exported vertices lie on its zero set within the documented tolerance. Straight segments between vertices approximate the true curve.

The feature uses a stronger inductive bias than the generic polynomial basis. This experiment tests a shared center, an approximately linear angle–radius relationship, and a half-turn arm offset. The four splits reuse the same noisy observations, so they measure partition sensitivity within one dataset. Different centers, winding laws, or unrelated patterns can change the result.
