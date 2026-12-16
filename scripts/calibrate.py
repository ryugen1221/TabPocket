"""Fit small fretboard projection offsets from independently labelled fingertip observations."""

import argparse
import csv
import json
from pathlib import Path
import numpy as np


def calibrate(rows, anchors, holdout):
    correct = []
    for a in anchors:
        finger = str(a["finger"])
        if finger not in {"1", "2", "3", "4"}:
            raise ValueError("Label fretting fingers 1 to 4 only")
        t = float(a["time"])
        close = [
            r
            for r in rows
            if r["finger"] == finger
            and abs(float(r["time"]) - t) <= 0.065
            and int(r["inliers"]) >= 8
        ]
        if not close:
            raise ValueError(f"No stable observations at {t:.3f}s")
        raw = np.median(
            [[float(r["fret_float"]), float(r["string_float"])] for r in close], axis=0
        )
        target = np.array([float(a["fret"]) - 0.4, float(a["string"])])
        correct.append((t, target - raw))
    correct.sort(key=lambda z: z[0])
    if holdout < 1 or len(correct) - holdout < 3:
        raise ValueError("Use at least three fit anchors and one held-out anchor")
    if correct[-holdout][0] - correct[-holdout - 1][0] <= 0.13:
        raise ValueError("Separate fit and held-out frames by more than 130ms")
    residuals = np.array([v for t, v in correct])
    offset = np.median(residuals[:-holdout], axis=0)
    if not np.isfinite(residuals).all() or np.max(np.abs(offset)) > 1.5:
        raise ValueError("Recheck shot geometry, string order and timestamps")
    test = residuals[-holdout:]
    before = np.mean(abs(test), axis=0)
    after = np.mean(abs(test - offset), axis=0)
    accept = bool(np.all(after <= before + 1e-6) and np.any(after < before - 1e-6))
    return dict(
        fit=len(correct) - holdout,
        holdout=holdout,
        offset_fret_string=offset.tolist(),
        before_mae=before.tolist(),
        after_mae=after.tolist(),
        accepted=accept,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("fingers", type=Path)
    p.add_argument("labels", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--holdout", type=int, default=1)
    a = p.parse_args()
    with a.fingers.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = reader.fieldnames
    with a.labels.open(encoding="utf-8-sig") as f:
        report = calibrate(rows, list(csv.DictReader(f)), a.holdout)
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out / "calibration.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    if not report["accepted"]:
        raise SystemExit("Holdout did not improve. Retain the original projections.")
    with (a.out / "fingers.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            if row["finger"] in {"1", "2", "3", "4"}:
                for name, shift in zip(
                    ("fret_float", "string_float"), report["offset_fret_string"]
                ):
                    row[name] = round(float(row[name]) + shift, 4)
            w.writerow(row)


if __name__ == "__main__":
    main()
