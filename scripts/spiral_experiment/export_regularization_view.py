"""Extract the verified main-split models used by Chapter 6 without fitting."""

import argparse
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "src/data"
SOURCE = DATA_DIR / "spiral_regularization_experiment.json"
OUTPUT = DATA_DIR / "spiral_regularization_view.json"
FIELDS = ("degree", "dimensions", "trainAccuracy", "testAccuracy", "generalizationGap",
          "trainLogLoss", "testLogLoss", "predictions", "correct", "optimization")


def extract(source):
    conditions = {}
    for record in source["conditions"]:
        if record["id"] not in {"original", "weak"}:
            continue
        models = []
        for degree in record["degrees"]:
            if degree["status"] != "reliable" or degree["boundary"]["status"] != "verified":
                raise ValueError(f"Unverified model: {record['id']} degree {degree['degree']}")
            if degree["splitSeed"] != source["dataset"]["mainSplitSeed"]:
                raise ValueError("Unexpected main split in regularization export")
            models.append({**{key: degree[key] for key in FIELDS}, "boundary": {"paths": degree["boundary"]["paths"]}})
        if [model["degree"] for model in models] != list(range(1, 26)):
            raise ValueError(f"Missing polynomial degrees for {record['id']}")
        conditions[record["id"]] = {"C": record["model"]["C"], "degrees": models}

    weak = next(record["degrees"] for record in source["conditions"] if record["id"] == "weak")
    degree10, degree25 = weak[9], weak[24]
    split10 = {row["splitSeed"]: row for row in [degree10, *degree10["robustness"]]}
    split25 = {row["splitSeed"]: row for row in [degree25, *degree25["robustness"]]}
    if split10.keys() != split25.keys():
        raise ValueError("Degrees 10 and 25 must use the same splits")
    return {
        "mainSplitSeed": source["dataset"]["mainSplitSeed"], "observations": source["observations"],
        "bounds": {key: source["boundary"][key] for key in ("minX", "maxX", "minY", "maxY")},
        "conditions": conditions,
        "lossComparison": {
            "splitCount": len(split10),
            "divergentSplits": sum(
                split25[seed]["trainLogLoss"] < row["trainLogLoss"] and split25[seed]["testLogLoss"] > row["testLogLoss"]
                for seed, row in split10.items()
            ),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the existing export without writing it")
    args = parser.parse_args()
    data = extract(json.loads(SOURCE.read_text(encoding="utf-8")))
    content = json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != content:
            parser.error("The Chapter 6 data does not match the regularization export")
        print(f"Verified {OUTPUT.name}")
    else:
        OUTPUT.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
