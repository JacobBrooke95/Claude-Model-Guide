#!/usr/bin/env python3
"""Refresh the benchmark inputs in capability/data/raw from the publishers' own public pages.

    python3 -I capability/refresh_inputs.py --src DIR --fetch            download into DIR (outside the repo), then convert
    python3 -I capability/refresh_inputs.py --src DIR --as-of YYYY-MM-DD convert files already in DIR
    add --dry-run to print the comparison and write nothing

Source (all public, no sign-in)                          -> file in data/raw
  epoch.ai/data/benchmark_data.zip (CC BY)               -> epoch_hub_benchmarks_long.csv   whole snapshot replaced
  artificialanalysis.ai/leaderboards/models              -> aa_index.csv                    rows added per index version
  artificialanalysis.ai/evaluations/gdpval-aa            -> aa_elo_gdpval_briefcase.csv     same version: newest value per config
  www.vals.ai/benchmarks/vals_index and vals_index_v2_2  -> vals_index.csv                  each (index, version) board replaced

Rules
  * A new test version is a new series. Index values are stored under the version the page states; a version that is
    not in the file yet is added beside the old one, and the old version's rows are never changed by it.
  * The page must state the version (and, for GDPval-AA, the Elo anchor) expected here, or the script stops.
  * AA drops old configs from its lists. For a benchmark whose version has not changed, a config that is no longer
    listed keeps its earlier row and its earlier as_of date.
  * Vals boards are complete, so the board as published now replaces the earlier copy of the same version. The page no
    longer gives reasoning effort on every board; where it does not, effort is taken from the earlier row, else blank.
    The Finance, Legal and Science index pages no longer show every component score the file holds, and the model does
    not use them: their rows are left as pulled on 2026-11-16.
  * LMArena (arena.ai) refuses automated reads. lmarena_*.csv are left alone. WebDev Arena rows in the Epoch file are
    Epoch's own published copy, as before.
  * Epoch's ECI files are not written here: they are compared, and a difference is reported (README, 'When a new model ships').

Downloaded pages are read as data only (JSON and CSV parsing, nothing executed). Do not commit DIR.
"""
from __future__ import annotations
import argparse
import datetime as dt
import html
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parent / "data" / "raw"
HUB_URL = "https://epoch.ai/data/benchmark_data.zip"
AA_LB = "https://artificialanalysis.ai/leaderboards/models"
AA_GDPVAL = "https://artificialanalysis.ai/evaluations/gdpval-aa"
VALS = "https://www.vals.ai/benchmarks/"
VALS_PAGES = ["vals_index", "vals_index_v2_2"]
FILES = {"benchmark_data.zip": HUB_URL, "aa_leaderboard.html": AA_LB, "aa_gdpval.html": AA_GDPVAL,
         **{f"{s}.html": VALS + s for s in VALS_PAGES}}
GDPVAL_ANCHOR = "Anchored to DeepSeek V4.1 Flash (max) at 1600"
BRIEFCASE_TITLE = "AA-Briefcase v1.1"
OMNISCIENCE_TITLE = "AA-Omniscience v1.1"


def stop(msg):
    raise SystemExit("refresh_inputs.py: " + msg)


def fetch(src: Path):
    src.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        subprocess.run(["curl", "-sSfL", "-m", "300", "-o", str(src / name), url], check=True)


# ------------------------------------------------------------------ Epoch hub
EXTRA_SKIP = {"Model version", "Release date", "Organization", "Country", "Training compute (FLOP)", "Training compute notes",
              "stderr", "Log viewer", "Logs", "id", "mean_score", "Notes", "Created", "Trajectories"}


