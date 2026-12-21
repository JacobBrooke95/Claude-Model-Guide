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
FAN_END = "2027-12-31"           # monthly fan to here; after MAIN_CHART_END only as a labelled scenario
MAIN_CHART_END = "2027-06-30"
DISPLAY_CAP = 200.0
SCENARIO_END = "2028-12-31"      # labelled scenario paths to here
N_LIVE = 8000
RELEASE_CHECK_DATES = ["2026-12-31", "2027-01-31", "2027-03-31"]   # P(release by ...); 12-31 is days away in v3.2
DEP_DATE = "2027-01-31"          # date of the release-date dependence table (2026-12-31 until v3.1)
DISPLAY_CAVEATS = [
    "All values are on the single AECI fit in Anthropic's 4 December 2026 post; later system cards refit the scale, so their numbers are not directly comparable. Today's released value, 183.6, is an early version of Opus 5.6 (Model 6), read off an Anthropic figure (about \u00b10.2); the released model has no separate value, and Sonnet 5.6 has none.",
    "In backtests the internal-frontier forecast ran low: by about 1 point at 3 months, 3 at 6 and 10 at 12, the 12-month misses all from one episode (2025\u201326).",
    "Released-frontier band: an equal mix of a structural model and a simple trend model; the structural part lost its backtest at 6\u201312 months and its live form is untested.",
    "Next-release values are modelled from only 3\u20135 past offsets. The November internal model (186.3) is no longer counted as a possible release: Anthropic says it has not deployed it publicly and does not plan to.",
    "Above about 200 the index itself is not well defined; the fan is cut at 200, and anything beyond mid-2027 is a scenario, not a tested forecast.",
]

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


