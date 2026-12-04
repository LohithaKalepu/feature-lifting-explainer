"""Fit and export a geometry-informed model using the saved polynomial splits."""

import argparse
import hashlib
import json
from pathlib import Path
import warnings

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from threadpoolctl import threadpool_limits

from run import DEFAULT_OUTPUT as POLYNOMIAL_EXPORT
from run import MAX_VERTEX_RESIDUAL, TEST_FRACTION, export_boundary, split_indices


DEFAULT_OUTPUT = POLYNOMIAL_EXPORT.with_name("spiral_aware_experiment.json")
RATE_BOUNDS = (0.0, 20.0)
RATE_GRID_SIZE = 401
RATE_TOLERANCE = 1e-10
ORIGIN_RADIUS = 0.05
BASELINE_DEGREES = (1, 9, 15)


def estimate_phase(training_coordinates):
    """Align the arms modulo pi using only their training coordinates."""
    x1, x2 = training_coordinates.T
    radius = np.hypot(x1, x2)
    outside_origin = radius >= ORIGIN_RADIUS
    angle = np.arctan2(x2[outside_origin], x1[outside_origin])
    radius = radius[outside_origin]
    if not len(radius):
        raise ValueError("Cannot estimate winding without observations outside the origin disk")

    def resultant(rate):
        return np.exp(2j * (angle - rate * radius)).mean()

    def loss(rate):
        return -abs(resultant(rate))

    grid = np.linspace(*RATE_BOUNDS, RATE_GRID_SIZE)
    best = int(np.argmin([loss(rate) for rate in grid]))
    interval = (grid[max(0, best - 1)], grid[min(len(grid) - 1, best + 1)])
    refined = minimize_scalar(loss, bounds=interval, method="bounded", options={"xatol": RATE_TOLERANCE})
    if not refined.success or not np.isfinite(refined.fun):
        raise RuntimeError(f"Winding rate refinement failed: {refined.message}")
    rate = float(min((grid[best], refined.x), key=loss))
    phase = float((np.angle(resultant(rate)) / 2) % np.pi)
    return rate, phase, float(abs(resultant(rate)))


def lift(coordinates, *, rate, phase):
    x1, x2 = coordinates.T
    radius = np.hypot(x1, x2)
    reference = rate * radius + phase
    # cos(theta - reference), with a continuous extension around the origin.
    z = (x1 * np.cos(reference) + x2 * np.sin(reference)) / np.maximum(radius, ORIGIN_RADIUS)
    return np.column_stack((coordinates, z))


def comparison_for_split(polynomial, seed):
    records = []
    for degree in polynomial["degrees"]:
        score = degree if degree["splitSeed"] == seed else next(
            result for result in degree["robustness"] if result["splitSeed"] == seed
        )
        records.append({
            "degree": degree["degree"], "dimensions": degree["dimensions"],
            "trainAccuracy": score["trainAccuracy"], "testAccuracy": score["testAccuracy"],
            "generalizationGapPp": 100 * score["generalizationGap"],
        })
    best_accuracy = max(record["testAccuracy"] for record in records)
    return {
        "referenceDegrees": [record for record in records if record["degree"] in BASELINE_DEGREES],
        "retrospectiveBestTest": [record for record in records if record["testAccuracy"] == best_accuracy],
    }


def fit_split(coordinates, labels, train, test, options):
    rate, phase, alignment = estimate_phase(coordinates[train])
    model = make_pipeline(
        FunctionTransformer(lift, kw_args={"rate": rate, "phase": phase}),
        StandardScaler(),
        LogisticRegression(**options),
    )
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        model.fit(coordinates[train], labels[train])
    scaler = model.named_steps["standardscaler"]
    classifier = model.named_steps["logisticregression"]
    iterations = int(classifier.n_iter_[0])
    messages = [f"{entry.category.__name__}: {entry.message}" for entry in captured]
    if iterations >= options["max_iter"] or any(
        issubclass(entry.category, (ConvergenceWarning, RuntimeWarning)) for entry in captured
    ):
        raise RuntimeError(f"Spiral-aware classifier did not converge cleanly: {messages}")

    weights = classifier.coef_[0] / scaler.scale_
    intercept = float(classifier.intercept_[0] - weights @ scaler.mean_)
    lifted = lift(coordinates, rate=rate, phase=phase)
    raw_scores = lifted @ weights + intercept
    predicted = model.predict(coordinates)
    np.testing.assert_allclose(raw_scores, model.decision_function(coordinates), rtol=0, atol=1e-10)
    np.testing.assert_array_equal(classifier.classes_[(raw_scores > 0).astype(int)], predicted)
    correct = predicted == labels
    train_accuracy = float(correct[train].mean())
    test_accuracy = float(correct[test].mean())
    fit = {
        "transformation": {"k": rate, "phi0": phase, "trainingAlignment": alignment},
        "preprocessing": {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()},
        "classifier": {"classes": classifier.classes_.tolist(), "weights": classifier.coef_[0].tolist(),
                       "intercept": float(classifier.intercept_[0]), "positiveClassRule": "score > 0"},
        # w1*x1 + w2*x2 + w3*z + b = 0 in the unscaled lifted coordinates.
        "liftedPlane": {"weights": weights.tolist(), "intercept": intercept},
        "dimensions": lifted.shape[1], "trainAccuracy": train_accuracy, "testAccuracy": test_accuracy,
        "generalizationGapPp": 100 * (train_accuracy - test_accuracy),
        "optimization": {"converged": True, "iterations": iterations, "warnings": messages},
    }
    return model, fit, lifted[:, 2], predicted, correct


