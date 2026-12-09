"""Measure game present cadence from CSV, without using render-start timestamps."""
import argparse
import csv
import json
import math
from pathlib import Path

def load_presents(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "present_ns" not in reader.fieldnames:
            raise ValueError(f"{path}: expected a present_ns column")
        result = []
        for line, row in enumerate(reader, 2):
            try:
                stamp = int(row["present_ns"])
            except (ValueError, TypeError) as e:
                raise ValueError(f"{path}:{line}: invalid integer timestamp") from e
            if stamp < 0 or result and stamp <= result[-1]:
                raise ValueError(f"{path}:{line}: timestamps must be nonnegative and strictly increasing")
            result.append(stamp)
        return result

def quantify(stamps, target_fps=30.0, tolerance_ms=2.0):
    if not math.isfinite(target_fps) or not 0 < target_fps <= 1000:
        raise ValueError("target_fps must be positive and no greater than 1000")
    if not math.isfinite(tolerance_ms) or tolerance_ms < 0:
        raise ValueError("tolerance_ms must be finite and nonnegative")
    if len(stamps) < 3:
        raise ValueError("need at least three presented frames")
    steps = [b-a for a,b in zip(stamps, stamps[1:])]
    if min(steps) <= 0:
        raise ValueError("timestamps must be strictly increasing")
    ordered = sorted(steps)
    period = 1e9 / target_fps
    tolerance = tolerance_ms * 1e6
    if tolerance >= period:
        raise ValueError("tolerance must be less than one target frame period")
    def percentile(p):
        return round(ordered[math.ceil(len(ordered)*p)-1] / 1e6, 3)
    slow = sum(ns > period + tolerance for ns in steps)
    early = sum(ns < period - tolerance for ns in steps)
    return {
        "presented_frames": len(stamps),
        "captured_seconds": round(sum(steps)/1e9, 3),
        "mean_fps": round(len(steps)*1e9/sum(steps), 3),
        "target_period_ms": round(period/1e6, 3),
        "tolerance_ms": tolerance_ms,
        "p50_interval_ms": percentile(0.50),
        "p95_interval_ms": percentile(0.95),
        "p99_interval_ms": percentile(0.99),
        "over_target_intervals": slow,
        "early_intervals": early,
        "over_target_percent": round(100*slow/len(steps), 2),
        "worst_interval_ms": round(ordered[-1]/1e6, 3),
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", nargs="+", type=Path, help="one or more single-layer frame traces")
    p.add_argument("--fps", type=float, default=30.0)
    p.add_argument("--tolerance-ms", type=float, default=2.0)
    args = p.parse_args()
    try:
        report = [{"trace": str(path), **quantify(load_presents(path), args.fps, args.tolerance_ms)}
                  for path in args.csv]
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(report, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