def run(verbose=True, write_data=True):
    """write_data=False (run.py --check --rerun) rebuilds the tables in memory and writes nothing."""
    t_start = time.time()
    log = (lambda *a: print(*a, flush=True)) if verbose else (lambda *a: None)
    D = dl.build_all(write=write_data)
    D = dl.load_all() if write_data else dl.normalise(D)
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
    # v3: tested horizon counted from the last observation (pre-registration), not the run date
    tested_until = last_obs + max(HORIZONS_M) / 12.0
    mdates = month_ends(AS_OF, SCENARIO_END)
    weekly = [to_date(AS_OF) + dt.timedelta(days=7 * i) for i in range(1, int((to_date(SCENARIO_END) - to_date(AS_OF)).days / 7) + 1)]
    grid_dates = sorted(set(mdates) | set(weekly) | {to_date(c) for c in CHECKPOINTS})
    grid = np.array([yr(d) for d in grid_dates])
    # v3: the published internal band is the uncalibrated ensemble, with its backtest bias stated;
    # v2's widened band is kept in the JSON for reference only
    P = structural.internal_paths(ob, grid, N_LIVE, rng(500), kmap=None, model=chosen)
    P_k = structural.internal_paths(ob, grid, N_LIVE, rng(500), kmap=kmap, model=chosen)
    look = structural.PathLookup(ob, grid, P)
    idx = {d: i for i, d in enumerate(grid_dates)}
    mi = [idx[d] for d in mdates]
    isum = res["internal"]["summary"]
    bias = {int(r["h"]): round(float(r["bias"]), 2) for _, r in isum[isum.model == chosen].iterrows()}

    relm = ReleaseModel()
    # v3.2: the released frontier is an early version of Opus 5.6 (not in the post): a floor for the live released
    # paths only, never a point in the fitted series or the backtests
    live = dl.live_released()
    r_post = float(models[models.kind == "released"].aeci.max())
    r0 = max(r_post, live["aeci"])
    end = yr(SCENARIO_END)
    # v3.2: the pause variant exists only while the release forecast carries the overlay
    variants = ("model", "pause") if relm.overlay is not None else ("model",)
    has_pause = "pause" in variants
    sims = {v: structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(600), end, variant=v,
                                            eci_extra_sd=eci_extra) for v in variants}
    # with every case-(a) weight at 0 the graded prediction IS case b, so the two share their draws
    sims_b = sims if not any(structural.P_FREEZE_BY_FAMILY.values()) else {
        v: structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(601), end, variant=v,
                                        eci_extra_sd=eci_extra, p_freeze=0.0) for v in variants}
    R_struct = structural.released_frontier_paths(sims["model"], r0, grid[mi])
    rm_ = models[models.kind == "released"]
    ob_rel = Obs(rm_.t_public.values.astype(float), rm_.aeci.values, t0, rm_.loss.values)
    R_stat = structural.internal_paths(ob_rel, grid[mi], N_LIVE, rng(510), kmap=None, model=sel["released"]["chosen"])
    R_stat = np.maximum(R_stat, r0)                                # v3.2: floored at the live released frontier
    half = N_LIVE // 2
    R_mix = np.vstack([R_struct[:half], R_stat[:half]])            # v3 headline: equal-weight mixture
    R_mix_pause = np.vstack([structural.released_frontier_paths(sims["pause"], r0, grid[mi])[:half],
                             R_stat[:half]]) if has_pause else None
    Pm = P[:, mi]
    gap = Pm - R_struct

    def p_any(sm, by, fams=("opus", "sonnet", "fable", "haiku")):
        first = np.min(np.vstack([sm[f][0][0] for f in fams]), axis=0)
        return float((first <= yr(by)).mean())

    def p_table(target, fams):
        return {d: dict(model=r2(p_any(sims["model"], d, fams), 3),
                        pause=r2(p_any(sims["pause"], d, fams), 3) if has_pause else None,
                        forecaster=r2(relm.fc["targets"][target]["with_signals"]["by"][d], 3)) for d in RELEASE_CHECK_DATES}

    joint = dict(
        rho=structural.RHO,
        pause_variant=has_pause,
        pause_variant_note=None if has_pause else ("The release forecast carries no pause overlay (retired when Opus 5.6 "
                                                   "shipped on 2026-12-21), so there is no pause variant."),
        p_any_release_by=p_table("any", ("opus", "sonnet", "fable", "haiku")),
        p_frontier_release_by=p_table("frontier", ("opus", "fable")),
        note=("The forecaster's own 'any' and 'frontier' aggregates combine the families as if independent "
              "(its engine's agg2), so they are an upper reference, not evidence about dependence. rho = 0.5 is "
              "a judgement: whatever holds up one family's release tends to hold up the others'."),
        rho_sensitivity_date=DEP_DATE, rho_sensitivity=[],
    )
    for rho in (0.0, 0.5, 1.0):
        sm = structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(602), yr(DEP_DATE),
                                          variant="model", rho=rho, eci_extra_sd=eci_extra)
        Rr = structural.released_frontier_paths(sm, r0, np.array([yr(DEP_DATE)]))
        joint["rho_sensitivity"].append(dict(rho=rho, p_any=r2(p_any(sm, DEP_DATE), 3),
                                             released_frontier_median_structural=r2(np.median(Rr), 2),
                                             p_new_released_record=r2((Rr[:, 0] > r0).mean(), 3)))

    # next release per family (v3): two labelled cases and the forecaster's dates
    nxt = {}
    nov = float(models[models.name == "Internal model Nov 2026"].aeci.iloc[0])

    rel_tab = dl.releases()
    rel_tab = rel_tab[rel_tab.date <= to_date(DATA_CUTOFF)]

    def predecessor(f):
        """The family's latest release. v3.2: Opus 5.6 carries Model 6's value; Sonnet 5.6 has none, so its last valued
        sibling is given beside it."""
        last = rel_tab[[dl.family_of(x) == f for x in rel_tab.release_id]].sort_values("date").iloc[-1]
        if last.release_id == live["release_id"]:
            return dict(model=live["name"], aeci=r2(live["aeci"]), basis=f"{live['label']}; read off a figure ({live['accuracy']})",
                        sd=None)
        valued = _last_valued(f)
        ids = set(fam_pts[fam_pts.family == f].release_id)
        if last.release_id in ids or f == "fable":       # a Mythos twin shares its Fable's value
            return valued
        return dict(model=str(last.model).replace("Claude ", ""), aeci=None, sd=None,
                    basis="no AECI value: its system card plots it without a number and prints none", last_valued=valued)

    def _last_valued(f):
        fp = fam_pts[(fam_pts.family == f) & ~fam_pts.name.str.contains("no thinking")].copy()
        fp["pub"] = [yr(d) for d in fp.public_date]
        r = fp.sort_values("pub").iloc[-1]
        return dict(model=str(r["name"]), aeci=r2(r.value), basis=str(r.source), sd=r2(r.sd))

    a_note = ("Weight 0 since v3.2: this is Anthropic's Model 7, of which its 2026-12-10 AI R&D risk update says 'we have not "
              "publicly deployed this model and do not plan to'. The value is Anthropic's own, on the post's scale.")
    fam_vars = [("opus", "model")] + ([("opus_overlay", "pause")] if has_pause else []) + [("sonnet", "model"), ("fable", "model")]
    for fam, var in fam_vars:
        f = "opus" if fam.startswith("opus") else fam
        Dd, Vmix, _ = sims[var][f][0]
        _, Vb, _ = sims_b[var][f][0]
        w_a = structural.P_FREEZE_BY_FAMILY[f]
        dates = [dec_to_date(x) for x in np.quantile(Dd, [0.1, 0.25, 0.5, 0.75, 0.9])]
        nxt[fam] = dict(
            family=f, in_headline=True,
            headline_number=("case b (low confidence: rests on three 2026 offsets)" if f == "sonnet" else
                             "both cases" if w_a > 0 else "case b (modelled; case a ruled out)"),
            variant=("dates: Opus judgement overlay, the pause applied to Opus, Fable and Sonnet together"
                     if var == "pause" else "dates: release forecaster model line"),
            case_a=dict(label="if the Nov 2026 internal model ships under this name", aeci=nov, weight=w_a,
                        ruled_out=w_a == 0, note=a_note if w_a == 0 else
                        "Anthropic's own value on the post's scale; a later system card will refit it"),
            case_b=dict(label="if a different checkpoint ships (modelled)", aeci=qsummary(Vb), mean=r2(Vb.mean()),
                        p_at_least_nov_internal=r2((Vb >= nov - 1e-9).mean(), 3),
                        p_above_released_frontier=r2((Vb > r0).mean(), 3)),
            mixture=dict(label=(f"case a with probability {w_a}, else case b (the graded prediction)" if w_a > 0 else
                                "case b alone (the graded prediction; case a has weight 0)"),
                         case_a_weight=w_a,
                         aeci=qsummary(Vmix)),
            aeci=qsummary(Vmix),
            expected_date=dict(q10=str(dates[0]), q25=str(dates[1]), median=str(dates[2]), q75=str(dates[3]),
                               q90=str(dates[4])),
            p_release_by={d: r2((Dd <= yr(d)).mean(), 3) for d in RELEASE_CHECK_DATES},
            predecessor=predecessor(f), release_forecaster=relm.summary("opus_overlay" if var == "pause" else f))
    # Haiku: not a headline number; its offset below the internal frontier at its release
    offs_h, sds_h = structural.offset_pool(fam_pts, "haiku", eci_extra_sd=eci_extra)
    Oh = structural.sample_offsets(offs_h, sds_h, N_LIVE, rng(603), structural.SMALL_N_SD["haiku"])
    Dh = sims_b["model"]["haiku"][0][0]
    med_h = float(np.median(Dh))
    Lh = rng(604).choice(structural.lag_pool(models), N_LIVE) / 365.0
    Vh_at_median = look.at(np.full(N_LIVE, med_h) - Lh) - Oh
    hd = [dec_to_date(x) for x in np.quantile(Dh, [0.1, 0.25, 0.5, 0.75, 0.9])]
    nxt["haiku"] = dict(
        family="haiku", in_headline=False,
        label="offset below the internal frontier at its release (not a headline number)",
        offset_below_internal_frontier=qsummary(Oh), offsets_observed=[r2(x) for x in offs_h],
        aeci_if_released_on_median_date=qsummary(Vh_at_median),
        expected_date=dict(q10=str(hd[0]), q25=str(hd[1]), median=str(hd[2]), q75=str(hd[3]), q90=str(hd[4])),
        note=("Two observed Haiku offsets (Haiku 4.5 via public ECI, Haiku 5.5 via its card); the release is about "
              "seven months out, beyond any tested lead. Read: the next Haiku is expected to sit this far below "
              "whatever the internal frontier is when it ships."),
        predecessor=predecessor("haiku"), release_forecaster=relm.summary("haiku"))

    # v3.2: what the case-(a) decision does to Fable (v3.1 used 0.5), and what the released floor does. Common random
    # numbers (the live run's seed), so each pair of rows differs only in the assumption.
    def released_mix(sm, floor):
        Rs = structural.released_frontier_paths(sm, floor, grid[mi])
        Rt = structural.internal_paths(ob_rel, grid[mi], N_LIVE, rng(510), kmap=None, model=sel["released"]["chosen"])
        M = np.vstack([Rs[:half], np.maximum(Rt, floor)[:half]])
        return {c: {k: v for k, v in qsummary(M[:, mdates.index(to_date(c))]).items() if k in ("median", "lo80", "hi80")}
                for c in CHECKPOINTS}

    fable_sens = []
    for w in (0.0, 0.5):
        s_ = structural.simulate_releases(look, relm, fam_pts, models, N_LIVE, rng(600), end, variant="model",
                                          eci_extra_sd=eci_extra, p_freeze=dict(structural.P_FREEZE_BY_FAMILY, fable=w))
        q = qsummary(s_["fable"][0][1])
        fable_sens.append(dict(case_a_weight=w, **{k: q[k] for k in ("median", "lo50", "hi50", "lo80", "hi80")},
                               released_frontier=released_mix(s_, r0)))
    floor_sens = [dict(floor=fl, basis=b, released_frontier=released_mix(sims["model"], fl)) for fl, b in
                  ((r0, live["label"]), (r_post, "Fable 5.2, the highest released model in the post"))]

    # v3 (review major 4): released-only sensitivity of the internal series (drop the three internal models)
    mr = models[models.kind == "released"]
    t_r, y_r, l_r = mr.t_internal.values, mr.aeci.values, mr.loss.values
    df_ro, _ = bt.run_series(t_r, y_r, l_r, rng(110), candidates={k: v for k, v in all_candidates().items()
                                                                     if k in ENS_MEMBERS + ["twoline"]})
    g_full = res["internal"]["df"]
    cmp12 = []
    for _, r in df_ro[(df_ro.model == "ens") & (df_ro.h == 12)].iterrows():
        full = g_full[(g_full.model == "ens") & (g_full.h == 12) & (g_full.origin == r.origin)]
        cmp12.append(dict(origin=str(r.origin), y_released_only=r2(r.y), err_released_only=r2(r.y - r["median"]),
                          y_with_internal=r2(full.y.iloc[0]),
                          err_with_internal=r2(full.y.iloc[0] - full["median"].iloc[0])))
    ob_ro = Obs(t_r, y_r, t0, l_r)
    Tc = np.array([yr(c) for c in CHECKPOINTS])
    P_ro = structural.internal_paths(ob_ro, Tc, N_LIVE, rng(520), model=chosen)

    def slope12(o):
        from .candidates import trailing_records
        tt, yy = trailing_records(o, 1.0, 3)
        return float(np.polyfit(tt, yy, 1)[0])

    released_only = dict(
        note=("The post shows unreleased models only from Aug 2026, a measurement break. The internal series is "
              "re-run here with the three internal models dropped (released models at internal dates only)."),
        trailing_12m_slope=dict(with_internal=r2(slope12(ob), 1), released_only=r2(slope12(ob_ro), 1)),
        live_medians_released_only={c: r2(np.median(P_ro[:, j]), 1) for j, c in enumerate(CHECKPOINTS)},
        live_medians_published={c: r2(np.median(P[:, idx[to_date(c)]]), 1) for c in CHECKPOINTS},
        backtest_summary_released_only=df_records(bt.summarize(df_ro)),
        twelve_month_folds=cmp12)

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
    if live["aeci"] > r_post:
        hist_rel.append(dict(date=str(live["public_date"]), value=live["aeci"], model=live["label"]))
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
                     live_released=dict(live, public_date=str(live["public_date"]),
                                        note=("The live released frontier. Not in the post, so not among `points`, the fitted "
                                              "series or the backtests; it only floors the live released paths and is the next "
                                              "Opus's predecessor. The Opus 5.6 system card's own AECI chart (Figure 8.2.A, a "
                                              "later fit, no printed numbers) also shows Opus 5.6 by its first snapshot's score.")),
                     points=df_records(models[["name", "family", "kind", "series", "internal_date", "public_date",
                                               "aeci", "loss", "lag_days"]]),
                     openai=df_records(oai)),
        display=dict(
            caveats=DISPLAY_CAVEATS,
            main_chart_until=MAIN_CHART_END, scenario_until=FAN_END, cap=DISPLAY_CAP,
            cap_note=("Above about 200 the index itself stops being well defined (the post: many of its benchmarks "
                      "are saturating). Draw the fan up to the cap and mark where it is cut."),
            main_chart_note=(f"Main chart: {AS_OF} to {MAIN_CHART_END}. {MAIN_CHART_END} to {FAN_END}: labelled "
                             "scenario only. Later: scenario paths (scenarios.paths)."),
        ),
        fan=dict(
            note=("Monthly quantiles of the internal frontier I(t) and released frontier R(t). Dates after "
                  f"{dec_to_date(tested_until)} (12 months after the last observation, "
                  f"{dec_to_date(last_obs)}) are beyond the longest backtested horizon (beyond_tested = true)."),
            internal=fan_rows(fan_dates, Pm, tested_until),
            internal_note=("Uncalibrated equal-weight ensemble. In backtests it was biased low (actual minus median): "
                           f"{bias.get(3)} at 3 months, {bias.get(6)} at 6, {bias.get(12)} at 12; its 80% band covered "
                           "0.78 / 0.70 / 0.36. The 12-month misses all came from one episode (2025-26)."),
            internal_bias_by_horizon_months=bias,
            internal_widened_v2_reference=fan_rows(fan_dates, P_k[:, mi], tested_until),
            released=fan_rows(fan_dates, R_mix, tested_until),
            released_note=("Equal-weight mixture of the structural model (internal path, forecaster dates with "
                           "correlated families, lags, offsets) and the released-only statistical ensemble. The "
                           "structural model lost to the statistical one in backtests at 6-12 months."),
            released_floor=dict(value=r0, basis=live["label"]),
            released_pause_variant=fan_rows(fan_dates, R_mix_pause, tested_until) if has_pause else None,
            released_structural=fan_rows(fan_dates, R_struct, tested_until),
            released_statistical=fan_rows(fan_dates, R_stat, tested_until),
            gap=fan_rows(fan_dates, gap, tested_until),
            gap_note="Internal minus released frontier along the structural model's own paths.",
        ),
        release_dates_joint=joint,
        next_release=nxt,
        released_only_sensitivity=released_only,
        scenarios=dict(
            weights=REGIME_WEIGHTS, definitions=dict(
                hold="the post-break slope continues", revert="the excess over the pre-break slope halves every 6 months",
                compound="the slope doubles every 12 months"),
            grounds=scenarios.GROUNDS,
            sensitivity_regime_weights=reg_tab, sensitivity_pretraining_delay=pre_tab,
            sensitivity_fable_case_a_weight=fable_sens,
            fable_case_a_weight_note=("v3.2 uses 0 (a judgement: Anthropic says it does not plan to deploy the Nov 2026 model "
                                      "publicly); v3.1 used 0.5. Opus and Sonnet have no such row: their first post-pause "
                                      "releases shipped on 2026-12-21."),
            sensitivity_released_floor=floor_sens,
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
    out["headline"] = _headline(out, nov, live, r0, kmap, chosen, sel, rel_sum)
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


def _headline(out, nov, live, r0, kmap, chosen, sel, rel_sum):
    fi = {r["date"]: r for r in out["fan"]["internal"]}
    fr = {r["date"]: r for r in out["fan"]["released"]}
    pm = {r["model"]: r["crps"] for r in out["backtest"]["primary_metric"]["released"]}
    nr = out["next_release"]
    bias = out["fan"]["internal_bias_by_horizon_months"]
    keys = ("median", "lo80", "hi80", "lo95", "hi95")
    main = [c for c in CHECKPOINTS if c <= MAIN_CHART_END]
    h = dict(
        scale="AECI, the fit in Anthropic's post of 2026-12-04 (Figure 2)",
        internal_frontier_now=dict(value=nov, model="Internal model Nov 2026", internal_date="2026-11-10"),
        released_frontier_now=dict(value=r0, model=live["label"], public_date=str(live["public_date"]),
                                   value_type=live["value_type"], accuracy=live["accuracy"]),
        internal_frontier={c: {k: fi[c][k] for k in keys} for c in main},
        released_frontier={c: {k: fr[c][k] for k in keys} for c in main},
        scenario_end_2027=dict(label="labelled scenario, beyond the main chart",
                               internal={k: fi[FAN_END][k] for k in keys}, released={k: fr[FAN_END][k] for k in keys}),
        next_release={k: dict(headline_number=v["headline_number"], case_a_weight=v["mixture"]["case_a_weight"],
                              case_a_nov_model_ships=v["case_a"]["aeci"],
                              case_b_other_checkpoint=dict(median=v["case_b"]["aeci"]["median"],
                                                           lo80=v["case_b"]["aeci"]["lo80"],
                                                           hi80=v["case_b"]["aeci"]["hi80"]),
                              expected_date=v["expected_date"]["median"])
                      for k, v in nr.items() if v.get("in_headline")},
        haiku=dict(in_headline=False, offset_below_internal_frontier=nr["haiku"]["offset_below_internal_frontier"],
                   expected_date=nr["haiku"]["expected_date"]["median"]),
        selected_model=chosen, calibration="none applied in v3 (bias stated instead)",
        internal_bias_by_horizon_months=bias,
        notes=[
            f"Internal frontier: the equal-weight ensemble, kept by the pre-registered rule, and no better than the "
            "two-line rule (last value + trailing-12-month slope x elapsed time). Its band is published uncalibrated; "
            f"in backtests it ran low by {bias.get(3)} / {bias.get(6)} / {bias.get(12)} at 3 / 6 / 12 months, the "
            "12-month misses from one episode (2025-26), ranging 0.6 to 19.9.",
            "The post shows unreleased models only from Aug 2026. Dropping them lowers the trailing slope and the "
            "end-2027 median (released_only_sensitivity).",
            "Released frontier: an equal-weight mixture of the structural model and the released-only statistical "
            f"ensemble. In backtests the structural model's cadence variant scored {pm.get('structural_cadence', float('nan')):.2f} "
            f"against {pm.get('ens', float('nan')):.2f} for the statistical ensemble, and was worse at 12 months even "
            "with release dates given; the live variant (forecaster dates, correlated families) is untested.",
            "Next releases are modelled (case b: a checkpoint other than the Nov 2026 internal model). That model, case a, has "
            "weight 0: Anthropic says it has not deployed it publicly and does not plan to. Opus and Fable rest on five "
            "offsets; Sonnet on three (2026 onward); intervals are wide because the evidence is thin.",
            f"Released frontier today: {r0}, the value of an early version of Opus 5.6 (Model 6), read off Anthropic's working-paper "
            "figure on the post's fit (about \u00b10.2). The released Opus 5.6 is not separately valued; Sonnet 5.6 has no AECI value "
            "(its card says only that it is 'very similar to Claude Opus 5.5').",
            "Haiku is not a headline number: two observed offsets and a release about seven months out.",
            "Above about 200 the index itself is an extrapolation; the end-2027 fan is a labelled scenario.",
        ],
    )
    return h


# ----------------------------------------------------------------------------------------

QUALIFYING = {
    "opus": ("the first model publicly released (general or restricted availability, publicly announced) after "
             "2026-12-21 under the Opus name with a version number above 5.6 (e.g. Opus 5.7, Opus 6). Dated "
             "snapshots, renames, price changes and re-releases of Opus 5.6 or earlier do not count."),
    "sonnet": ("the first model publicly released after 2026-12-21 under the Sonnet name with a version number above "
               "5.6. Snapshots, renames and re-releases do not count."),
    "fable": ("the first model publicly released after 2026-12-21 under the Fable or Mythos name with a version "
              "number above 5.2; a Fable value is used when published, a Mythos value only if no Fable value is."),
    "haiku": ("the first model publicly released after 2026-12-21 under the Haiku name with a version number above "
              "5.5."),
}
# v3.2: resolutions.csv is keyed on prediction_id alone. aeci-v3.1's next_opus / next_sonnet (Opus 5.6, Sonnet 5.6) are
# still open, so the predictions about the releases after those need ids of their own: one resolution row must never
# grade both. next_fable and next_haiku_offset keep their ids, because both versions predict the same release.
PRED_ID = {"opus": "next_opus_after_5_6", "opus_overlay": "next_opus_after_5_6_overlay", "sonnet": "next_sonnet_after_5_6",
           "fable": "next_fable"}


def predictions_from(out):
    """Frozen predictions with qualifying-release definitions, grading rules and expiry."""
    preds = []
    rule_post = ("Resolves on the first AECI value Anthropic publishes for the qualifying model: on the post's scale "
                 "if published on it; otherwise on the later fit, mapped onto the post's scale by grade.py using every "
                 "model that fit prints which is also in the post (affine with 4 or more shared models; a shift on "
                 "the shared models with an inflated sd with 1-3; unresolvable with none), with the map's residual "
                 "sd added to the predictive spread. Scored by CRPS, PIT and 50/80/95% interval hits.")
    exp = {"opus": "2027-09-30", "opus_overlay": "2027-09-30", "sonnet": "2027-12-31", "fable": "2027-12-31"}
    for k, v in out["next_release"].items():
        if k == "haiku":
            continue
        f = v["family"]
        preds.append(dict(id=PRED_ID[k], quantity=f"AECI of the next {f.capitalize()} release"
                          + (" (pause-variant dates)" if k == "opus_overlay" else ""),
                          family=f, variant=v["variant"], **v["mixture"]["aeci"],
                          case_a=v["case_a"]["aeci"], case_a_weight=v["mixture"]["case_a_weight"], case_b=v["case_b"]["aeci"],
                          expected_date=v["expected_date"]["median"], qualifying_release=QUALIFYING[f],
                          resolution=rule_post + (" If the model's card prints no AECI, the prediction expires "
                                                  "unresolved." if f == "sonnet" else ""),
                          expires=exp[k]))
    hk = out["next_release"]["haiku"]
    preds.append(dict(id="next_haiku_offset",
                      quantity="Offset of the next Haiku below the internal frontier at its internal date",
                      family="haiku", **hk["offset_below_internal_frontier"], qualifying_release=QUALIFYING["haiku"],
                      resolution=("Resolves when both the next Haiku's AECI and the internal frontier at its internal "
                                  "date are published (mapped onto the post's scale as above): offset = internal "
                                  "frontier - Haiku value. Needs Anthropic to disclose its internal frontier again; "
                                  "expires unresolved on 2028-06-30 if either value is missing, which is likely."),
                      expires="2028-06-30"))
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
                        "each mapped onto the post's scale from its own fit. Expires if no such disclosure appears "
                        "by the expiry date.")
            else:
                rule = ("Resolves as the highest AECI among Claude models publicly released (general or restricted "
                        "availability) on or before this date, using each model's first published value mapped onto "
                        "the post's scale from its own fit (grade.py takes the maximum over one resolution row per "
                        "model). Gradeable once every frontier-family model released by the date has a published "
                        "value, or at expiry with the values then available (stated). The forecast is floored at "
                        f"{out['fan']['released_floor']['value']}, an early version of Opus 5.6; the released Opus 5.6 is not "
                        "separately valued, so its own first value, if lower, could resolve this below the floor.")
            preds.append(dict(id=f"{series}_frontier_{c}", quantity=f"{series.capitalize()} frontier AECI on {c}",
                              **{k: r[k] for k in ("lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95")},
                              beyond_main_chart=c > MAIN_CHART_END, resolution=rule, expires=expires))
    return dict(model_version=MODEL_VERSION, issued=AS_OF, scale=SCALE, status="open",
                earlier_open_files=("history/predictions_2026-12-05_aeci-v3.1.json stays open and is graded on its own terms: its "
                                    "next_opus and next_sonnet are about Opus 5.6 and Sonnet 5.6."),
                display_cap_note="Quantiles above about 200 lie where the index itself is an extrapolation.",
                predictions=preds)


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