def epoch_hub(src: Path, as_of: str) -> pd.DataFrame:
    z = zipfile.ZipFile(src / "benchmark_data.zip")
    rd = lambda n: pd.read_csv(io.BytesIO(z.read(n)), low_memory=False)
    old = pd.read_csv(RAW / "epoch_hub_benchmarks_long.csv", low_memory=False)
    meta = {r["source_file"]: r for r in rd("benchmark_metadata.csv").to_dict("records")}
    score_col = old.groupby("source_file").score_column.first().to_dict()          # files without a metadata row: the column used before
    mm = rd("model_metadata.csv").dropna(subset=["model_version"]).drop_duplicates("model_version").set_index("model_version")
    out, notes = [], []
    for name in sorted(n for n in z.namelist() if "/" not in n and n.endswith(".csv") and not n.endswith("_metadata.csv")):
        m = meta.get(name)
        col = m["score_column"] if m else score_col.get(name)
        d = rd(name)
        if col is None or col not in d:
            notes.append(f"skipped {name}: no metadata row and not in the earlier file")
            continue
        d = d[d["Model version"].notna() & d["Model version"].isin(mm.index)]
        v = pd.to_numeric(d[col], errors="coerce")
        d, v = d[v.notna()], v[v.notna()]
        extra = [c for c in d.columns if c not in EXTRA_SKIP and c != col]
        for (_, r), val in zip(d.iterrows(), v):
            g = mm.loc[r["Model version"]]
            out.append(dict(
                benchmark=m["benchmark"] if m else name.removesuffix(".csv").removesuffix("_external") + " (file; no metadata row)",
                source_file=name, model_group=g.model_group, model_version=r["Model version"], organization=r.get("Organization"),
                model_release_date=r.get("Release date"), value=float(val), score_column=col, scale_divisor=m["scale"] if m else np.nan,
                random_baseline=m["random_baseline"] if m else np.nan, score_ceiling=m["score_ceiling"] if m else np.nan,
                in_eci=bool(m["in_eci"]) if m else False, benchmark_release_date=m["release_date"] if m else np.nan,
                superseded_by=m["superseded_by"] if m else np.nan, stderr=r.get("stderr", np.nan),
                extra_json=json.dumps({c: str(r[c]) for c in extra if pd.notna(r[c])}, ensure_ascii=False),
                source_type="external_reported_via_epoch" if name.endswith("_external.csv") else "epoch_run",
                status="VERIFIED", source_url=HUB_URL, as_of=as_of))
    new = pd.DataFrame(out)[list(old.columns)]
    gone = set(old.source_file) - set(new.source_file)
    if gone:
        stop(f"benchmarks missing from Epoch's zip: {sorted(gone)}")
    # Epoch's ECI files: compared, never written here
    e = rd("epoch_capabilities_index/eci_scores.csv").set_index("Model").eci
    have = pd.read_csv(RAW / "eci_public.csv").set_index("model").eci
    same = set(e.index) == set(have.index) and float((e - have.reindex(e.index)).abs().max()) == 0
    notes.append("Epoch's ECI scores are " + ("identical to eci_public.csv" if same else "DIFFERENT from eci_public.csv: refresh the four ECI files together"))
    for b in ("GPQA diamond", "FrontierMath-Tiers-1-3-v2-Private", "Terminal Bench", "Remote Labor Index", "ARC-AGI-2",
              "vending_bench_2 (file; no metadata row)", "webdev_arena (file; no metadata row)"):     # the ones build_data.py uses
        a = old[old.benchmark == b].groupby("model_group").value.max()
        c = new[new.benchmark == b].groupby("model_group").value.max()
        k = a.index.intersection(c.index)
        notes.append(f"  {b}: models {len(a)} -> {len(c)}; {int(((a[k] - c[k]).abs() > 1e-6).sum())} changed (largest "
                     f"{(c[k] - a[k]).abs().max():.4g}); dropped {sorted(set(a.index) - set(c.index))[:4]}")
    return new, notes


# ------------------------------------------------------------------ Artificial Analysis
def flight(path: Path) -> str:
    """The page's embedded data stream (JSON strings), joined."""
    t = path.read_text(encoding="utf8")
    parts = (json.loads(c) for c in re.findall(r"self\.__next_f\.push\((\[.*?\])\)</script>", t, flags=re.S))
    return "".join(p[1] for p in parts if len(p) > 1 and isinstance(p[1], str))


def array_after(s: str, key: str, need: str):
    for m in re.finditer(re.escape(f'"{key}":[{{'), s):
        a, _ = json.JSONDecoder().raw_decode(s[m.end() - 2:])
        if need in a[0]:
            return a
    stop(f"no '{key}' list with '{need}' on the page: its layout has changed")


