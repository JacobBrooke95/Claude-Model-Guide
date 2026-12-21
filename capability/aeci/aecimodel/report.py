"""Generated tables for METHODS.md (between the GENERATED markers). Every number in that block
is written from output/aeci_forecast.json by run.py; do not edit it by hand."""
from __future__ import annotations

import re

from .common import HERE

BEGIN, END = "<!-- BEGIN GENERATED -->", "<!-- END GENERATED -->"


def fmt(v, nd=2):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def table(rows, cols, headers=None, nd=2):
    if not rows:
        return "_(none)_\n"
    headers = headers or cols
    s = "| " + " | ".join(headers) + " |\n|" + "---|" * len(cols) + "\n"
    for r in rows:
        s += "| " + " | ".join(fmt(r.get(c), nd) for c in cols) + " |\n"
    return s


ORDER = ["naive", "twoline", "lin12", "pw", "llt", "gp", "logistic", "logistic_cap", "record", "loss", "regime", "ens", "stack",
         "structural_dates_given", "structural_cadence"]


def _sorted(rows):
    return sorted(rows, key=lambda r: (ORDER.index(r["model"]) if r["model"] in ORDER else 99, r.get("h", 0)))


def generate(out) -> str:
    b, m, v, s = out["backtest"], out["metadata"], out["vintage"], out["scenarios"]
    L = []
    L.append(f"Model version `{m['model_version']}`, as of {m['as_of']} (data cut-off {m['data_cutoff']}). "
             f"Input hash `{m['input_hash'][:16]}`.\n")
    # backtests
    cols = ["model", "h", "n", "distinct_targets", "rmse", "mae", "bias", "crps", "cov50", "cov80", "cov95", "width80"]
    hdr = ["Model", "h (months)", "n", "Distinct targets", "RMSE", "MAE", "Bias (actual - median)", "CRPS",
           "Cov 50%", "Cov 80%", "Cov 95%", "Mean 80% width"]
    for ser, title in (("internal", "Internal frontier I(t), internal dates"),
                       ("released", "Released frontier R(t), public dates (structural rows use insider information)"),
                       ("openai", "OpenAI series in the same figure (secondary test bed, not used for selection)")):
        L.append(f"\n#### Backtest: {title}\n\n")
        L.append(table(_sorted(b[ser]), cols, hdr))
        pm = sorted(b["primary_metric"][ser], key=lambda r: r["crps"])
        L.append("\nPrimary metric (mean CRPS, equal weight per horizon): "
                 + ", ".join(f"{r['model']} {r['crps']:.2f}" for r in pm) + ".\n")
    # selection
    for ser in ("internal", "released"):
        sl = b["selection"][ser]
        L.append(f"\n#### Selection ({ser}): chosen `{sl['chosen']}`; default `ens` primary {sl['default_primary']:.3f}\n\n")
        L.append(table(sl["log"], ["model", "primary", "rel_to_default", "pooled_diff", "lo90", "hi90", "qualifies"],
                       ["Candidate", "Primary", "vs ens (relative)", "Paired CRPS diff (pooled)", "90% lo", "90% hi",
                        "Qualifies (>=10% and interval < 0)"], nd=3))
    # paired vs twoline / ens
    L.append("\n#### Paired CRPS differences (candidate - reference), moving-block bootstrap over origins, 90% intervals\n\n")
    rows = [r for r in b["paired"]["internal"] if r["reference"] in ("twoline", "ens")
            and r["model"] in ("ens", "regime", "lin12", "pw", "twoline", "loss", "record", "stack")]
    L.append("Internal frontier:\n\n" + table(rows, ["model", "reference", "h", "mean", "lo90", "hi90", "n", "share_a_better"],
                                               ["Model", "Reference", "h", "Mean diff", "90% lo", "90% hi", "n",
                                                "Share of folds model better"], nd=3))
    rows = [r for r in b["paired"]["structural_released"]]
    L.append("\nReleased frontier, structural coupling vs the released-only ensemble:\n\n"
             + table(rows, ["model", "reference", "h", "mean", "lo90", "hi90", "n", "share_a_better"],
                     ["Model", "Reference", "h", "Mean diff", "90% lo", "90% hi", "n", "Share better"], nd=3))
    # calibration
    L.append("\n#### Calibration of the selected model (internal frontier)\n\n")
    L.append(table(b["calibration"]["internal"], ["h", "n", "cov80_raw", "apply", "k_coverage", "crps_raw",
                                                  "crps_with_k_coverage", "k_crps", "crps_with_k_crps",
                                                  "cov80_with_k_crps", "k_crps_first_half", "crps_second_half_raw",
                                                  "crps_second_half_with_k_first"],
                   ["h", "n", "80% cov raw", "Trigger fires", "k (coverage target, v1)", "CRPS raw",
                    "CRPS with coverage k", "k (CRPS-optimal, v2)", "CRPS with v2 k", "80% cov with v2 k",
                    "v2 k fitted on first half", "CRPS 2nd half raw", "CRPS 2nd half with first-half k"]))
    L.append("\nv3 applies no factor: the published internal band is the uncalibrated ensemble with its backtest bias stated (METHODS section 9, item 11). The table is kept to show what each factor would do.\n")
    # next release backtest
    L.append("\n#### Next-release backtest (release date given; information = models internally dated before the origin, never the target)\n\n")
    L.append(table(b["next_release_summary"], ["lead_m", "method", "n", "distinct_targets", "rmse", "mae", "bias",
                                               "crps", "cov50", "cov80", "cov95"],
                   ["Lead (months)", "Method", "n", "Targets", "RMSE", "MAE", "Bias", "CRPS", "Cov 50%", "Cov 80%",
                    "Cov 95%"]))
    L.append("\nEvery fold:\n\n" + table(b["next_release"], ["target", "lead_m", "actual", "structural_median", "width80", "cov80", "prev_family",
                                                              "twoline", "released_frontier"],
                                         ["Target", "Lead", "Actual", "Structural median", "80% width", "In 80%",
                                          "Previous in family", "Two-line", "Released frontier"]))
    # vintage
    L.append("\n#### Scale drift between fits\n\nLater fit regressed on earlier fit over shared models:\n\n")
    L.append(table(v["stretch"], ["earlier", "later", "n_common", "mean_shift", "slope", "resid_sd", "range_ratio"],
                   ["Earlier fit", "Later fit", "Shared models", "Mean shift", "Slope", "Residual sd", "Range ratio"]))
    L.append("\nThe same increment in each fit:\n\n" + table(v["increments"], ["pair", "fit", "increment"],
                                                            ["Pair", "Fit", "Increment"]))
    L.append("\nCard-stated slope x time to the next frontier model, against the increment in each later fit:\n\n")
    L.append(table(v["realtime"], ["card", "slope_stated", "base", "next", "days", "predicted_increment",
                                   "measured_in", "actual_increment", "error"],
                   ["Card", "Stated slope", "Base", "Next", "Days", "Predicted", "Measured in", "Actual", "Error"]))
    L.append("\nOne-step-ahead within each fit (two-line rule on the fit's own earlier records):\n\n")
    L.append(table(v["one_step_by_fit"], ["fit", "n", "rmse", "bias"], ["Fit", "n", "RMSE", "Bias"]))
    L.append("\nOn the targets all three full fits share: "
             + ", ".join(f"{r['fit']} RMSE {r['rmse']:.2f}" for r in v["one_step_common_rmse"]) + ".\n")
    # mappings
    mp = out["mapping"]
    L.append("\n#### Mappings onto the post's scale\n\nCard overlap ('anchor + stretch'), leave-one-out tested:\n\n")
    L.append(table(mp["card_overlap"], ["model", "card_value", "anchor", "card_anchor", "ref_fit", "n_ref", "stretch_b",
                                        "delta", "mapped", "sd", "loo_rmse", "loo_n", "loo_max_abs", "mismatch"],
                   ["Model", "Card value", "Anchor", "Anchor in card", "Reference fit", "n", "Stretch b", "Distance",
                    "Mapped", "sd", "LOO RMSE", "LOO n", "LOO max", "Anchor mismatch"]))
    L.append(f"\nPublic ECI -> post AECI (released models from 2025), forms by leave-one-out (chosen `{mp['eci_form']}`):\n\n")
    L.append(table(mp["eci_loo"], ["form", "n", "loo_rmse", "loo_max_abs"], ["Form", "n", "LOO RMSE", "LOO max"]))
    L.append(f"\nThe ECI mapping puts Sonnet 5.5 and Haiku 5.5 3-5 points below their card-mapped values; the RMS of "
             f"that disagreement ({mp['eci_extra_sd_from_card_disagreement']}) is added to the sd of every ECI-mapped "
             f"value.\n\nFamily points and offsets below the internal frontier at the internal date:\n\n")
    L.append(table(mp["family_points"], ["name", "family", "value", "sd", "frontier_at_internal", "offset", "source"],
                   ["Model", "Family", "Value", "sd", "I at internal date", "Offset", "Source"]))
    # live
    L.append("\n#### Live forecast\n\nInternal frontier fan (uncalibrated ensemble; v3), selected months:\n\n")
    keep = {"2026-12-31", "2027-03-31", "2027-06-30", "2027-09-30", "2027-12-31", "2028-06-30", "2028-12-31"}
    fcols = ["date", "median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95", "beyond_tested"]
    fh = ["Date", "Median", "50% lo", "50% hi", "80% lo", "80% hi", "95% lo", "95% hi", "Beyond tested"]
    pick = lambda key: [r for r in out["fan"][key] if r["date"] in keep]
    L.append(table(pick("internal"), fcols, fh, nd=1))
    L.append(f"\n{out['fan']['internal_note']}\n\nv2's widened band (reference only, not published):\n\n")
    L.append(table(pick("internal_widened_v2_reference"), fcols, fh, nd=1))
    L.append(f"\nReleased frontier fan (headline: {out['fan']['released_note']}):\n\n")
    L.append(table(pick("released"), fcols, fh, nd=1))
    L.append("\nIts parts, structural model alone:\n\n" + table(pick("released_structural"), fcols, fh, nd=1))
    L.append("\nReleased-only statistical ensemble alone:\n\n" + table(pick("released_statistical"), fcols, fh, nd=1))
    if out["fan"]["released_pause_variant"]:
        L.append("\nMixture with pause-variant dates:\n\n" + table(pick("released_pause_variant"), fcols, fh, nd=1))
    else:
        L.append(f"\n{out['release_dates_joint']['pause_variant_note']}\n")
    fl = out["fan"]["released_floor"]
    L.append(f"\nEvery released fan is floored at {fl['value']} ({fl['basis']}).\n")
    L.append("\nGap I - R (structural paths):\n\n" + table(pick("gap"), fcols, fh, nd=1))
    j = out["release_dates_joint"]
    L.append(f"\n#### Release-date dependence\n\nrho = {j['rho']}. {j['note']}\n\n")
    prow = [dict(what=nm, date=d, **v) for nm, key in (("Any release", "p_any_release_by"), ("Opus or Fable", "p_frontier_release_by"))
            for d, v in j[key].items()]
    L.append(table(prow, ["what", "date", "model"] + (["pause"] if j["pause_variant"] else []) + ["forecaster"],
                   ["P(released by date)", "Date", "This model"] + (["Pause variant"] if j["pause_variant"] else [])
                   + ["Forecaster (independent families)"], nd=3))
    L.append(f"\nBy rho, at {j['rho_sensitivity_date']}:\n\n")
    L.append(table(j["rho_sensitivity"], ["rho", "p_any", "released_frontier_median_structural", "p_new_released_record"],
                   ["rho", "P(any release)", "Released frontier, structural median", "P(new released record)"], nd=3))
    head = [v for v in out["next_release"].values() if v.get("in_headline")]
    r_now, dts = out["headline"]["released_frontier_now"]["value"], list(head[0]["p_release_by"])
    L.append("\n#### Next release per family\n\nCase a: the Nov 2026 internal model (186.3) ships. Case b: another "
             "checkpoint ships (modelled). The graded prediction is the mixture at the case-a weight shown"
             + (" (0 everywhere: case b alone).\n\n" if not any(v["mixture"]["case_a_weight"] for v in head) else ".\n\n"))
    prev = lambda p: (f"{p['model']} {p['aeci']}" if p["aeci"] is not None else
                      f"{p['model']} (no value; last valued: {p['last_valued']['model']} {p['last_valued']['aeci']})")
    rows = [dict(family=k, w=v["mixture"]["case_a_weight"], **{f"b_{q}": v["case_b"]["aeci"][q] for q in
                                                     ("median", "lo80", "hi80", "lo95", "hi95")},
                 date=v["expected_date"]["median"], **{"p_" + d: v["p_release_by"][d] for d in dts},
                 p_above=v["case_b"]["p_above_released_frontier"], prev=prev(v["predecessor"]))
            for k, v in out["next_release"].items() if v.get("in_headline")]
    L.append(table(rows, ["family", "w", "b_median", "b_lo80", "b_hi80", "b_lo95", "b_hi95", "date"] + ["p_" + d for d in dts]
                   + ["p_above", "prev"],
                   ["Family", "Case-a weight", "Case b median", "b 80% lo", "b 80% hi", "b 95% lo", "b 95% hi", "Median date"]
                   + [f"P(by {d})" for d in dts] + [f"Case b P(> {r_now})", "Predecessor"], nd=2))
    hk = out["next_release"]["haiku"]
    L.append(f"\nHaiku (not a headline number): offset below the internal frontier at its release, median "
             f"{hk['offset_below_internal_frontier']['median']} (80% {hk['offset_below_internal_frontier']['lo80']}-"
             f"{hk['offset_below_internal_frontier']['hi80']}); observed offsets {hk['offsets_observed']}; median date "
             f"{hk['expected_date']['median']}.\n")
    ro = out["released_only_sensitivity"]
    L.append(f"\n#### Released-only sensitivity (internal series without the three internal models)\n\n{ro['note']} "
             f"Trailing-12-month record slope: {ro['trailing_12m_slope']['with_internal']} with, "
             f"{ro['trailing_12m_slope']['released_only']} without. Live medians with / without: "
             + ", ".join(f"{c} {ro['live_medians_published'][c]} / {ro['live_medians_released_only'][c]}"
                         for c in ro["live_medians_published"]) + ".\n\n12-month folds:\n\n")
    L.append(table(ro["twelve_month_folds"], ["origin", "y_with_internal", "err_with_internal", "y_released_only",
                                              "err_released_only"],
                   ["Origin", "Target (with internal)", "Error", "Target (released only)", "Error"], nd=2))
    L.append("\nLive medians of every candidate at the checkpoints (uncalibrated):\n\n")
    L.append(table(s["live_candidate_medians"], ["model", "2026-12-31", "2027-03-31", "2027-06-30", "2027-12-31"], nd=1))
    L.append("\n#### Acceleration sensitivity (regime model; internal frontier)\n\n")
    L.append(table(s["sensitivity_regime_weights"], ["weights", "end_2026_median", "mid_2027_median", "end_2027_median",
                                                     "end_2027_lo80", "end_2027_hi80"],
                   ["Weights", "End-2026 median", "Mid-2027 median", "End-2027 median", "End-2027 80% lo",
                    "End-2027 80% hi"], nd=1))
    L.append("\nPretraining delay (loss-leading model):\n\n")
    L.append(table(s["sensitivity_pretraining_delay"], ["variant", "end_2026_median", "mid_2027_median",
                                                        "end_2027_median", "end_2027_lo80", "end_2027_hi80"], nd=1))
    ck = ["2027-03-31", "2027-06-30", "2027-12-31"]
    iv = lambda q: f"{q['median']:.1f} ({q['lo80']:.1f}-{q['hi80']:.1f})"
    L.append(f"\nNext Fable by case-(a) weight, same draws. {s['fable_case_a_weight_note']}\n\n")
    L.append(table([dict(w=r["case_a_weight"], m=iv(r), **{c: iv(r["released_frontier"][c]) for c in ck})
                    for r in s["sensitivity_fable_case_a_weight"]], ["w", "m"] + ck,
                   ["Case-a weight", "Next Fable (80%)"] + [f"Released frontier {c}" for c in ck]))
    L.append("\nReleased frontier by floor, same draws (the lower floor is the post's highest released model, as if Opus 5.6 had "
             "no value):\n\n")
    L.append(table([dict(f=r["floor"], b=r["basis"], **{c: iv(r["released_frontier"][c]) for c in ["2026-12-31"] + ck})
                    for r in s["sensitivity_released_floor"]], ["f", "b", "2026-12-31"] + ck,
                   ["Floor", "Basis", "2026-12-31"] + ck, nd=1))
    return "".join(L)


def write_methods(out):
    p = HERE / "METHODS.md"
    txt = p.read_text()
    block = BEGIN + "\n" + generate(out) + END
    if BEGIN in txt:
        txt = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), lambda _: block, txt, flags=re.S)
    else:
        txt = txt.rstrip() + "\n\n## Results (generated by run.py)\n\n" + block + "\n"
    p.write_text(txt)
    return txt
