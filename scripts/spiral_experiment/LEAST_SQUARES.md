# Unregularized least squares on the saved spirals

Run from the repository root using the pinned Python environment in [README.md](README.md).

```sh
/tmp/cs375-spiral-venv/bin/python -B scripts/spiral_experiment/run_spiral_least_squares.py
```

The command creates `src/data/spiral_least_squares_experiment.json` and `src/data/spiral_aware_least_squares_experiment.json`. Pass `--output-directory` with an existing temporary directory to generate separate copies. The command reads the earlier polynomial and spiral-aware exports, records their hashes, and checks exact observation identity and split membership. The saved input coordinates are used directly. Floating-point results may depend on the platform and LAPACK implementation.

## Protocol

- For polynomial degrees 1–15, call the same [circles least-squares fitter](../circles_experiment/LEAST_SQUARES.md). Both model families encode the targets as −1 and +1, fit StandardScaler on training features only, and apply the sign rule with a zero score assigned to Class 0.
- For each spiral-aware split, rerun the existing [training-only phase estimator](SPIRAL_AWARE.md) and verify the parameters and lifted heights against the saved spiral-aware export. The lift keeps the origin fixed and attenuates the cosine inside radius 0.05. The classifier is fitted after lifting using only the training observations and their labels.
- Fit the centered slope design with an economy SVD. The relative cutoff is float64 epsilon times the larger of the sample and feature counts. Restore the intercept from the training means. The pseudoinverse selects a minimum-norm solution in the retained standardized feature space, which adds an implicit preference without a coefficient penalty. Check 0.1× and 10× cutoff sensitivity. A changed held-out prediction or a held-out MSE change above 5% flags rank sensitivity.
- Extract the actual score-zero contours on the original spiral grid, 513 × 513 over [−3.2, 3.2]². The shared contour routine verifies the relative vertex residual and the width of the sign-changing edge bracket. It records contour length and count on the fixed grid. Straight segments between vertices approximate the fitted contour. For the spiral-aware model, the script independently checks the unscaled plane against the standardized score, every predicted label, and all saved contour vertices.

The polynomial file includes shared observations and `degrees`, with extra split records under `robustness`. The spiral-aware file includes a `fits` array, one record per seed, with true and predicted class, original coordinates, derived height, and membership for each observation. Its `liftedPlane` describes `weights · (x1,x2,z) + intercept = 0` in unscaled coordinates. Accuracies and gaps are fractions, and MSE uses the raw ±1-target score. The four splits reuse one noisy sample.

## Chapter 6 display notes

The polynomial equations use symbolic coefficients in the original input coordinates. Affine standardization of the monomial columns can be absorbed into their weights and the intercept. The saved contours trace the fitted score’s zero set in those coordinates.

The main split uses the fitted spiral parameters k ≈ 5.6484 and φ₀ ≈ 1.2010. Exact parameters are in the spiral-aware export. For 0 < r < 0.05, multiply the displayed cosine by r/0.05. At the origin, the lifted height is zero. See [the circles fitting protocol](../circles_experiment/LEAST_SQUARES.md) for retained condition numbers and numerical rank diagnostics.