def artificial_analysis(src: Path, as_of: str):
    s, g = flight(src / "aa_leaderboard.html"), flight(src / "aa_gdpval.html")
    vs = set(re.findall(r'Intelligence Index (v\d+(?:\.\d+)+)(?=")', s))
    if len(vs) != 1:
        stop(f"the leaderboard page states {sorted(vs)} as the index version; expected exactly one")
    version = vs.pop()
    for want, txt, where in ((GDPVAL_ANCHOR, g, "GDPval-AA"), ("GDPval-AA v2.1", g, "GDPval-AA"), (BRIEFCASE_TITLE, s, "leaderboard"),
                             (OMNISCIENCE_TITLE, s, "leaderboard")):
        if want not in txt:
            stop(f"'{want}' is no longer stated on the {where} page: version changed, nothing spliced")
    models = array_after(s, "initialModels", "intelligenceIndex")
    elo = array_after(g, "models", "elo")
    old_i = pd.read_csv(RAW / "aa_index.csv")
    old_e = pd.read_csv(RAW / "aa_elo_gdpval_briefcase.csv")
    dates = {m["displayName"]: m["releaseDate"] for m in elo}
    rel = {m["name"]: m["release"]["name"] for m in models}
    by_rel = {}
    for n, r in rel.items():
        if n in dates:
            by_rel.setdefault(r, dates[n])
    for r in pd.read_csv(RAW / "aa_model_releases.csv").itertuples():       # AA's own release list, for releases GDPval-AA was not run on
        by_rel.setdefault(r.model, r.release_date)
    known = {r.model_config: r.release for r in pd.concat([old_i, old_e]).itertuples()}
    release = lambda n: rel.get(n) or known.get(n) or re.sub(r"\s*\([^)]*\)$", "", n)
    idx, br, om, gd = [], [], [], []
    for m in models:
        n = m["name"]
        base = dict(model_config=n, release=rel[n], creator=m["modelCreatorName"], release_date=dates.get(n) or by_rel.get(rel[n]))
        i = dict(base, effort_or_variant=m["suffix"], is_reasoning=m["isReasoning"], status="VERIFIED", source_url=AA_LB, as_of=as_of)
        if m["intelligenceIndex"] is not None:
            idx.append(dict(i, index_name="AA Intelligence Index", index_version=version, value=round(m["intelligenceIndex"], 4),
                            scale="0-100 weighted mean of 9 evals", deprecated_on_aa=m["deprecated"], note=None))
        if m["omniscience"] is not None:
            om.append(dict(i, index_name="AA-Omniscience Index", index_version="v1.1", value=round(m["omniscience"], 4), scale="-100..100",
                           deprecated_on_aa=None, note="component index"))
        if m["scores"].get("aa-briefcase") is not None:
            br.append(dict(base, benchmark="AA-Briefcase", elo=m["scores"]["aa-briefcase"], unit="Elo", status="VERIFIED", source_url=AA_LB, as_of=as_of))
    for m in elo:
        if m["elo"] is not None:
            n = m["displayName"]
            gd.append(dict(benchmark="GDPval-AA", model_config=n, release=release(n), creator=m["creator"]["name"], release_date=m["releaseDate"],
                           elo=round(m["elo"], 2), unit="Elo", status="VERIFIED", source_url=AA_GDPVAL, as_of=as_of))
    ver = old_e.groupby("benchmark").version.first()
    new_e = pd.DataFrame(gd + br)
    new_e["version"] = new_e.benchmark.map(ver)
    notes = [f"AA Intelligence Index on the page: {version} ({len(idx)} configs)"]

    def newest(old, new, key, val, lab):
        """Same version: the newest value per config; configs no longer listed keep their earlier row."""
        k = old.merge(new, on=key, suffixes=("_o", "_n"))
        kept = old[~old.set_index(key).index.isin(new.set_index(key).index)]
        d = k[val + "_n"] - k[val + "_o"]
        notes.append(f"  {lab}: {len(old)} -> {len(new) + len(kept)} rows; {len(k)} in both (mean change {d.mean():+.2f}, largest {d.abs().max():.2f}); "
                     f"{len(kept)} no longer listed, kept")
        return pd.concat([new, kept])
    e_out = [newest(old_e[old_e.benchmark == b], new_e[new_e.benchmark == b], ["benchmark", "model_config"], "elo", b) for b in ("GDPval-AA", "AA-Briefcase")]
    is_om = old_i.index_name == "AA-Omniscience Index"
    same = (old_i.index_name == "AA Intelligence Index") & (old_i.index_version == version)
    i_out = [pd.DataFrame(idx), newest(old_i[is_om], pd.DataFrame(om), ["index_name", "model_config"], "value", "AA-Omniscience v1.1"), old_i[~is_om & ~same]]
    return (pd.concat([x.astype(object) for x in i_out])[list(old_i.columns)], pd.concat([x.astype(object) for x in e_out])[list(old_e.columns)], notes, version)


