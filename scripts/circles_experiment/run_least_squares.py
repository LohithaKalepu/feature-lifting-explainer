"""Fit the saved concentric-circle splits with unpenalized SVD least squares."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import contourpy
import numpy as np
import scipy
from scipy.linalg import svd
import sklearn
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from threadpoolctl import threadpool_limits


DATA_DIR = Path(__file__).resolve().parents[2] / "src/data"
SOURCE = DATA_DIR / "circles_polynomial_experiment.json"
OUTPUT = DATA_DIR / "circles_least_squares_experiment.json"
RANK_FACTORS = (0.1, 10.0)
RELATIVE_MSE_THRESHOLD = 0.05
ILL_CONDITIONED_THRESHOLD = 1e10
VERTEX_RELATIVE_TOLERANCE = 1e-10


def radial_features(points):
    return np.column_stack((points, (points ** 2).sum(axis=1)))


def measure(scores, targets, train, test):
    if not np.isfinite(scores).all():
        raise FloatingPointError("Non-finite decision scores")
    predicted = scores > 0
    correct = predicted == (targets > 0)
    squared = (scores - targets) ** 2
    if not np.isfinite(squared).all():
        raise FloatingPointError("Non-finite squared errors")
    train_accuracy = float(correct[train].mean())
    test_accuracy = float(correct[test].mean())
    return {"trainAccuracy": train_accuracy, "testAccuracy": test_accuracy,
            "generalizationGap": train_accuracy - test_accuracy,
            "trainMse": float(squared[train].mean()), "testMse": float(squared[test].mean()),
            "predictions": predicted.astype(int).tolist(), "correct": correct.tolist()}


def edge_vertices(path, axis, score):
    # Each marching-squares vertex lies on a grid edge. Refine on that
    # edge with the fitted score directly, retaining full float precision.
    grid = (path - axis[0]) / (axis[1] - axis[0])
    nearest = np.rint(grid)
    fixed = np.abs(grid - nearest).argmin(axis=1)
    varying = 1 - fixed
    rows = np.arange(len(path))
    lower = np.clip(np.floor(grid).astype(int), 0, len(axis) - 2)
    upper = lower.copy()
    upper[rows, varying] += 1
    lower[rows, fixed] = upper[rows, fixed] = nearest[rows, fixed].astype(int)
    low, high = axis[lower], axis[upper]
    low_scores, high_scores = score(low), score(high)
    if np.any((np.signbit(low_scores) == np.signbit(high_scores)) & (low_scores != 0) & (high_scores != 0)):
        raise RuntimeError("Contour vertex does not have a sign-changing edge")
    high[low_scores == 0] = low[low_scores == 0]
    low[high_scores == 0] = high[high_scores == 0]
    for _ in range(44):
        mid = (low + high) / 2
        same_sign = np.signbit(score(mid)) == np.signbit(low_scores)
        low[same_sign] = mid[same_sign]
        high[~same_sign] = mid[~same_sign]
    candidates = np.stack((low, high, (low + high) / 2), axis=1)
    residual = np.abs(score(candidates.reshape(-1, 2))).reshape(-1, 3)
    return candidates[rows, residual.argmin(axis=1)], float(np.max(np.abs(high - low)))


def boundary(axis, grid, lifted_features, weights, intercept):
    def score(points):
        return lifted_features(points) @ weights + intercept

    values = np.concatenate([score(grid[i:i + 8192]) for i in range(0, len(grid), 8192)])
    if not np.isfinite(values).all():
        raise FloatingPointError("Non-finite grid scores")
    scores = values.reshape((len(axis), len(axis)))
    paths = []
    length = vertex_residual = relative_residual = midpoint_residual = bracket_width = 0.0
    for path in contourpy.contour_generator(x=axis, y=axis, z=scores, name="serial").lines(0):
        vertices, width = edge_vertices(path, axis, score)
        terms = lifted_features(vertices) * weights
        residual = np.abs(score(vertices))
        scale = np.maximum(1, np.abs(terms).sum(axis=1) + abs(intercept))
        relative_residual = max(relative_residual, float(np.max(residual / scale)))
        vertex_residual = max(vertex_residual, float(np.max(residual)))
        bracket_width = max(bracket_width, width)
        mids = (vertices[1:] + vertices[:-1]) / 2
        midpoint_residual = max(midpoint_residual, float(np.max(np.abs(score(mids)))))
        length += float(np.linalg.norm(np.diff(vertices, axis=0), axis=1).sum())
        paths.append(vertices.tolist())

    result = {"status": "verified", "paths": paths, "pathCount": len(paths), "totalLength": length,
              "maxAbsoluteVertexScore": vertex_residual, "maxRelativeVertexScore": relative_residual,
              "maxRootBracketWidth": bracket_width, "maxAbsoluteSegmentMidpointScore": midpoint_residual}
    if relative_residual > VERTEX_RELATIVE_TOLERANCE or bracket_width > 1e-12:
        result.update(status="failed_verification", error="Contour residual or root bracket exceeded tolerance")
    return result


def fit(coordinates, targets, train, test, degree, axis, grid):
    if degree is None:
        lift = radial_features
    else:
        polynomial = PolynomialFeatures(degree=degree, include_bias=False).fit(coordinates[train])
        if polynomial.n_output_features_ != math.comb(degree + 2, 2) - 1:
            raise RuntimeError("Unexpected polynomial feature count")
        lift = polynomial.transform
    scaled = StandardScaler().fit(lift(coordinates[train]))

    def lifted_features(points):
        return scaled.transform(lift(points))

    features = lifted_features(coordinates)
    training = features[train]
    center = training.mean(axis=0)
    design = training - center
    y_mean = float(targets[train].mean())
    base_tolerance = np.finfo(float).eps * max(design.shape)
    u, singular, vh = svd(design, full_matrices=False, lapack_driver="gesdd")
    projected_target = u.T @ (targets[train] - y_mean)

    def solve(factor):
        kept = singular > factor * base_tolerance * singular[0]
        coefficients = vh[kept].T @ (projected_target[kept] / singular[kept])
        intercept = y_mean - center @ coefficients
        return coefficients, float(intercept), int(kept.sum())

    weights, intercept, rank = solve(1.0)
    scores = features @ weights + intercept
    metrics = measure(scores, targets, train, test)
    sensitivity = []
    for factor in RANK_FACTORS:
        alternative, offset, alternative_rank = solve(factor)
        alt_scores = features @ alternative + offset
        alt_metrics = measure(alt_scores, targets, train, test)
        sensitivity.append({
            "toleranceFactor": factor, "rank": alternative_rank,
            "trainAccuracy": alt_metrics["trainAccuracy"], "testAccuracy": alt_metrics["testAccuracy"],
            "trainMse": alt_metrics["trainMse"], "testMse": alt_metrics["testMse"],
            "changedTrainingPredictions": int(np.count_nonzero((scores[train] > 0) != (alt_scores[train] > 0))),
            "changedTestPredictions": int(np.count_nonzero((scores[test] > 0) != (alt_scores[test] > 0))),
        })
    condition = float(singular[0] / singular[rank - 1]) if rank else None
    sensitive = any(row["changedTestPredictions"] or
                    abs(row["testMse"] - metrics["testMse"]) > RELATIVE_MSE_THRESHOLD * max(metrics["testMse"], 1e-12)
                    for row in sensitivity)
    diagnostics = {"rank": rank, "rankToleranceRelative": base_tolerance,
                   "retainedConditionNumber": condition, "coefficientL2Norm": float(np.linalg.norm(weights)),
                   "illConditioned": condition is not None and condition >= ILL_CONDITIONED_THRESHOLD,
                   "rankSensitivity": sensitivity}
    try:
        contours = boundary(axis, grid, lifted_features, weights, intercept)
    except (RuntimeError, FloatingPointError, ValueError) as error:
        contours = {"status": "failed_verification", "error": str(error)}
    return {"status": "rank_sensitive" if sensitive else "rank_stable",
            "diagnostics": diagnostics, **metrics, "boundary": contours}


def run(source, source_hash):
    observations = source["observations"]
    coordinates = np.array([(point["x1"], point["x2"]) for point in observations])
    targets = 2 * np.array([point["label"] for point in observations]) - 1
    n = len(targets)
    splits = {}
    for split in source["splits"]:
        test = np.array(split["testIndices"])
        train = np.setdiff1d(np.arange(n), test)
        if len(train) != 210 or len(test) != 90 or np.count_nonzero(targets[test] > 0) != 45:
            raise ValueError("Unexpected saved split")
        splits[split["seed"]] = train, test
    main_seed = source["dataset"]["mainSplitSeed"]
    np.testing.assert_array_equal(splits[main_seed][1],
                                  [i for i, point in enumerate(observations) if point["split"] == "test"])
    domain = source["boundary"]
    if (domain["minX"], domain["maxX"]) != (domain["minY"], domain["maxY"]):
        raise ValueError("Expected equal fixed limits on both axes")
    axis = np.linspace(domain["minX"], domain["maxX"], domain["gridSize"])
    grid = np.column_stack([values.ravel() for values in np.meshgrid(axis, axis)])

    degrees = []
    for degree in [*range(1, 26), None]:
        fits = {}
        for seed, (train, test) in splits.items():
            try:
                fits[seed] = {"splitSeed": seed, **fit(coordinates, targets, train, test, degree, axis, grid)}
            except (np.linalg.LinAlgError, FloatingPointError) as error:
                fits[seed] = {"splitSeed": seed, "status": "failed", "error": str(error)}
        row = {"dimensions": math.comb(degree + 2, 2) - 1 if degree else 3, **fits[main_seed],
               "robustness": [record for seed, record in fits.items() if seed != main_seed]}
        print(f"{degree if degree else 'radial'}: " + ", ".join(f["status"] for f in fits.values()), flush=True)
        if degree is None:
            radial = row
        else:
            degrees.append({"degree": degree, **row})
    return {"schemaVersion": 1, "circlesInputSha256": source_hash,
            "dataset": source["dataset"], "observations": observations, "splits": source["splits"],
            "model": {"type": "unregularized least squares", "solver": "SVD (GESDD)",
                      "scaling": "train-only StandardScaler", "targetEncoding": [-1, 1],
                      "positiveClassRule": "score > 0", "rankCutoff": "float64 epsilon * max(n, D) * largest singular value",
                      "rankSensitivityFactors": RANK_FACTORS, "rankSensitivityRelativeMseThreshold": RELATIVE_MSE_THRESHOLD,
                      "illConditionedAt": ILL_CONDITIONED_THRESHOLD},
            "boundary": {key: domain[key] for key in ("minX", "maxX", "minY", "maxY", "gridSize")} |
                        {"relativeVertexScoreTolerance": VERTEX_RELATIVE_TOLERANCE, "rootBracketTolerance": 1e-12},
            "versions": {"numpy": np.__version__, "scipy": scipy.__version__,
                         "scikitLearn": sklearn.__version__, "contourpy": contourpy.__version__},
            "degrees": degrees, "radial": radial}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.resolve() != OUTPUT and args.output.resolve().is_relative_to(DATA_DIR):
        parser.error("Use the dedicated output file or a path outside src/data")
    raw = SOURCE.read_bytes()
    with threadpool_limits(limits=1):
        results = run(json.loads(raw), hashlib.sha256(raw).hexdigest())
    args.output.write_text(json.dumps(results, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
