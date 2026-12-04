"""Fit the offline concentric-circle polynomial and radial experiments."""

import argparse
import json
import math
from pathlib import Path
import sys
import warnings

import contourpy
import numpy as np
import scipy
import sklearn
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from threadpoolctl import threadpool_limits

# Reuse the spiral experiment's diagnostics without changing its source.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spiral_experiment"))
from run_regularization import DEGREES, GRADIENT_TOLERANCE, evaluate  # noqa: E402
from run import (  # noqa: E402
    GRID_SIZE, MAX_VERTEX_RESIDUAL, MODEL_OPTIONS, SPLIT_SEEDS, TEST_FRACTION,
    export_boundary, split_indices,
)


OUTPUT = Path(__file__).resolve().parents[2] / "src/data/circles_polynomial_experiment.json"
DATA_SEED = 375
POINTS_PER_CLASS = 150
INNER_RADIUS = 0.78
OUTER_RANGE = (2.05, 2.50)
NOISE_SD = 0.45
LIMIT = 4.25


def generate():
    rng = np.random.default_rng(DATA_SEED)
    inner_angle = rng.uniform(0, 2 * np.pi, POINTS_PER_CLASS)
    inner_radius = INNER_RADIUS * np.sqrt(rng.random(POINTS_PER_CLASS))
    outer_angle = (np.arange(POINTS_PER_CLASS) + rng.uniform(-0.275, 0.275, POINTS_PER_CLASS))
    outer_angle *= 2 * np.pi / POINTS_PER_CLASS
    outer_radius = rng.uniform(*OUTER_RANGE, POINTS_PER_CLASS)
    angles = np.concatenate((inner_angle, outer_angle))
    radii = np.concatenate((inner_radius, outer_radius))
    clean = radii[:, None] * np.column_stack((np.cos(angles), np.sin(angles)))
    noise = rng.normal(0, NOISE_SD, clean.shape)
    return clean + noise, np.repeat((0, 1), POINTS_PER_CLASS)


def radial_features(coordinates):
    return np.column_stack((coordinates, (coordinates ** 2).sum(axis=1)))


def evaluate_radial(coordinates, labels, train, test, options, axis, grid):
    model = make_pipeline(FunctionTransformer(radial_features), StandardScaler(), LogisticRegression(**options))
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        try:
            model.fit(coordinates[train], labels[train])
        except (ValueError, RuntimeError, FloatingPointError, np.linalg.LinAlgError) as error:
            return {"status": "failed", "optimization": {
                "converged": False, "warnings": [str(w.message) for w in captured], "error": str(error),
            }}

    classifier = model.named_steps["logisticregression"]
    scaler = model.named_steps["standardscaler"]
    iterations = int(classifier.n_iter_[0])
    converged = iterations < options["max_iter"] and not any(
        issubclass(w.category, ConvergenceWarning) for w in captured
    )
    diagnostics = {"converged": converged, "iterations": iterations,
                   "warnings": [f"{w.category.__name__}: {w.message}" for w in captured]}
    scores = model.decision_function(coordinates)
    weights = classifier.coef_[0]
    if not all(np.isfinite(values).all() for values in (scores, weights, scaler.mean_, scaler.scale_)):
        return {"status": "failed", "optimization": {**diagnostics, "error": "Non-finite scores or fit parameters"}}
    signs = 2 * labels - 1
    residual = -signs[train] * expit(-signs[train] * scores[train])
    gradient = (residual @ model[:-1].transform(coordinates[train]) + weights / options["C"]) / len(train)
    gradient_norm = float(max(np.max(np.abs(gradient)), abs(residual.mean())))
    diagnostics.update({"gradientInfinityNorm": gradient_norm, "weightL2Norm": float(np.linalg.norm(weights))})
    notes = []
    if not converged:
        notes.append("Optimizer did not converge")
    if gradient_norm > GRADIENT_TOLERANCE or any(issubclass(w.category, RuntimeWarning) for w in captured):
        notes.append("Numerical warning or excessive objective gradient")

    predicted = model.predict(coordinates)
    np.testing.assert_array_equal(predicted, scores > 0)
    correct = predicted == labels
    losses = np.logaddexp(0, -signs * scores)
    train_accuracy = float(correct[train].mean())
    test_accuracy = float(correct[test].mean())
    try:
        boundary = export_boundary(model, axis, grid)
        paths = boundary["paths"]
        length = sum(float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum()) for path in paths)
        boundary.update(status="verified", pathCount=len(paths), totalLength=length)
    except (RuntimeError, ValueError, FloatingPointError) as error:
        boundary = {"status": "failed_verification", "error": str(error)}
    return {"status": "questionable" if notes else "reliable", "notes": notes, "optimization": diagnostics,
            "trainAccuracy": train_accuracy, "testAccuracy": test_accuracy,
            "generalizationGap": train_accuracy - test_accuracy,
            "trainLogLoss": float(losses[train].mean()), "testLogLoss": float(losses[test].mean()),
            "predictions": predicted.tolist(), "correct": correct.tolist(), "boundary": boundary}


