"""Evaluate saved spiral observations with the circles least-squares protocol."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import contourpy
import numpy as np
import scipy
from scipy.linalg import svd
import sklearn
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from run import DEFAULT_OUTPUT as POLYNOMIAL_SOURCE
from run import TEST_FRACTION, split_indices
from run_spiral_aware import DEFAULT_OUTPUT as SPIRAL_AWARE_SOURCE
from run_spiral_aware import ORIGIN_RADIUS, estimate_phase, lift

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "circles_experiment"))
from run_least_squares import (  # noqa: E402
    ILL_CONDITIONED_THRESHOLD, RANK_FACTORS, RELATIVE_MSE_THRESHOLD,
    VERTEX_RELATIVE_TOLERANCE, boundary, fit, measure,
)


def fit_spiral_aware(coordinates, targets, train, test, axis, grid, saved_fit):
    rate, phase, alignment = estimate_phase(coordinates[train])
    transformation = {"k": rate, "phi0": phase, "trainingAlignment": alignment}
    np.testing.assert_allclose(
        list(transformation.values()), [saved_fit["transformation"][key] for key in transformation],
        rtol=0, atol=1e-12,
    )

    lifted = lift(coordinates, rate=rate, phase=phase)
    np.testing.assert_allclose(lifted[:, 2], [point["z"] for point in saved_fit["observations"]], rtol=0, atol=1e-12)
    scaler = StandardScaler().fit(lifted[train])

    def features(points):
        return scaler.transform(lift(points, rate=rate, phase=phase))

    scaled = scaler.transform(lifted)
    center = scaled[train].mean(axis=0)
    y_mean = float(targets[train].mean())
    design = scaled[train] - center
    u, singular, vh = svd(design, full_matrices=False, lapack_driver="gesdd")
    tolerance = np.finfo(float).eps * max(design.shape)
    projected = u.T @ (targets[train] - y_mean)

    def solve(factor):
        kept = singular > factor * tolerance * singular[0]
        weights = vh[kept].T @ (projected[kept] / singular[kept])
        return weights, float(y_mean - center @ weights), int(kept.sum())

    weights, intercept, rank = solve(1.0)
    scores = scaled @ weights + intercept
    metrics = measure(scores, targets, train, test)
    sensitivity = []
    for factor in RANK_FACTORS:
        alt_weights, alt_intercept, alt_rank = solve(factor)
        alt_scores = scaled @ alt_weights + alt_intercept
        alt = measure(alt_scores, targets, train, test)
        sensitivity.append({
            "toleranceFactor": factor, "rank": alt_rank,
            **{key: alt[key] for key in ("trainAccuracy", "testAccuracy", "trainMse", "testMse")},
            "changedTrainingPredictions": int(np.count_nonzero((scores[train] > 0) != (alt_scores[train] > 0))),
            "changedTestPredictions": int(np.count_nonzero((scores[test] > 0) != (alt_scores[test] > 0))),
        })
    sensitive = any(row["changedTestPredictions"] or
                    abs(row["testMse"] - metrics["testMse"]) > RELATIVE_MSE_THRESHOLD * max(metrics["testMse"], 1e-12)
                    for row in sensitivity)
    condition = float(singular[0] / singular[rank - 1])
    raw_weights = weights / scaler.scale_
    raw_intercept = float(intercept - raw_weights @ scaler.mean_)
    raw_scores = lifted @ raw_weights + raw_intercept
    np.testing.assert_allclose(raw_scores, scores, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(raw_scores > 0, metrics["predictions"])

    contour = boundary(axis, grid, features, weights, intercept)
    vertices = np.concatenate(contour["paths"])
    lifted_vertices = lift(vertices, rate=rate, phase=phase)
    raw_vertex_scores = lifted_vertices @ raw_weights + raw_intercept
    np.testing.assert_allclose(raw_vertex_scores, features(vertices) @ weights + intercept, rtol=0, atol=1e-12)
    np.testing.assert_allclose(raw_vertex_scores, 0, rtol=0, atol=1e-10)
    return {
        "dimensions": 3, "status": "rank_sensitive" if sensitive else "rank_stable", **metrics,
        "transformation": transformation, "preprocessing": {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()},
        "classifier": {"weights": weights.tolist(), "intercept": intercept, "positiveClassRule": "score > 0"},
        "liftedPlane": {"weights": raw_weights.tolist(), "intercept": raw_intercept},
        "diagnostics": {"rank": rank, "rankToleranceRelative": tolerance, "retainedConditionNumber": condition,
                        "coefficientL2Norm": float(np.linalg.norm(weights)),
                        "illConditioned": condition >= ILL_CONDITIONED_THRESHOLD, "rankSensitivity": sensitivity},
        "boundary": contour,
    }, lifted[:, 2]


def run(polynomial_raw, aware_raw):
    polynomial = json.loads(polynomial_raw)
    aware = json.loads(aware_raw)
    source_hash = hashlib.sha256(polynomial_raw).hexdigest()
    if aware["polynomialInputSha256"] != source_hash:
        raise ValueError("The saved spiral experiments refer to different data")
    if polynomial["dataset"]["testFraction"] != TEST_FRACTION or aware["feature"]["originRadius"] != ORIGIN_RADIUS:
        raise ValueError("The saved settings differ from the shared experiment settings")

    observations = polynomial["observations"]
    coordinates = np.array([(point["x1"], point["x2"]) for point in observations])
    labels = np.array([point["label"] for point in observations])
    targets = 2 * labels - 1
    main_seed = polynomial["dataset"]["mainSplitSeed"]
    splits = {seed: split_indices(labels, seed) for seed in [main_seed, *polynomial["dataset"]["robustnessSplitSeeds"]]}
    saved_aware = {row["splitSeed"]: row for row in aware["fits"]}
    for seed, (_, test) in splits.items():
        saved_points = saved_aware[seed]["observations"]
        for point, saved in zip(observations, saved_points, strict=True):
            if any(point[key] != saved[key] for key in ("id", "x1", "x2", "label")):
                raise ValueError("Observation order, coordinates, or labels differ")
        np.testing.assert_array_equal(np.sort(test), [i for i, point in enumerate(saved_points) if point["split"] == "test"])
    np.testing.assert_array_equal(np.sort(splits[main_seed][1]), [i for i, p in enumerate(observations) if p["split"] == "test"])

    domain = polynomial["boundary"]
    if (domain["minX"], domain["maxX"]) != (domain["minY"], domain["maxY"]):
        raise ValueError("Expected equal fixed axis limits")
    axis = np.linspace(domain["minX"], domain["maxX"], domain["gridSize"])
    grid = np.column_stack([values.ravel() for values in np.meshgrid(axis, axis)])
    metadata = {
        "schemaVersion": 1, "polynomialInputSha256": source_hash, "dataset": polynomial["dataset"],
        "splits": [{"seed": seed, "testIndices": sorted(test.tolist())} for seed, (_, test) in splits.items()],
        "model": {
            "type": "unregularized least squares", "solver": "SVD (GESDD)", "targetEncoding": [-1, 1],
            "scaling": "train-only StandardScaler", "positiveClassRule": "score > 0",
            "rankCutoff": "float64 epsilon * max(n, D) * largest singular value",
            "rankSensitivityFactors": RANK_FACTORS, "rankSensitivityRelativeMseThreshold": RELATIVE_MSE_THRESHOLD,
            "illConditionedAt": ILL_CONDITIONED_THRESHOLD,
        },
        "boundary": {key: domain[key] for key in ("minX", "maxX", "minY", "maxY", "gridSize")} |
                    {"relativeVertexScoreTolerance": VERTEX_RELATIVE_TOLERANCE, "rootBracketTolerance": 1e-12},
        "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "scikitLearn": sklearn.__version__,
                     "contourpy": contourpy.__version__},
    }
    degrees = []
    for degree in range(1, 16):
        fits = {}
        for seed, (train, test) in splits.items():
            try:
                fits[seed] = {"splitSeed": seed, **fit(coordinates, targets, train, test, degree, axis, grid)}
            except (np.linalg.LinAlgError, FloatingPointError) as error:
                fits[seed] = {"splitSeed": seed, "status": "failed", "error": str(error)}
        degrees.append({"degree": degree, "dimensions": math.comb(degree + 2, 2) - 1, **fits[main_seed],
                        "robustness": [row for seed, row in fits.items() if seed != main_seed]})
        print(f"Degree {degree}: " + ", ".join(row["status"] for row in fits.values()), flush=True)

    fits = []
    for seed, (train, test) in splits.items():
        saved = saved_aware[seed]
        row, heights = fit_spiral_aware(coordinates, targets, train, test, axis, grid, saved)
        points = [
            {**point, "split": original["split"], "z": z, "predictedLabel": prediction, "correct": correct}
            for point, original, z, prediction, correct in zip(
                observations, saved["observations"], heights.tolist(), row["predictions"], row["correct"], strict=True
            )
        ]
        fits.append({"splitSeed": seed, **row, "observations": points})
        print(f"Spiral-aware seed {seed}: {row['status']}", flush=True)
    return (
        {**metadata, "observations": observations, "degrees": degrees},
        {**metadata, "spiralAwareInputSha256": hashlib.sha256(aware_raw).hexdigest(), "mainSplitSeed": main_seed,
         "feature": aware["feature"], "fits": fits},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, default=POLYNOMIAL_SOURCE.parent)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        results = run(POLYNOMIAL_SOURCE.read_bytes(), SPIRAL_AWARE_SOURCE.read_bytes())
    for name, artifact in zip(("spiral_least_squares_experiment.json", "spiral_aware_least_squares_experiment.json"), results):
        path = args.output_directory / name
        if path.resolve() in {POLYNOMIAL_SOURCE.resolve(), SPIRAL_AWARE_SOURCE.resolve()}:
            parser.error("Cannot overwrite a source experiment")
        path.write_text(json.dumps(artifact, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
