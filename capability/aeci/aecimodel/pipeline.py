"""Orchestration: data -> backtests -> selection -> calibration -> live forecast -> outputs."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import time

import numpy as np
import pandas as pd

from . import backtest as bt
from . import data as dl
from . import mapping, scenarios, structural, vintage
from .candidates import ENS_MEMBERS, REGIME_WEIGHTS, Obs, all_candidates
from .common import (AS_OF, DATA_CUTOFF, HERE, HIST, HORIZONS_M, MODEL_VERSION, OUT, REPO, SCALE, SEED, dec_to_date,
                     month_ends, qsummary, rng, to_date, yr)
from .releases import ReleaseModel

CHECKPOINTS = ["2026-12-31", "2027-03-31", "2027-06-30", "2027-12-31"]
FAN_END = "2027-12-31"           # monthly fan published to here
SCENARIO_END = "2028-12-31"      # labelled scenario paths to here
N_LIVE = 8000

SOURCES = [
    "capability/aeci/data/raw/post_2026-12-04_figures.csv",
    "forecast/data/anthropic_releases.csv",
    "forecast/output/forecast.json",
    "capability/data/raw/aeci_all.csv",
    "capability/data/index_values.csv",
    "data/benchmarks.json",
]


def input_hash():
    h = hashlib.sha256()
    for s in SOURCES:
        h.update(s.encode())
        h.update((REPO / s).read_bytes())
    for p in sorted((HERE / "aecimodel").glob("*.py")) + [HERE / "run.py"]:
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def r2(x, d=2):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return round(float(x), d)


def records_history(t, y, names, dates):
    o = np.lexsort((y, t))
    out, m = [], -np.inf
    for i in o:
        if y[i] > m:
            out.append(dict(date=str(dates[i]), value=float(y[i]), model=str(names[i])))
            m = y[i]
    return out


def fan_rows(grid_dates, P, tested_until):
    rows = []
    for j, d in enumerate(grid_dates):
        q = qsummary(P[:, j])
        rows.append(dict(date=str(d), **q, beyond_tested=bool(yr(d) > tested_until + 1e-9)))
    return rows


def df_records(df, cols=None, nd=3):
    d = df if cols is None else df[cols]
    out = []
    for r in d.to_dict(orient="records"):
        rr = {}
        for k, v in r.items():
            if isinstance(v, (float, np.floating)):
                rr[k] = None if not np.isfinite(v) else round(float(v), nd)
            elif isinstance(v, (np.integer,)):
                rr[k] = int(v)
            elif isinstance(v, (np.bool_,)):
                rr[k] = bool(v)
            elif isinstance(v, (dt.date,)):
                rr[k] = str(v)
            else:
                rr[k] = v
        out.append(rr)
    return out


# ----------------------------------------------------------------------------------------


def run(verbose=True):
    t_start = time.time()
    log = (lambda *a: print(*a, flush=True)) if verbose else (lambda *a: None)
    D = dl.build_all(write=True)
    D = dl.load_all()
    models, oai, fits, eci = D["models"], D["openai"], D["fits"], D["eci"]
    site_problems = dl.check_against_site(models)

    # ---------------- frontier backtests
    res = {}
    for k, ser in enumerate(["internal", "released", "openai"]):
        t, y, l = bt.series_points(models, ser, oai)
        r = rng(100 + k)
        df, S = bt.run_series(t, y, l, r)
        df, W = bt.add_stacking(df, S, r)
        res[ser] = dict(df=df, summary=bt.summarize(df), stack_weights=W, samples=S)
        log(f"backtest {ser}: {len(df)} rows, {time.time() - t_start:.0f}s")

    sel = {}
    for k, ser in enumerate(["internal", "released"]):
        chosen, slog, dprim = bt.select(res[ser]["summary"], res[ser]["df"], rng(200 + k))
        sel[ser] = dict(chosen=chosen, log=slog, default_primary=dprim)
    chosen = sel["internal"]["chosen"]
    calib = bt.calibration(res["internal"]["df"], chosen, samples=res["internal"]["samples"])
    kmap = {int(r.h): (float(r.k_fit) if r.apply else 1.0) for r in calib.itertuples()}
    calib_rel = bt.calibration(res["released"]["df"], sel["released"]["chosen"], samples=res["released"]["samples"])
    # coverage of the selected model after the factor, per horizon (in-sample, by construction)
    cov_after = {int(h): bt.coverage_scaled(res["internal"]["df"][(res["internal"]["df"].model == chosen)
                                                                   & (res["internal"]["df"].h == h)], kmap[h], 80)
                 for h in kmap}

    paired = {}
    for ser in ("internal", "released", "openai"):
        df = res[ser]["df"]
        rows = []
        for m in sorted(df.model.unique()):
            for ref in ("ens", "twoline"):
                if m == ref:
                    continue
                pb = bt.paired_bootstrap(df, m, ref, rng(300), B=1000)
                for h, v in pb.items():
                    rows.append(dict(model=m, reference=ref, h=str(h), **v))
        paired[ser] = pd.DataFrame(rows)
    log(f"selection/calibration/paired done, {time.time() - t_start:.0f}s")

    # ---------------- structural backtests, vintage, mappings
    fam_pts = mapping.family_points(models, eci, fits)
    ver = fam_pts[fam_pts.source.str.startswith("card")]
    eci_extra = float(np.sqrt(np.mean((ver.value - ver.eci_crosscheck) ** 2))) if len(ver) else 0.0
    nr_bt = structural.backtest_next_release(models, fam_pts, rng(400))
    rel_bt = structural.backtest_released(models, rng(401))
    rel_all = pd.concat([res["released"]["df"], rel_bt], ignore_index=True)
    rel_sum = bt.summarize(rel_all)
    paired_struct = pd.DataFrame([dict(model=m, reference="ens", h=str(h), **v)
                                  for m in ("structural_dates_given", "structural_cadence")
                                  for h, v in bt.paired_bootstrap(rel_all, m, "ens", rng(402), B=1000).items()])
    vin = vintage.run(fits, models)
    co = mapping.card_overlap(fits)
    eci_loo, eci_form, _, eci_info = mapping.eci_mapping(models, eci)
    log(f"structural/vintage/mapping done, {time.time() - t_start:.0f}s")

    # ---------------- live forecast
    t0 = yr(AS_OF)
    ob = Obs(models.t_internal.values, models.aeci.values, t0, models.loss.values)
    last_obs = float(ob.t.max())
    tested_until = t0 + max(HORIZONS_M) / 12.0
    mdates = month_ends(AS_OF, SCENARIO_END)
    weekly = [to_date(AS_OF) + dt.timedelta(days=7 * i) for i in range(1, int((to_date(SCENARIO_END) - to_date(AS_OF)).days / 7) + 1)]
    grid_dates = sorted(set(mdates) | set(weekly) | {to_date(c) for c in CHECKPOINTS})
    grid = np.array([yr(d) for d in grid_dates])
    P_raw = structural.internal_paths(ob, grid, N_LIVE, rng(500), kmap=None, model=chosen)
    P = structural.internal_paths(ob, grid, N_LIVE, rng(500), kmap=kmap, model=chosen)
    look = structural.PathLookup(ob, grid, P)
    idx = {d: i for i, d in enumerate(grid_dates)}
    mi = [idx[d] for d in mdates]

    relm = ReleaseModel()
    r0 = float(models[models.kind == "released"].aeci.max())
    sims = {}
    for key in ("opus", "opus_overlay"):
        sims[key] = structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(600),
                                                 yr(SCENARIO_END), opus_key=key, eci_extra_sd=eci_extra)
    Rm = structural.released_frontier_paths(sims["opus"], r0, grid[mi])
    # comparison: the released-only statistical ensemble (public information only), with its own calibration
    rm_ = models[models.kind == "released"]
    ob_rel = Obs(rm_.t_public.values.astype(float), rm_.aeci.values, t0, rm_.loss.values)
    kmap_rel = {int(r.h): (float(r.k_fit) if r.apply else 1.0) for r in calib_rel.itertuples()}
    R_stat = structural.internal_paths(ob_rel, grid[mi], N_LIVE, rng(510), kmap=kmap_rel,
                                       model=sel["released"]["chosen"])
    Ro = structural.released_frontier_paths(sims["opus_overlay"], r0, grid[mi])
    Pm = P[:, mi]
    gap = Pm - Rm

    # next release per family
    nxt = {}
    nov = float(models[models.name == "Internal model Nov 2026"].aeci.iloc[0])
    sep = float(models[models.name == "Internal model Sep 2026"].aeci.iloc[0])
    for fam, key in (("opus", "opus"), ("opus_overlay", "opus_overlay"), ("sonnet", "opus"), ("fable", "opus"),
                     ("haiku", "opus")):
        f = "opus" if fam.startswith("opus") else fam
        Dd, V, te = sims[key][f][0]
        dates = [dec_to_date(x) for x in np.quantile(Dd, [0.1, 0.25, 0.5, 0.75, 0.9])]
        last = models[(models.kind == "released") & (models.family == f)].sort_values("t_public")
        prev = None
        if len(last):
            prev = dict(model=str(last.iloc[-1]["name"]), aeci=float(last.iloc[-1].aeci), basis="post")
        else:
            fp = fam_pts[fam_pts.family == f].sort_values("t_internal").iloc[-1]
            prev = dict(model=str(fp["name"]), aeci=r2(fp.value), basis=str(fp.source), sd=r2(fp.sd))
        nxt[fam] = dict(
            family=f, variant="judgement overlay (opus-pause-2026-12)" if fam == "opus_overlay" else "model line",
            aeci=qsummary(V), mean=r2(V.mean()),
            expected_date=dict(q10=str(dates[0]), q25=str(dates[1]), median=str(dates[2]), q75=str(dates[3]),
                               q90=str(dates[4])),
            p_release_by_2026_12_31=r2((Dd <= yr("2026-12-31")).mean(), 3),
            p_at_least_nov_internal=r2((V >= nov).mean(), 3), p_at_least_sep_internal=r2((V >= sep).mean(), 3),
            p_above_released_frontier=r2((V > r0).mean(), 3),
            predecessor=prev, release_forecaster=relm.summary(key if f == "opus" else f))

    # sensitivity of the next Opus / Fable to the freeze share
    freeze_sens = []
    for pf in (0.0, 0.5, 1.0):
        s = structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(700), yr("2027-06-30"),
                                         opus_key="opus", eci_extra_sd=eci_extra, p_freeze=pf)
        freeze_sens.append(dict(p_freeze=pf, opus_median=r2(np.median(s["opus"][0][1])),
                                fable_median=r2(np.median(s["fable"][0][1]))))

    # scenarios
    labels = ["end_2026", "mid_2027", "end_2027"]
    T_s = np.array([yr("2026-12-31"), yr("2027-06-30"), yr("2027-12-31")])
    reg_tab = scenarios.regime_table(ob, T_s, labels, 6000, rng(800))
    pre_tab = scenarios.pretraining_delay(ob, T_s, labels, 6000, rng(801))
    q_dates = [d for d in mdates if d.month in (3, 6, 9, 12)]
    reg_paths = scenarios.regime_paths(ob, np.array([yr(d) for d in q_dates]), 6000, rng(802))

    # candidate-by-candidate live medians at the checkpoints (transparency)
    cands = all_candidates()
    Tc = np.array([yr(c) for c in CHECKPOINTS])
    live_cands = []
    for nm, c in cands.items():
        s = c.sample(ob, Tc, 4000, rng(900))
        live_cands.append(dict(model=nm, **{c_: r2(np.median(s[:, j]), 1) for j, c_ in enumerate(CHECKPOINTS)}))

    # ---------------- assemble
    rel_models = models[models.kind == "released"]
    hist_int = records_history(models.t_internal.values, models.aeci.values, models.name.values,
                               models.internal_date.values)
    hist_rel = records_history(rel_models.t_public.values, rel_models.aeci.values, rel_models.name.values,
                               rel_models.public_date.values)
    fan_dates = [d for d in mdates if d <= to_date(SCENARIO_END)]
    out = dict(
        metadata=dict(
            model_version=MODEL_VERSION, as_of=AS_OF, data_cutoff=DATA_CUTOFF, scale=SCALE,
            scale_note=("Values are on the post's AECI fit only. Later system cards refit the whole scale (each refit "
                        "has stretched the recent top by 1.2-1.9x relative to the earlier card); a later value is "
                        "comparable only after an affine map onto this scale over shared models (see grading)."),
            input_hash=input_hash(), runtime_seconds=None, sources=SOURCES, seed_base=SEED,
            site_crosscheck_problems=site_problems, n_live_paths=N_LIVE,
            last_internal_observation=str(dec_to_date(last_obs)),
            tested_horizon_months=max(HORIZONS_M),
            fan_tested_until=str(dec_to_date(tested_until)),
        ),
        headline={},
        history=dict(internal_frontier=hist_int, released_frontier=hist_rel,
                     points=df_records(models[["name", "family", "kind", "series", "internal_date", "public_date",
                                               "aeci", "loss", "lag_days"]]),
                     openai=df_records(oai)),
        fan=dict(
            note=("Monthly quantiles of the internal frontier I(t) and released frontier R(t). Dates after "
                  f"{dec_to_date(tested_until)} are beyond the longest backtested horizon (12 months); "
                  f"dates after {FAN_END} are scenario territory (beyond_tested = true)."),
            internal=fan_rows(fan_dates, Pm, tested_until),
            internal_uncalibrated=fan_rows(fan_dates, P_raw[:, mi], tested_until),
            released=fan_rows(fan_dates, Rm, tested_until),
            released_opus_overlay=fan_rows(fan_dates, Ro, tested_until),
            released_statistical=fan_rows(fan_dates, R_stat, tested_until),
            released_statistical_note=("Comparison only: the released-only ensemble on public dates (no internal "
                                       "models, no release dates), with its own calibration. It beat the structural "
                                       "model's cadence variant in backtests at 6 and 12 months."),
            gap=fan_rows(fan_dates, gap, tested_until),
        ),
        next_release=nxt,
        scenarios=dict(
            weights=REGIME_WEIGHTS, definitions=dict(
                hold="the post-break slope continues", revert="the excess over the pre-break slope halves every 6 months",
                compound="the slope doubles every 12 months"),
            grounds=scenarios.GROUNDS,
            sensitivity_regime_weights=reg_tab, sensitivity_pretraining_delay=pre_tab,
            sensitivity_freeze_share=freeze_sens,
            paths=dict(dates=[str(d) for d in q_dates],
                       **{k: {kk: [r2(x, 1) for x in vv] for kk, vv in v.items()} for k, v in reg_paths.items()},
                       note=("Scenario paths from the regime model (piecewise trend + one regime per path). Beyond "
                             "2027-12-31 they are scenarios, not tested forecasts; above roughly 200 the scale itself is "
                             "an extrapolation (the post: many benchmarks in the index are saturating).")),
            live_candidate_medians=live_cands,
        ),
        backtest=dict(
            design=("Rolling monthly origins from 2024-11-01, horizons 3/6/12 months, targets on or before "
                    f"{DATA_CUTOFF}; information = models dated strictly before the origin (internal dates for I, "
                    "public dates for R). All folds reported."),
            internal=df_records(res["internal"]["summary"]), released=df_records(rel_sum),
            openai=df_records(res["openai"]["summary"]),
            primary_metric=dict(internal=df_records(bt.primary_metric(res["internal"]["summary"]).reset_index()),
                                released=df_records(bt.primary_metric(rel_sum).reset_index()),
                                openai=df_records(bt.primary_metric(res["openai"]["summary"]).reset_index())),
            selection=dict(internal=dict(chosen=chosen, default_primary=r2(sel["internal"]["default_primary"], 3),
                                         log=df_records(sel["internal"]["log"])),
                           released=dict(chosen=sel["released"]["chosen"],
                                         default_primary=r2(sel["released"]["default_primary"], 3),
                                         log=df_records(sel["released"]["log"]))),
            calibration=dict(internal=df_records(calib), released=df_records(calib_rel), applied_k=kmap,
                             cov80_after_k=cov_after),
            paired=dict(internal=df_records(paired["internal"]), released=df_records(paired["released"]),
                        openai=df_records(paired["openai"]), structural_released=df_records(paired_struct)),
            next_release=df_records(nr_bt),
            next_release_summary=_nr_summary(nr_bt),
            stack_weights_last=df_records(res["internal"]["stack_weights"].tail(3)),
        ),
        vintage={k: df_records(v) for k, v in vin.items()},
        mapping=dict(card_overlap=df_records(co), eci_loo=df_records(eci_loo), eci_form=eci_form,
                     eci_coef=eci_info, eci_extra_sd_from_card_disagreement=r2(eci_extra, 2),
                     family_points=df_records(fam_pts)),
    )
    out["headline"] = _headline(out, nov, sep, r0, kmap, chosen, sel, rel_sum)
    out["metadata"]["runtime_seconds"] = round(time.time() - t_start, 1)
    folds = pd.concat([res[s]["df"].assign(series=s) for s in res] + [rel_bt.assign(series="released")],
                      ignore_index=True)
    return out, folds, nr_bt


def _nr_summary(nr):
    rows = []
    for lead, g in nr.groupby("lead_m"):
        for c in ("structural_median", "twoline", "prev_family", "released_frontier", "internal_known"):
            e = g[f"err_{c}"]
            rows.append(dict(lead_m=int(lead), method=c, n=len(g), distinct_targets=int(g.target.nunique()),
                             rmse=float(np.sqrt((e ** 2).mean())), mae=float(e.abs().mean()), bias=float(e.mean())))
        rows.append(dict(lead_m=int(lead), method="structural (CRPS, coverage)", n=len(g),
                         distinct_targets=int(g.target.nunique()), crps=float(g.structural_crps.mean()),
                         cov50=float(g.cov50.mean()), cov80=float(g.cov80.mean()), cov95=float(g.cov95.mean())))
    return df_records(pd.DataFrame(rows))


def _headline(out, nov, sep, r0, kmap, chosen, sel, rel_sum):
    fi = {r["date"]: r for r in out["fan"]["internal"]}
    fr = {r["date"]: r for r in out["fan"]["released"]}
    pm = {r["model"]: r["crps"] for r in out["backtest"]["primary_metric"]["released"]}
    nr = out["next_release"]
    h = dict(
        scale="AECI, the fit in Anthropic's post of 2026-12-04 (Figure 2)",
        internal_frontier_now=dict(value=nov, model="Internal model Nov 2026", internal_date="2026-11-10"),
        released_frontier_now=dict(value=r0, model="Fable 5.2", public_date="2026-11-09"),
        internal_frontier={c: {k: fi[c][k] for k in ("median", "lo80", "hi80", "lo95", "hi95")} for c in CHECKPOINTS},
        released_frontier={c: {k: fr[c][k] for k in ("median", "lo80", "hi80", "lo95", "hi95")} for c in CHECKPOINTS},
        next_release={k: dict(median=v["aeci"]["median"], lo80=v["aeci"]["lo80"], hi80=v["aeci"]["hi80"],
                              expected_date=v["expected_date"]["median"]) for k, v in nr.items()},
        selected_model=chosen, calibration_k=kmap,
        notes=[
            f"Central model: '{chosen}' (equal-weight ensemble), kept by the pre-registered rule: no candidate beat it "
            "by 10% with a bootstrap interval below zero. It is also no better than the two-line rule (last value + "
            "trailing-12-month slope x elapsed time): the paired CRPS interval covers zero, and at 12 months the "
            "ensemble is worse.",
            "Every candidate under-predicted at 12 months: those folds straddle the 2025-26 acceleration (14 folds, 9 "
            "distinct targets, consecutive origins). The 12-month calibration factor (CRPS-optimal, applied because "
            "80% coverage was below 0.70) comes from that one episode; read the band beyond six months as "
            "low-confidence.",
            "The released-frontier fan and the next-release forecasts are the structural coupling (internal path, "
            "release forecaster dates, internal-to-public lag, family offset). In backtests its cadence variant "
            f"scored primary CRPS {pm.get('structural_cadence', float('nan')):.2f} against "
            f"{pm.get('ens', float('nan')):.2f} for the released-only ensemble (worse at 6 and 12 months); with "
            f"release dates given it scored {pm.get('structural_dates_given', float('nan')):.2f}.",
            "Sonnet and Haiku are not in the post: their offsets below the frontier rest on card values mapped onto "
            "the post's scale (Sonnet 5.5, Haiku 5.5) and public-ECI mappings (earlier models), with the mapping "
            "error carried. Haiku's next release is about seven months out, beyond any tested lead.",
            "Historically the internal frontier is only a lower bound before Aug 2026 (the post shows no earlier "
            "unreleased model). The whole series is on a scale fitted in Dec 2026, after the fact.",
        ],
    )
    return h


# ----------------------------------------------------------------------------------------


def predictions_from(out):
    """Frozen predictions with grading rules and expiry."""
    preds = []
    rule_post = ("Resolves on the first AECI value Anthropic publishes for this model: on the post's scale if published "
                 "on it; otherwise on the later fit, mapped onto the post's scale by an affine map fitted on the models "
                 "both fits share (at least four, the most recent frontier models first), with the map's residual sd "
                 "added to the predictive spread when scoring. Scored by CRPS, PIT and 50/80/95% interval hits.")
    exp = {"opus": "2027-09-30", "opus_overlay": "2027-09-30", "sonnet": "2027-12-31", "fable": "2027-12-31",
           "haiku": "2028-06-30"}
    for k, v in out["next_release"].items():
        preds.append(dict(id=f"next_{k}", quantity=f"AECI of the next {v['family'].capitalize()} release"
                          + (" (judgement-overlay variant)" if k == "opus_overlay" else ""),
                          family=v["family"], variant=v["variant"], **v["aeci"],
                          expected_date=v["expected_date"]["median"], resolution=rule_post
                          + (" A Fable release resolves on the Fable value; a Mythos-only value counts only if no "
                             "Fable value is published." if v["family"] == "fable" else "")
                          + (" If the model's card prints no AECI, the prediction expires unresolved."
                             if v["family"] in ("sonnet", "haiku") else ""),
                          expires=exp[k]))
    for series, key, exp_months in (("internal", "internal", 18), ("released", "released", 9)):
        fan = {r["date"]: r for r in out["fan"][key]}
        for c in CHECKPOINTS:
            r = fan[c]
            e = to_date(c)
            y, mth = divmod(e.month - 1 + exp_months, 12)
            expires = str(dt.date(e.year + y, mth + 1, 28))
            if series == "internal":
                rule = ("Resolves when Anthropic publishes AECI values for its internal models covering this date: "
                        "the highest value among models (released or internal) with internal date on or before it, "
                        "mapped onto the post's scale as for releases if on a later fit. Expires if no such "
                        "disclosure appears by the expiry date.")
            else:
                rule = ("Resolves as the highest AECI among Claude models publicly released (general or restricted "
                        "availability) on or before this date, using each model's first published value, mapped onto "
                        "the post's scale as for releases. Gradeable once every frontier-family model released by the "
                        "date has a published value, or at expiry with the values then available (stated).")
            preds.append(dict(id=f"{series}_frontier_{c}", quantity=f"{series.capitalize()} frontier AECI on {c}",
                              **{k: r[k] for k in ("lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95")},
                              resolution=rule, expires=expires))
    return dict(model_version=MODEL_VERSION, issued=AS_OF, scale=SCALE, status="open", predictions=preds)


def write_outputs(out, folds, nr_bt):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "aeci_forecast.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    cols = [c for c in folds.columns if c not in ()]
    folds.sort_values(["series", "model", "h", "origin"]).to_csv(OUT / "backtest_folds.csv", index=False,
                                                                  float_format="%.4f")
    nr_bt.to_csv(OUT / "backtest_next_release.csv", index=False, float_format="%.4f")
    p = HIST / f"predictions_{AS_OF}_{MODEL_VERSION}.json"
    preds = predictions_from(out)
    return p, preds


def freeze_predictions(out):
    """Write history/predictions_<as_of>_<version>.json once; never overwritten."""
    HIST.mkdir(exist_ok=True, parents=True)
    p = HIST / f"predictions_{AS_OF}_{MODEL_VERSION}.json"
    if p.exists():
        return p, False
    p.write_text(json.dumps(predictions_from(out), indent=1, allow_nan=False) + "\n")
    # earlier versions issued for the same date are superseded (they were never published or graded)
    for q in sorted(HIST.glob(f"predictions_{AS_OF}_aeci-v*.json")):
        if q.name != p.name:
            d = json.loads(q.read_text())
            if d.get("status") == "open":
                d["status"] = f"superseded by {MODEL_VERSION} before publication; never graded"
                q.write_text(json.dumps(d, indent=1) + "\n")
    return p, True