def run():
    coordinates, labels = generate()
    if not np.all(np.abs(coordinates) < LIMIT):
        raise RuntimeError("Fixed plot limits must contain all observations")
    splits = {seed: split_indices(labels, seed) for seed in SPLIT_SEEDS}
    main_seed = SPLIT_SEEDS[0]
    main_test = set(splits[main_seed][1])
    observations = [
        {"id": f"circle-experiment-{i}", "x1": coords[0], "x2": coords[1], "label": int(label),
         "split": "test" if i in main_test else "train"}
        for i, (coords, label) in enumerate(zip(coordinates.tolist(), labels))
    ]
    axis = np.linspace(-LIMIT, LIMIT, GRID_SIZE)
    grid = np.column_stack([values.ravel() for values in np.meshgrid(axis, axis)])
    i, j = np.meshgrid(np.arange(0, len(axis), 16), np.arange(0, len(axis), 16))
    probe = i.ravel(), j.ravel()
    results = []
    for name, c in (("original", 1.0), ("weak", 100.0)):
        options = {**MODEL_OPTIONS, "C": c}
        models = []
        for degree in DEGREES:
            fits = [
                {"splitSeed": seed, **evaluate(degree, coordinates, labels, train, test, options, axis, probe)}
                for seed, (train, test) in splits.items()
            ]
            models.append({"degree": degree, "dimensions": math.comb(degree + 2, 2) - 1,
                           **fits[0], "robustness": fits[1:]})
            print(f"{name} degree {degree}: " + ", ".join(fit["status"] for fit in fits), flush=True)
        radial = [
            {"splitSeed": seed, **evaluate_radial(coordinates, labels, train, test, options, axis, grid)}
            for seed, (train, test) in splits.items()
        ]
        results.append({"id": name, "model": options, "degrees": models,
                        "radial": {"dimensions": 3, **radial[0], "robustness": radial[1:]}})
        print(f"{name} radial: " + ", ".join(fit["status"] for fit in radial), flush=True)
    return {
        "schemaVersion": 1,
        "dataset": {"id": "concentric-circles-noisy", "dataSeed": DATA_SEED, "samplesPerClass": POINTS_PER_CLASS,
                    "innerRadiusMax": INNER_RADIUS, "outerRadiusRange": OUTER_RANGE,
                    "noiseDistribution": "independent zero-mean Gaussian per coordinate", "noiseStdDev": NOISE_SD,
                    "testFraction": TEST_FRACTION, "mainSplitSeed": main_seed,
                    "robustnessSplitSeeds": list(SPLIT_SEEDS[1:])},
        "observations": observations,
        "splits": [{"seed": seed, "testIndices": sorted(test.tolist())} for seed, (_, test) in splits.items()],
        "basis": "all monomials of total degree 1 through d; radial baseline (x1, x2, x1^2 + x2^2)",
        "scaling": "training-only StandardScaler",
        "boundary": {"minX": -LIMIT, "maxX": LIMIT, "minY": -LIMIT, "maxY": LIMIT,
                     "gridSize": GRID_SIZE, "vertexScoreTolerance": MAX_VERTEX_RESIDUAL},
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikitLearn": sklearn.__version__,
                     "contourpy": contourpy.__version__},
        "conditions": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.resolve().name.startswith("spiral"):
        parser.error("Use a separate circles export path")
    with threadpool_limits(limits=1):
        results = run()
    args.output.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