# ------------------------------------------------------------------ Vals
def astro(x):
    """Astro's island encoding: [0, value] or [1, [items]], recursively."""
    if isinstance(x, list) and len(x) == 2 and x[0] in (0, 1):
        if x[0] == 1:
            return [astro(i) for i in x[1]]
        return {k: astro(v) for k, v in x[1].items()} if isinstance(x[1], dict) else x[1]
    return x


def vals(src: Path, as_of: str):
    old = pd.read_csv(RAW / "vals_index.csv", dtype={"index_version": str})
    out, notes, boards = [], [], set()
    for slug in VALS_PAGES:
        t = (src / f"{slug}.html").read_text(encoding="utf8")
        md, cells = None, {}
        for m in re.finditer(r'<astro-island[^>]*? props="([^"]*)"', t):
            b = astro(json.loads(html.unescape(m.group(1))).get("benchmarkView"))
            if not b:
                continue
            if md is not None and (md["benchmark"], md["version"]) != (b["metadata"]["benchmark"], b["metadata"]["version"]):
                stop(f"{slug}: two different boards on one page")
            md = b["metadata"]
            for task, rows in b["tasks"].items():                    # islands carry different subsets of the fields: merged
                for key, c in rows.items():
                    cells.setdefault((task, key), {}).update({k: v for k, v in c.items() if v is not None})
        if md is None:
            stop(f"{slug}: no board on the page: its layout has changed")
        full = lambda x: x if "." in x else x + ".0"
        prev = old[(old["index"] == md["benchmark"]) & (old.index_version.map(full) == full(str(md["version"])))]
        ver = prev.index_version.iloc[0] if len(prev) else str(md["version"])      # the file writes 1.0 as '1' on some boards
        eff = prev[prev.effort.notna()].set_index(["task_key", "model_key"]).effort.to_dict()
        prov = old.groupby("model_key").provider.first().to_dict()
        lab = {k.split("/")[0]: v for k, v in prov.items()}
        n0 = len(out)
        for (task, key), c in cells.items():
            if c.get("accuracy") is None:
                continue
            out.append({"index": md["benchmark"], "index_version": ver, "slug": slug, "task_key": task, "task_name": md["tasks"].get(task, task),
                        "model_key": key, "provider": c.get("provider") or prov.get(key) or lab.get(key.split("/")[0]) or key.split("/")[0],
                        "accuracy_pct": c["accuracy"], "stderr": c.get("stderr"), "effort": c.get("reasoning_effort") or eff.get((task, key)),
                        "cost_per_test_usd": c.get("cost_per_test"), "board_updated": md["updated"], "status": "VERIFIED",
                        "source_url": VALS + slug, "as_of": as_of})
        boards.add((md["benchmark"], ver))
        ov = {r["model_key"]: r["accuracy_pct"] for r in out[n0:] if r["task_key"] == "overall"}
        po = prev[prev.task_key == "overall"].set_index("model_key").accuracy_pct
        k = [x for x in po.index if x in ov]
        notes.append(f"  {md['benchmark']} {ver} (board updated {md['updated']}): models {len(po)} -> {len(ov)}; largest change "
                     f"{max([abs(ov[x] - po[x]) for x in k], default=0):.2f}; gone {sorted(set(po.index) - set(ov))}")
    keep = old[[(a, b) not in boards for a, b in zip(old["index"], old.index_version)]]
    return pd.concat([pd.DataFrame(out).astype(object), keep.astype(object)])[list(old.columns)], notes


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--as-of", default=dt.date.today().isoformat())
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    src = a.src.resolve()
    if RAW.parents[2] in [src, *src.parents]:
        stop("--src must be outside the repository (raw downloads are not committed)")
    if a.fetch:
        fetch(src)
    hub, n1 = epoch_hub(src, a.as_of)
    idx, elo, n2, version = artificial_analysis(src, a.as_of)
    vi, n3 = vals(src, a.as_of)
    print("\n".join(["Epoch hub"] + n1 + ["Artificial Analysis"] + n2 + ["Vals"] + n3 + ["LMArena: not refreshed (arena.ai refuses automated reads)"]))
    if not a.dry_run:
        for name, d in (("epoch_hub_benchmarks_long", hub), ("aa_index", idx), ("aa_elo_gdpval_briefcase", elo), ("vals_index", vi)):
            d.to_csv(RAW / f"{name}.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
