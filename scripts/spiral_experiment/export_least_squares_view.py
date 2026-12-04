"""Extract Chapter 6's verified least-squares display data without fitting."""

import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "src/data"
OUTPUT = DATA / "chapter6_least_squares_view.json"
METRICS = ("dimensions", "trainAccuracy", "testAccuracy", "generalizationGap", "predictions", "correct")


def source(name):
    return json.loads((DATA / f"{name}_least_squares_experiment.json").read_text())


def display_fit(fit):
    if fit["boundary"]["status"] != "verified" or fit["status"] != "rank_stable":
        raise ValueError("Chapter 6 requires a verified, rank-stable fit")
    return {**{key: fit[key] for key in METRICS}, "paths": fit["boundary"]["paths"]}


def dataset(data):
    degrees = [fit for fit in data["degrees"] if 1 <= fit["degree"] <= 15]
    if [fit["degree"] for fit in degrees] != list(range(1, 16)):
        raise ValueError("Expected degrees 1–15")
    return {
        "observations": data["observations"],
        "bounds": {key: data["boundary"][key] for key in ("minX", "maxX", "minY", "maxY")},
        "degrees": [
            {"degree": fit["degree"], **display_fit(fit), "scoresBySplit": {
                row["splitSeed"]: [row["trainAccuracy"], row["testAccuracy"]]
                for row in [fit, *fit["robustness"]]
            }} for fit in degrees
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    circles, spiral, aware = (source(name) for name in ("circles", "spiral", "spiral_aware"))
    fit = next(row for row in aware["fits"] if row["splitSeed"] == aware["mainSplitSeed"])
    fields = ("id", "x1", "x2", "label", "split")
    if [{key: point[key] for key in fields} for point in fit["observations"]] != spiral["observations"]:
        raise ValueError("Spiral-aware and polynomial observations differ")
    view = {
        "circles": dataset(circles), "spiral": dataset(spiral),
        "spiralAware": {
            **display_fit(fit), "transformation": fit["transformation"], "liftedPlane": fit["liftedPlane"],
            "classifier": fit["classifier"], "preprocessing": fit["preprocessing"],
            "originRadius": aware["feature"]["originRadius"], "heights": [point["z"] for point in fit["observations"]],
            "testBySplit": {row["splitSeed"]: row["testAccuracy"] for row in aware["fits"]},
        },
    }
    content = json.dumps(view, separators=(",", ":"), allow_nan=False) + "\n"
    if args.check:
        if OUTPUT.read_text() != content:
            parser.error("Chapter 6 data differs from the least-squares exports")
        print("Verified the Chapter 6 least-squares view")
    else:
        OUTPUT.write_text(content)


if __name__ == "__main__":
    main()
