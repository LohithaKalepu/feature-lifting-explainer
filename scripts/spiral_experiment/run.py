"""Train the offline polynomial spiral experiment and export its fitted contours."""

import argparse
import json
import warnings
from pathlib import Path

import contourpy
import numpy as np
import scipy
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from threadpoolctl import threadpool_limits


DATA_SEED = 375
SPLIT_SEEDS = (42, 43, 44, 45)
SAMPLES_PER_ARM = 150
TEST_FRACTION = 0.30
NOISE_SD = 0.10
ANGLE_MAX = 71 * np.pi / 16
RADIUS_START = 0.35
RADIUS_SLOPE = 0.175
DEGREES = range(1, 16)
GRID_BOUNDS = (-3.2, 3.2)
GRID_SIZE = 513
BOUNDARY_PRECISION = 9
MAX_VERTEX_RESIDUAL = 1e-5
MODEL_OPTIONS = {
    "solver": "lbfgs",
    "penalty": "l2",
    "C": 1.0,
    "fit_intercept": True,
    "max_iter": 20000,
    "tol": 1e-9,
}
DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / "src/data/spiral_polynomial_experiment.json"


def generate_observations():
    angle = np.linspace(0, ANGLE_MAX, SAMPLES_PER_ARM)
    radius = RADIUS_START + RADIUS_SLOPE * angle
    arm = radius[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    clean = np.vstack((arm, -arm))
    noise = np.random.default_rng(DATA_SEED).normal(0, NOISE_SD, size=clean.shape)
    labels = np.repeat((0, 1), SAMPLES_PER_ARM)
    return clean + noise, labels


def split_indices(labels, seed):
    train, test = train_test_split(
        np.arange(len(labels)), test_size=TEST_FRACTION, random_state=seed, stratify=labels
    )
    if not np.array_equal(np.sort(np.concatenate((train, test))), np.arange(len(labels))):
        raise RuntimeError("Split does not partition the data")
    for indices in (train, test):
        if np.bincount(labels[indices]).tolist() != [len(indices) // 2] * 2:
            raise RuntimeError("Split is not class-balanced")
    return train, test


def fit_model(degree, coordinates, labels, train, seed):
    model = make_pipeline(
        PolynomialFeatures(degree=degree, include_bias=False),
        StandardScaler(),
        LogisticRegression(**MODEL_OPTIONS),
    )
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        model.fit(coordinates[train], labels[train])

    polynomial, scaler, classifier = model.steps[0][1], model.steps[1][1], model.steps[2][1]
    expected_powers = {(total - y, y) for total in range(1, degree + 1) for y in range(total + 1)}
    expected_count = (degree + 1) * (degree + 2) // 2 - 1
    if polynomial.n_output_features_ != expected_count or set(map(tuple, polynomial.powers_)) != expected_powers:
        raise RuntimeError(f"Incomplete polynomial basis at degree {degree}")

    iterations = int(classifier.n_iter_[0])
    finite = all(np.isfinite(values).all() for values in (
        scaler.mean_, scaler.scale_, classifier.coef_, classifier.intercept_,
    ))
    messages = [f"{entry.category.__name__}: {entry.message}" for entry in captured]
    if not finite or iterations >= MODEL_OPTIONS["max_iter"] or any(
        issubclass(entry.category, (ConvergenceWarning, RuntimeWarning)) for entry in captured
    ):
        raise RuntimeError(f"Model verification failed, split {seed}, degree {degree}: {messages}")
    return model, expected_count, {"converged": True, "iterations": iterations, "warnings": messages}


def refine_vertices(model, points, axis, grid_scores):
    # Marching squares places each vertex on a grid edge using linear
    # interpolation. Bisect that same edge with the fitted model's actual score.
    grid_positions = (points - axis[0]) / (axis[1] - axis[0])
    nearest = np.rint(grid_positions)
    fixed = np.abs(grid_positions - nearest).argmin(axis=1)
    varying = 1 - fixed
    rows = np.arange(len(points))
    lower = np.clip(np.floor(grid_positions).astype(int), 0, len(axis) - 2)
    upper = lower.copy()
    upper[rows, varying] += 1
    lower[rows, fixed] = nearest[rows, fixed].astype(int)
    upper[rows, fixed] = lower[rows, fixed]
    low_scores = grid_scores[lower[:, 1], lower[:, 0]]
    high_scores = grid_scores[upper[:, 1], upper[:, 0]]
    if np.any((np.signbit(low_scores) == np.signbit(high_scores)) & (low_scores != 0) & (high_scores != 0)):
        raise RuntimeError("A contour vertex did not land on a sign-changing grid edge")

    low = axis[lower]
    high = axis[upper]
    high[low_scores == 0] = low[low_scores == 0]
    low[high_scores == 0] = high[high_scores == 0]
    for _ in range(28):
        mid = (low + high) / 2
        scores = model.decision_function(mid)
        same_sign = np.signbit(scores) == np.signbit(low_scores)
        low[same_sign] = mid[same_sign]
        high[~same_sign] = mid[~same_sign]
    return np.round((low + high) / 2, BOUNDARY_PRECISION)


def export_boundary(model, axis, grid):
    flat_scores = np.concatenate([
        model.decision_function(grid[start:start + 8192])
        for start in range(0, len(grid), 8192)
    ])
    if not np.isfinite(flat_scores).all():
        raise RuntimeError("Non-finite decision scores on the contour grid")
    scores = flat_scores.reshape((len(axis), len(axis)))
    generator = contourpy.contour_generator(x=axis, y=axis, z=scores, name="serial")
    contours = []
    max_residual = max_midpoint_residual = 0.0
    for path in generator.lines(0):
        vertices = refine_vertices(model, path, axis, scores)
        if np.any(vertices < axis[0]) or np.any(vertices > axis[-1]):
            raise RuntimeError("Contour left the original coordinate domain")
        max_residual = max(max_residual, float(np.max(np.abs(model.decision_function(vertices)))))
        midpoints = (vertices[1:] + vertices[:-1]) / 2
        max_midpoint_residual = max(
            max_midpoint_residual, float(np.max(np.abs(model.decision_function(midpoints))))
        )
        contours.append(vertices.tolist())
    if max_residual > MAX_VERTEX_RESIDUAL:
        raise RuntimeError(f"Exported contour vertex residual exceeds tolerance: {max_residual}")
    return {
        "paths": contours,
        "maxAbsoluteVertexScore": max_residual,
        "maxAbsoluteSegmentMidpointScore": max_midpoint_residual,
    }


def run():
    coordinates, labels = generate_observations()
    if not np.all((coordinates > GRID_BOUNDS[0]) & (coordinates < GRID_BOUNDS[1])):
        raise RuntimeError("Contour domain does not contain every observation")
    splits = {seed: split_indices(labels, seed) for seed in SPLIT_SEEDS}
    axis = np.linspace(*GRID_BOUNDS, GRID_SIZE)
    grid = np.column_stack([values.ravel() for values in np.meshgrid(axis, axis)])
    main_train, _ = splits[SPLIT_SEEDS[0]]
    train_membership = set(main_train.tolist())
    observations = [
        {"id": f"poly-spiral-{label}-{index % SAMPLES_PER_ARM}", "x1": x1, "x2": x2,
         "label": int(label), "split": "train" if index in train_membership else "test"}
        for index, ((x1, x2), label) in enumerate(zip(coordinates.tolist(), labels))
    ]
    degrees = []
    for degree in DEGREES:
        for seed, (train, test) in splits.items():
            model, dimensions, optimization = fit_model(degree, coordinates, labels, train, seed)
            predicted = model.predict(coordinates)
            correct = predicted == labels
            train_accuracy = float(correct[train].mean())
            test_accuracy = float(correct[test].mean())
            metrics = {
                "splitSeed": seed, "trainAccuracy": train_accuracy, "testAccuracy": test_accuracy,
                "generalizationGap": train_accuracy - test_accuracy, "optimization": optimization,
            }
            if seed == SPLIT_SEEDS[0]:
                degrees.append({
                    "degree": degree, "dimensions": dimensions, **metrics,
                    "predictions": predicted.tolist(), "correct": correct.tolist(),
                    "boundary": export_boundary(model, axis, grid), "robustness": [],
                })
            else:
                degrees[-1]["robustness"].append(metrics)
        print(f"Verified degree {degree:2d} ({dimensions:3d} features) on {len(splits)} fixed splits", flush=True)

    return {
        "schemaVersion": 1,
        "dataset": {
            "geometry": "Chapter 5 spiral arms with independent Gaussian noise",
            "samplesPerArm": SAMPLES_PER_ARM, "dataSeed": DATA_SEED, "noiseStdDev": NOISE_SD,
            "angleMin": 0, "angleMax": ANGLE_MAX, "radiusStart": RADIUS_START, "radiusSlope": RADIUS_SLOPE,
            "testFraction": TEST_FRACTION, "mainSplitSeed": SPLIT_SEEDS[0],
            "robustnessSplitSeeds": list(SPLIT_SEEDS[1:]),
        },
        "model": {"basis": "all monomials of total degree 1 through d", "scaling": "training-only StandardScaler",
                  **MODEL_OPTIONS},
        "boundary": {"minX": GRID_BOUNDS[0], "maxX": GRID_BOUNDS[1],
                     "minY": GRID_BOUNDS[0], "maxY": GRID_BOUNDS[1], "gridSize": GRID_SIZE,
                     "coordinateDecimals": BOUNDARY_PRECISION, "vertexScoreTolerance": MAX_VERTEX_RESIDUAL},
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikitLearn": sklearn.__version__,
                     "contourpy": contourpy.__version__},
        "observations": observations,
        "degrees": degrees,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        results = run()
    args.output.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