def run(polynomial, input_sha256):
    observations = polynomial["observations"]
    coordinates = np.array([(point["x1"], point["x2"]) for point in observations])
    labels = np.array([point["label"] for point in observations])
    dataset = polynomial["dataset"]
    if dataset["testFraction"] != TEST_FRACTION:
        raise ValueError("The saved split fraction differs from the shared split procedure")
    options = {key: polynomial["model"][key] for key in (
        "solver", "penalty", "C", "fit_intercept", "max_iter", "tol",
    )}
    domain = polynomial["boundary"]
    if not (domain["minX"] == domain["minY"] and domain["maxX"] == domain["maxY"]):
        raise ValueError("The shared contour exporter expects the same limits on both axes")
    axis = np.linspace(domain["minX"], domain["maxX"], domain["gridSize"])
    grid = np.column_stack([values.ravel() for values in np.meshgrid(axis, axis)])

    fits = []
    for seed in [dataset["mainSplitSeed"], *dataset["robustnessSplitSeeds"]]:
        train, test = split_indices(labels, seed)
        membership = np.full(len(labels), "train", dtype="<U5")
        membership[test] = "test"
        if seed == dataset["mainSplitSeed"]:
            np.testing.assert_array_equal(membership, [point["split"] for point in observations])
        model, fit, heights, predicted, correct = fit_split(coordinates, labels, train, test, options)
        boundary = export_boundary(model, axis, grid)
        vertices = np.concatenate([np.asarray(path) for path in boundary["paths"]])
        transform = fit["transformation"]
        plane = fit["liftedPlane"]
        plane_scores = lift(vertices, rate=transform["k"], phase=transform["phi0"]) @ plane["weights"] + plane["intercept"]
        np.testing.assert_allclose(plane_scores, model.decision_function(vertices), rtol=0, atol=1e-10)
        if np.max(np.abs(plane_scores)) > MAX_VERTEX_RESIDUAL:
            raise RuntimeError("Projected boundary is inconsistent with the exported separating plane")

        fits.append({
            "splitSeed": seed, **fit, "boundary": boundary, "polynomialComparison": comparison_for_split(polynomial, seed),
            "observations": [
                {**point, "split": split, "z": z, "predictedLabel": prediction, "correct": is_correct}
                for point, split, z, prediction, is_correct in zip(
                    observations, membership.tolist(), heights.tolist(), predicted.tolist(), correct.tolist(),
                )
            ],
        })
        print(f"Seed {seed}: k={transform['k']:.6f}, phi0={transform['phi0']:.6f}, "
              f"train={fit['trainAccuracy']:.1%}, test={fit['testAccuracy']:.1%}", flush=True)
    return {
        "schemaVersion": 1, "polynomialInputSha256": input_sha256,
        "mainSplitSeed": dataset["mainSplitSeed"],
        "feature": {
            "mapping": ["x1", "x2", "z"], "formula": "(x1*cos(k*r+phi0)+x2*sin(k*r+phi0))/max(r,originRadius)",
            "center": [0, 0], "originRadius": ORIGIN_RADIUS, "rateBounds": RATE_BOUNDS,
            "rateGridSize": RATE_GRID_SIZE, "rateRefinementTolerance": RATE_TOLERANCE,
            "objective": "maximize abs(mean(exp(2i*(theta-k*r)))) on training coordinates outside the origin disk",
            "phaseConvention": "half the resultant argument modulo pi",
        },
        "model": {"scaling": "training-only StandardScaler", **options},
        "boundaryDomain": domain, "fits": fits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.output.resolve() == POLYNOMIAL_EXPORT.resolve():
        parser.error("The output must be separate from the polynomial export")
    original = POLYNOMIAL_EXPORT.read_bytes()
    with threadpool_limits(limits=1):
        results = run(json.loads(original), hashlib.sha256(original).hexdigest())
    args.output.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
