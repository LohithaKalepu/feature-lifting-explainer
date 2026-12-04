"""Compare regularization on the saved spiral sample and splits."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import warnings

import contourpy
import numpy as np
import scipy
import sklearn
from scipy.optimize import linprog
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from threadpoolctl import threadpool_limits

from run import DEFAULT_OUTPUT as POLYNOMIAL_EXPORT
from run import MAX_VERTEX_RESIDUAL, TEST_FRACTION, refine_vertices, split_indices


SPIRAL_AWARE_EXPORT = POLYNOMIAL_EXPORT.with_name("spiral_aware_experiment.json")
DEFAULT_OUTPUT = POLYNOMIAL_EXPORT.with_name("spiral_regularization_experiment.json")
DEGREES = range(1, 26)
GRADIENT_TOLERANCE = 1e-5
CERTIFICATE_TOLERANCE = 1e-8
LP_OPTIONS = {"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9}


def separation_diagnostic(features, labels, scores):
    """Look for a strict separator or a positive overlap certificate."""
    signs = 2 * labels - 1
    signed = signs[:, None] * np.column_stack((features, np.ones(len(labels))))
    margin = float(np.min(signs * scores))
    if margin > CERTIFICATE_TOLERANCE:
        return {"status": "strictly_separable", "witness": "fitted_scores", "minimumMargin": margin}

    # A positive convex combination of all signed design rows equaling zero
    # rules out any direction with nonnegative margins and one strict margin.
    n, variables = signed.shape
    dual_eq = np.vstack((signed.T, np.ones(n)))
    # Write q_i = u_i + t to maximize the smallest weight without an n×n identity.
    overlap = linprog(
        np.r_[np.zeros(n), -1],
        A_eq=np.column_stack((dual_eq, dual_eq.sum(axis=1))),
        b_eq=np.r_[np.zeros(variables), 1.0],
        bounds=(0, None), method="highs", options=LP_OPTIONS,
    )
    if overlap.success:
        minimum_weight = float(overlap.x[-1])
        weights = overlap.x[:-1] + minimum_weight
        residual = float(np.max(np.abs(dual_eq @ weights - np.r_[np.zeros(variables), 1.0])))
        if minimum_weight > CERTIFICATE_TOLERANCE and residual <= CERTIFICATE_TOLERANCE:
            return {"status": "overlap_supported", "minimumWeight": minimum_weight,
                    "maxAbsoluteCertificateResidual": residual}

    # Check a bounded max-margin problem for a strict witness independently
    # of the fitted iterate. A positive margin can be scaled arbitrarily.
    strict = linprog(
        np.r_[np.zeros(variables), -1],
        A_ub=np.column_stack((-signed, np.ones(n))), b_ub=np.zeros(n),
        bounds=[(-1, 1)] * variables + [(None, None)], method="highs", options=LP_OPTIONS,
    )
    if strict.success:
        margin = float(np.min(signed @ strict.x[:-1]))
        if margin > CERTIFICATE_TOLERANCE:
            return {"status": "strictly_separable", "witness": "lp", "minimumMargin": margin}
    return {"status": "unresolved", "overlapLpStatus": overlap.status, "strictLpStatus": strict.status,
            "detail": "Quasi-separation or near-overlap could not be ruled out."}


def refine_rounding_residuals(model, axis, interpolated, vertices):
    """High gradients may need more precision than the original nine decimals."""
    bad = np.abs(model.decision_function(vertices)) > MAX_VERTEX_RESIDUAL
    if not bad.any():
        return vertices

    rounded = vertices[bad]
    grid_positions = (interpolated[bad] - axis[0]) / (axis[1] - axis[0])
    fixed = np.abs(grid_positions - np.rint(grid_positions)).argmin(axis=1)
    rows = np.arange(len(rounded))
    fixed_values = axis[np.rint(grid_positions[rows, fixed]).astype(int)]
    # The original bisection interval and nine-decimal rounding together
    # contribute less than 1e-9 on this grid.
    low = np.maximum(rounded - 1e-9, axis[0])
    high = np.minimum(rounded + 1e-9, axis[-1])
    low[rows, fixed] = high[rows, fixed] = fixed_values
    low_scores = model.decision_function(low)
    high_scores = model.decision_function(high)
    bracketed = (np.signbit(low_scores) != np.signbit(high_scores)) | (low_scores == 0) | (high_scores == 0)
    high[low_scores == 0] = low[low_scores == 0]
    low[high_scores == 0] = high[high_scores == 0]
    for _ in range(28):
        mid = (low + high) / 2
        same_sign = np.signbit(model.decision_function(mid)) == np.signbit(low_scores)
        low[same_sign] = mid[same_sign]
        high[~same_sign] = mid[~same_sign]
    # Use the best of the last representable endpoints and their midpoint.
    candidates = np.stack((low, high, (low + high) / 2), axis=1)
    candidate_scores = np.abs(model.decision_function(candidates.reshape(-1, 2))).reshape(-1, 3)
    picked = candidates[rows, candidate_scores.argmin(axis=1)]
    rounded[bracketed] = picked[bracketed]
    vertices[bad] = rounded
    return vertices


def boundary_for_model(model, axis, degree, probe):
    # The fitted affine score can be evaluated on a tensor grid efficiently
    # after undoing the scaler. Verify against the actual fitted pipeline.
    poly = model.named_steps["polynomialfeatures"]
    scaler = model.named_steps["standardscaler"]
    clf = model.named_steps["logisticregression"]
    weights = clf.coef_[0] / scaler.scale_
    coefficients = np.zeros((degree + 1, degree + 1))
    coefficients[tuple(poly.powers_.T)] = weights
    coefficients[0, 0] = clf.intercept_[0] - weights @ scaler.mean_
    powers = np.polynomial.polynomial.polyvander(axis, degree)
    scores = powers @ coefficients.T @ powers.T  # row = x2, column = x1
    if not np.isfinite(scores).all():
        raise RuntimeError("The fitted score is not finite on the grid")

    rows, columns = probe
    samples = np.column_stack((axis[columns], axis[rows]))
    expected = model.decision_function(samples)
    np.testing.assert_allclose(scores[rows, columns], expected, rtol=1e-8, atol=1e-7)

    contours = []
    max_residual = max_midpoint_residual = total_length = 0.0
    generator = contourpy.contour_generator(x=axis, y=axis, z=scores, name="serial")
    for path in generator.lines(0):
        vertices = refine_vertices(model, path, axis, scores)
        vertices = refine_rounding_residuals(model, axis, path, vertices)
        if np.any(vertices < axis[0]) or np.any(vertices > axis[-1]):
            raise RuntimeError("Contour left the evaluation domain")
        scores_at_vertices = model.decision_function(vertices)
        midpoints = (vertices[1:] + vertices[:-1]) / 2
        scores_at_midpoints = model.decision_function(midpoints)
        if not np.isfinite(scores_at_vertices).all() or not np.isfinite(scores_at_midpoints).all():
            raise RuntimeError("Non-finite decision scores on the exported boundary")
        max_residual = max(max_residual, float(np.max(np.abs(scores_at_vertices))))
        max_midpoint_residual = max(max_midpoint_residual, float(np.max(np.abs(scores_at_midpoints))))
        total_length += float(np.linalg.norm(np.diff(vertices, axis=0), axis=1).sum())
        contours.append(vertices.tolist())
    if max_residual > MAX_VERTEX_RESIDUAL:
        raise RuntimeError(f"Contour vertex residual {max_residual:.6g} exceeds {MAX_VERTEX_RESIDUAL}")
    return {"status": "verified", "paths": contours, "pathCount": len(contours),
            "totalLength": total_length, "maxAbsoluteVertexScore": max_residual,
            "maxAbsoluteSegmentMidpointScore": max_midpoint_residual}


def evaluate(degree, coordinates, labels, train, test, options, axis, probe):
    model = make_pipeline(PolynomialFeatures(degree=degree, include_bias=False),
                          StandardScaler(), LogisticRegression(**options))
    caught = None
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        try:
            model.fit(coordinates[train], labels[train])
        except (ValueError, FloatingPointError, np.linalg.LinAlgError, RuntimeError) as error:
            caught = f"{type(error).__name__}: {error}"
    messages = [f"{entry.category.__name__}: {entry.message}" for entry in captured]
    if caught is not None:
        return {"status": "failed", "optimization": {"converged": False, "warnings": messages, "error": caught}}

    poly = model.named_steps["polynomialfeatures"]
    clf = model.named_steps["logisticregression"]
    scaler = model.named_steps["standardscaler"]
    dimensions = math.comb(degree + 2, 2) - 1
    if poly.n_output_features_ != dimensions or set(map(tuple, poly.powers_)) != {
        (total - j, j) for total in range(1, degree + 1) for j in range(total + 1)
    }:
        raise RuntimeError(f"Unexpected polynomial basis for degree {degree}")

    scores = model.decision_function(coordinates)
    parameter_arrays = (clf.coef_, clf.intercept_, scaler.mean_, scaler.scale_, scores)
    iterations = int(clf.n_iter_[0])
    flagged = any(issubclass(entry.category, (ConvergenceWarning, RuntimeWarning)) for entry in captured)
    converged = iterations < options["max_iter"] and not any(
        issubclass(entry.category, ConvergenceWarning) for entry in captured
    )
    diagnostics = {"converged": converged, "iterations": iterations, "warnings": messages}
    if not all(np.isfinite(values).all() for values in parameter_arrays):
        return {"status": "failed", "optimization": {**diagnostics, "error": "Non-finite parameters or scores"}}

    train_features = model[:-1].transform(coordinates[train])
    signs = 2 * labels - 1
    # Stable log loss with no probability clipping. Also check the gradient
    # of the actual average penalized objective at the reported solution.
    losses = np.logaddexp(0, -signs * scores)
    residual = -signs[train] * expit(-signs[train] * scores[train])
    weights = clf.coef_[0]
    gradient = (residual @ train_features) / len(train)
    unregularized = options["penalty"] is None
    if not unregularized:
        gradient += weights / (options["C"] * len(train))
    gradient_norm = float(max(np.max(np.abs(gradient)), abs(residual.mean())))
    diagnostics.update({"gradientInfinityNorm": gradient_norm, "weightL2Norm": float(np.linalg.norm(weights))})
    reasons = []
    if not converged:
        reasons.append("Optimizer did not converge")
    if flagged or gradient_norm > GRADIENT_TOLERANCE:
        reasons.append("Numerical warning or excessive objective gradient")
    if unregularized:
        separation = separation_diagnostic(train_features, labels[train], scores[train])
        diagnostics["separation"] = separation
        if separation["status"] == "strictly_separable":
            reasons.append("Strict training separation implies no finite unregularized MLE")
        elif separation["status"] == "unresolved":
            reasons.append("Finite unregularized MLE could not be established")

    predicted = model.predict(coordinates)
    np.testing.assert_array_equal(predicted, scores > 0)
    correct = predicted == labels
    train_accuracy = float(correct[train].mean())
    test_accuracy = float(correct[test].mean())
    try:
        boundary = boundary_for_model(model, axis, degree, probe)
    except (RuntimeError, AssertionError, ValueError, FloatingPointError) as error:
        boundary = {"status": "failed_verification", "error": str(error)}

    return {
        "status": "questionable" if reasons else "reliable",
        "notes": reasons,
        "optimization": diagnostics,
        "trainAccuracy": train_accuracy, "testAccuracy": test_accuracy,
        "generalizationGap": train_accuracy - test_accuracy,
        "trainLogLoss": float(losses[train].mean()), "testLogLoss": float(losses[test].mean()),
        "predictions": predicted.tolist(), "correct": correct.tolist(),
        "boundary": boundary,
    }


def run(original, source_hash):
    observations = original["observations"]
    coordinates = np.array([(point["x1"], point["x2"]) for point in observations])
    labels = np.array([point["label"] for point in observations])
    dataset = original["dataset"]
    if dataset["testFraction"] != TEST_FRACTION:
        raise ValueError("The saved split fraction differs from the shared split procedure")
    main_seed = dataset["mainSplitSeed"]
    splits = {seed: split_indices(labels, seed) for seed in [main_seed, *dataset["robustnessSplitSeeds"]]}
    np.testing.assert_array_equal(np.sort(splits[main_seed][1]),
                                  [index for index, point in enumerate(observations) if point["split"] == "test"])
    source_options = original["model"]
    options = {key: source_options[key] for key in ("solver", "penalty", "C", "fit_intercept", "max_iter", "tol")}
    conditions = [
        ("original", options),
        ("weak", {**options, "C": 100 * options["C"]}),
        # C is ignored with no penalty. Leaving the default value avoids a scikit-learn warning.
        ("unregularized", {**options, "penalty": None, "C": 1.0}),
    ]
    domain = original["boundary"]
    if (domain["minX"], domain["maxX"]) != (domain["minY"], domain["maxY"]):
        raise ValueError("The shared contour evaluator expects square bounds")
    axis = np.linspace(domain["minX"], domain["maxX"], domain["gridSize"])
    i, j = np.meshgrid(np.arange(0, len(axis), 16), np.arange(0, len(axis), 16))
    probe = i.ravel(), j.ravel()
    results = []
    for name, config in conditions:
        degree_results = []
        for degree in DEGREES:
            fits = []
            for seed, (train, test) in splits.items():
                fit = evaluate(degree, coordinates, labels, train, test, config, axis, probe)
                if name == "original" and degree <= len(original["degrees"]):
                    record = original["degrees"][degree - 1]
                    saved = record if seed == main_seed else next(
                        row for row in record["robustness"] if row["splitSeed"] == seed
                    )
                    for metric in ("trainAccuracy", "testAccuracy", "generalizationGap"):
                        if fit[metric] != saved[metric]:
                            raise RuntimeError(f"Original metric mismatch for {degree=} and {seed=}")
                    if seed == main_seed:
                        np.testing.assert_array_equal(fit["predictions"], saved["predictions"])
                fits.append({"splitSeed": seed, **fit})
            degree_results.append({"degree": degree, "dimensions": math.comb(degree + 2, 2) - 1,
                                   **fits[0], "robustness": fits[1:]})
            print(f"{name:13} degree {degree:2}: " + ", ".join(
                f"{row['splitSeed']}={row['status']}" for row in fits
            ), flush=True)
        results.append({"id": name, "model": {**config, "C": config["C"] if config["penalty"] else None},
                        "degrees": degree_results})
    return {
        "schemaVersion": 1, "polynomialInputSha256": source_hash,
        "dataset": dataset, "observations": observations,
        "boundary": {**domain, "coordinateDecimals": None, "precision": "nine decimals or full float precision"},
        "splits": [{"seed": seed, "testIndices": sorted(test.tolist())} for seed, (_, test) in splits.items()],
        "basis": source_options["basis"], "scaling": source_options["scaling"],
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikitLearn": sklearn.__version__,
                     "contourpy": contourpy.__version__},
        "diagnosticThresholds": {"gradientInfinityNorm": GRADIENT_TOLERANCE,
                                 "separationCertificate": CERTIFICATE_TOLERANCE},
        "conditions": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.output.resolve() in {POLYNOMIAL_EXPORT.resolve(), SPIRAL_AWARE_EXPORT.resolve()}:
        parser.error("Use a separate path for the regularization results")
    raw = POLYNOMIAL_EXPORT.read_bytes()
    with threadpool_limits(limits=1):
        results = run(json.loads(raw), hashlib.sha256(raw).hexdigest())
    args.output.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
