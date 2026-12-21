#!/usr/bin/env python3
"""AECI forecast model: run everything, or check that the committed outputs are current.

    python3 capability/aeci/run.py            # data -> backtests -> selection -> forecast -> outputs (~3-5 min)
    python3 capability/aeci/run.py --freeze   # also write history/predictions_<as_of>_<version>.json (once)
    python3 capability/aeci/run.py --check    # fast: input hash, strict JSON, ordered quantiles, frozen predictions
    python3 capability/aeci/run.py --check --rerun   # full: re-run and compare every number with the committed JSON
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aecimodel import pipeline, report  # noqa: E402
from aecimodel.common import AS_OF, HIST, MODEL_VERSION, OUT  # noqa: E402

QK = ["lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95"]


def _ordered(q):
    v = [q[k] for k in QK if k in q]
    return all(a <= b + 1e-9 for a, b in zip(v, v[1:]))


def _walk_numbers(a, b, path="", tol=1e-6, skip=("runtime_seconds",)):
    """Yield paths where two JSON trees differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if k in skip:
                continue
            if k not in a or k not in b:
                yield f"{path}/{k} (missing)"
                continue
            yield from _walk_numbers(a[k], b[k], f"{path}/{k}", tol, skip)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            yield f"{path} (length {len(a)} vs {len(b)})"
            return
        for i, (x, y) in enumerate(zip(a, b)):
            yield from _walk_numbers(x, y, f"{path}[{i}]", tol, skip)
    elif isinstance(a, float) or isinstance(b, float):
        if a is None or b is None or not math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol):
            yield f"{path}: {a} vs {b}"
    elif a != b:
        yield f"{path}: {a!r} vs {b!r}"


def check(rerun=False):
    problems = []
    p = OUT / "aeci_forecast.json"
    txt = p.read_text()
    out = json.loads(txt, parse_constant=lambda c: problems.append(f"non-strict JSON constant {c}"))
    if out["metadata"]["model_version"] != MODEL_VERSION:
        problems.append("model_version in output differs from code")
    if out["metadata"]["input_hash"] != pipeline.input_hash():
        problems.append("input hash differs: sources or code changed since the last run (re-run run.py)")
    if (out["fan"]["released_pause_variant"] is None) == ("opus_overlay" in out["next_release"]):
        problems.append("the pause variant's fan and its next-release entry must be both present or both absent")
    for key in ("internal", "released", "gap", "internal_widened_v2_reference", "released_pause_variant",
                "released_structural", "released_statistical"):
        for r in out["fan"][key] or []:      # the pause variant is null when the release forecast has no overlay
            if not _ordered(r):
                problems.append(f"fan.{key} {r['date']}: quantiles out of order")
    for k, v in out["next_release"].items():
        if not _ordered(v.get("aeci") or v["offset_below_internal_frontier"]):
            problems.append(f"next_release.{k}: quantiles out of order")
    for r in out["fan"]["internal"]:
        if r["lo95"] < out["headline"]["internal_frontier_now"]["value"] - 1e-9:
            problems.append(f"fan.internal {r['date']}: below the current internal frontier")
    for r in out["fan"]["released"]:
        if r["lo95"] < out["headline"]["released_frontier_now"]["value"] - 1e-9:
            problems.append(f"fan.released {r['date']}: below the current released frontier")
    pf = HIST / f"predictions_{AS_OF}_{MODEL_VERSION}.json"
    if pf.exists():
        frozen = json.loads(pf.read_text())
        now = pipeline.predictions_from(out)
        if frozen["status"] == "open":
            diff = list(_walk_numbers(frozen["predictions"], now["predictions"]))
            if diff:
                problems.append(f"frozen predictions differ from the output: {diff[:3]}")
    if rerun:
        new, _, _ = pipeline.run(verbose=False, write_data=False)   # read-only: nothing is written
        diff = list(_walk_numbers(json.loads(json.dumps(new)), out))
        if diff:
            problems.append(f"re-run differs from the committed output in {len(diff)} places, e.g. {diff[:5]}")
    for pr in problems:
        print("FAIL:", pr)
    print("check:", "OK" if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(check(rerun=a.rerun))
    out, folds, nr = pipeline.run()
    pipeline.write_outputs(out, folds, nr)
    report.write_methods(out)
    if a.freeze:
        p, new = pipeline.freeze_predictions(out)
        print(("froze " if new else "already frozen (left unchanged): ") + str(p))
    print(f"done in {out['metadata']['runtime_seconds']}s -> {OUT / 'aeci_forecast.json'}")


if __name__ == "__main__":
    main()
