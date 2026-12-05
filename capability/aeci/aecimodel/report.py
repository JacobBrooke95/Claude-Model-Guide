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
    cov = {k: round(v, 2) for k, v in b["calibration"]["cov80_after_k"].items()}
    L.append(f"\nApplied factors by horizon (months: k): {b['calibration']['applied_k']}; in-sample 80% coverage after "
             f"them: {cov} (in-sample by construction; the split-half columns are the out-of-sample check). Between "
             f"tested horizons k is interpolated linearly in the horizon, 1 at zero, held at the 12-month value "
             f"beyond.\n")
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
    L.append("\n#### Live forecast\n\nInternal frontier fan (calibrated), selected months:\n\n")
    keep = {"2026-12-31", "2027-03-31", "2027-06-30", "2027-09-30", "2027-12-31", "2028-06-30", "2028-12-31"}
    rows = [r for r in out["fan"]["internal"] if r["date"] in keep]
    fcols = ["date", "median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95", "beyond_tested"]
    fh = ["Date", "Median", "50% lo", "50% hi", "80% lo", "80% hi", "95% lo", "95% hi", "Beyond tested"]
    L.append(table(rows, fcols, fh, nd=1))
    L.append("\nSame, before the calibration factor:\n\n")
    L.append(table([r for r in out["fan"]["internal_uncalibrated"] if r["date"] in keep], fcols, fh, nd=1))
    L.append("\nReleased frontier fan (structural, model-line release dates):\n\n")
    L.append(table([r for r in out["fan"]["released"] if r["date"] in keep], fcols, fh, nd=1))
    L.append("\nGap I - R:\n\n" + table([r for r in out["fan"]["gap"] if r["date"] in keep], fcols, fh, nd=1))
    L.append("\nNext release per family:\n\n")
    rows = [dict(family=k, **v["aeci"], date=v["expected_date"]["median"], p_dec=v["p_release_by_2026_12_31"],
                 p_nov=v["p_at_least_nov_internal"], p_above=v["p_above_released_frontier"]) for k, v in
            out["next_release"].items()]
    L.append(table(rows, ["family", "median", "lo50", "hi50", "lo80", "hi80", "lo95", "hi95", "date", "p_dec", "p_nov",
                          "p_above"],
                   ["Family", "Median", "50% lo", "50% hi", "80% lo", "80% hi", "95% lo", "95% hi", "Median date",
                    "P(by 2026-12-31)", "P(>= Nov internal 186.3)", "P(> released frontier 179.4)"], nd=2))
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
    L.append("\nShare of first post-pause frontier releases frozen at the pause date:\n\n")
    L.append(table(s["sensitivity_freeze_share"], ["p_freeze", "opus_median", "fable_median"],
                   ["Freeze share", "Next Opus median", "Next Fable median"]))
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
