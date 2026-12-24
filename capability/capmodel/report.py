"""Write capability_forecast.json and METHODS.md from the pipeline's results dict."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

import numpy as np

from .common import ROOT, REPO, RAW, OUT, AS_OF, MODEL_VERSION, PREDICTION_VERSION, SEED, FAMILIES, dump_json, yr


def input_hash() -> str:
    """Hash of every input and every source file; stored in the JSON so --check can tell
    whether the outputs are current."""
    files = sorted(RAW.glob("*.csv")) + sorted(RAW.glob("*.csv.gz")) + [
        REPO / "data" / "models.json", REPO / "data" / "benchmarks.json", REPO / "forecast" / "output" / "forecast.json"]
    files += [ROOT / "data" / "irt_vintages.csv.gz"]       # committed vintage IRT refits (rebuilt by run.py --full)
    files += sorted((ROOT / "capmodel").glob("*.py")) + [ROOT / "build_data.py", ROOT / "run.py"]
    # cap-v2.5 reads aeci-v3.2 as an input: its output, its backtest folds and the two tables the bridge is fitted on
    files += [ROOT / "aeci" / "output" / "aeci_forecast.json", ROOT / "aeci" / "output" / "backtest_next_release.csv",
              ROOT / "aeci" / "data" / "models.csv", ROOT / "aeci" / "data" / "public_eci.csv"]
    h = hashlib.sha256()
    for f in files:
        if f.exists():
            h.update(f.name.encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def history(R):
    d = R["_objects"]["d"]
    m = d.models
    aeci = d.index[d.index.scale == "aeci"]
    out = []
    for r in m[m.lab == "Anthropic"].sort_values("t").itertuples():
        a = aeci[aeci.model_id == r.model_id]
        fits = [dict(fit=x.fit, value=float(x.value), lo95=x.lo, hi95=x.hi, local_lo95=x.local_lo, local_hi95=x.local_hi,
                     value_type=x.value_type, own_card=bool(x.own_card == 1), status=x.status) for x in a.itertuples()]
        out.append(dict(model_id=r.model_id, family=r.family, release_date=r.release_date, internal_date=r.internal_date,
                        version=r.version, version_type=r.version_type, twin=r.twin, access=r.access,
                        eci=r.eci, eci_lo90=r.eci_lo90, eci_hi90=r.eci_hi90, n_benchmarks_eci=r.n_benchmarks_eci,
                        aeci_by_fit=fits))
    others = [dict(model_id=r.model_id, lab=r.lab, release_date=r.release_date, eci=r.eci, eci_lo90=r.eci_lo90, eci_hi90=r.eci_hi90)
              for r in m[(m.lab != "Anthropic") & (m.in_public_eci == 1) & (m.t >= 2023.15)].sort_values("t").itertuples()]
    return dict(claude=out, other_labs=others, all_lab_frontier_records=R["trend"]["records_all_lab"])


REVIEW = [
    ("B1", "Headline backtest omitted the worst fold; strawman baselines", "fixed",
     "Every table is on all folds (Fable 5 included; a first-of-family release is placed on the record line). The reviewer's baseline "
     "is a named baseline with paired differences and bootstrap intervals. 'Beats every baseline' is withdrawn: the model is not "
     "distinguishable from previous-in-family + trailing-12-month slope, which is now its core."),
    ("B2", "Benchmark predictions contradicted observed scores", "fixed",
     "Ceilings are estimated where the data allow; predictions are anchored on the family's own last score; saturated, stale and thin "
     "benchmarks are dropped with reasons; a family already within a tenth of the ceiling gets a saturation statement instead of a "
     "number; tests check every open prediction against observed scores."),
    ("M1", "Corner-solution stacking; the two layers disagreed", "fixed",
     "Stacking is gone. One level process (equal weights over three recent-trend forms; no all-history forms) feeds both the next-model "
     "layer and the projection from the same simulated paths."),
    ("M2", "The 2027-30 band was an untested prior", "partly",
     "The projection code is now backtested at 0.5, 1.0 and 1.5 years on both frontiers, its bias term is estimated out of sample and "
     "carried with uncertainty, and its calibration factors are applied. The all-lab frontier is fitted to all-lab data. A below-pre-break "
     "scenario exists. Beyond 1.5 years nothing can be tested: those bands remain a prior and are labelled as such; values above the "
     "measured scale are flagged."),
    ("M3", "Implied METR horizon was false precision", "fixed", "The hours series and the work-month / work-year probabilities are removed; a qualitative statement replaces them."),
    ("M4", "AECI layer", "partly",
     "Own-card AECI is modelled directly from the eight own-card values and labelled a judgement-heavy estimate; refit steps are no longer "
     "summed as iid draws; Sonnet/Haiku predictions are marked conditional. It is still eight cards: the rolling test is poor and is reported."),
    ("M5", "Twins and grading", "fixed",
     "Fable and Mythos are one entity. Unresolvable predictions are pruned; grade.py has an expiry rule and grades against the first published value."),
    ("M6", "Regression odds contradicted the record", "fixed", "Positive-step model; implied P(regression) is reported per entity and is a few percent, from measurement noise only."),
    ("M7", "Section 7.4 not reproducible", "fixed",
     "Root cause was a date-rounding bug that dropped the target from its own vintage on a clean cache. Fixed; vintages are committed, hashed and tested."),
    ("M8", "Live leads untested; calibration a no-op", "partly",
     "The date-unknown variant is the headline for leads above zero and the limits of n are stated. Ability calibration factors are still 1: "
     "raw coverage on all folds is at or above nominal, so there is nothing to widen. That is a finding, not an omission; the frontier bands "
     "do get non-trivial factors. Haiku's eight-month lead remains untested and is flagged in the output."),
    ("minor", "Name-matcher merges", "fixed", "Dated variants no longer merge into siblings; explicit aliases for Claude 3.5 Sonnet (Oct/Jun); every non-exact match is logged."),
    ("minor", "Bootstrap was a subsample; slope draws truncated", "fixed", "Called a subsample bootstrap; draws are clipped (not discarded) and the clipped share is reported."),
    ("minor", "Tests asserted what the code wrote", "fixed", "Leak tests perturb future data and require unchanged predictions; the mapping test is leave-one-out."),
    ("minor", "Monte Carlo noise comparable to differences", "fixed", "Draws raised; a second-seed rerun is reported; candidate differences inside that noise are no longer interpreted."),
    ("minor", "m compared with METR's total-slope ratio", "fixed", "The total slope ratio is reported for the like-for-like comparison."),
    ("minor", "Degenerate frontier floor", "fixed", "The standing leader's value is drawn from Epoch's posterior."),
    ("minor", "Full-sample tuning choices (df, floors, half-life)", "rejected",
     "Left as stated assumptions (METHODS section 11). The reviewer measured their effect at RMSE 2.36-2.83, inside fold noise; tuning them "
     "by nested cross-validation on ~20 folds would add machinery without changing any number that matters."),
]


REVIEW2 = [
    ("N1", "Bias term added to every scenario and hidden from the scenario table", "fixed",
     "The correction is pooled across both series by random effects, applied only to 'hold' and faster scenarios on the Anthropic line, "
     "tapered in from zero and out by 1.5 years. Scenario paces are published as realised gains with the correction included; "
     "'slowdown' runs below the pre-break pace in 2027."),
    ("N2", "'The correction helped' rested on four folds", "partly",
     "The thinness of the test is stated wherever the correction is mentioned (METHODS 7.2, headline.notes, projection.bias_term). The "
     "pooled estimate replaces the Anthropic-only one. It remains a correction estimated in one regime and untested beyond six months."),
    ("N3", "'Validated through' too strong", "fixed", "Renamed backtested_through (alias kept one version), derived without the 0.13-year allowance, with a caveat attached."),
    ("N4", "GDPval-AA over-extrapolates", "fixed", "Withdrawn. No concave link was fitted: with 12 folds and a board that re-anchors, there is nothing to validate one against."),
    ("N5", "All-lab frontier was mostly Anthropic's and inherited its correction", "fixed",
     "The non-Anthropic frontier is fitted on its own records, carries no correction and is published; the all-lab frontier is the larger "
     "of the two; the share of paths in which Anthropic leads is reported per year-end."),
    ("minor", "Fable/Mythos Terminal-Bench 2.1 anchored on Fable 5.1", "fixed", "A prediction now needs a score from the family's latest model; this one is withdrawn."),
    ("minor", "Admission rule text disagreed with code; inconsistent saturation", "fixed",
     "One rule in code and text: graded needs 4+ folds, 80% coverage >= 0.7, |bias| <= RMSE/2, a resolvable source and a ceiling that does "
     "not hug the record; everything else with a link is indicative. A family gets no number if its latest score or predicted median is "
     "in the top tenth."),
    ("minor", "Arena scores at mixed snapshots", "fixed", "Indicative, not graded."),
    ("minor", "Layers agreed to ~1 ECI, not Monte Carlo noise", "fixed",
     "The frontier is built from the next-model layer's own draws until both frontier families have shipped; projection.layer_agreement "
     "reports the shortfall per quarter and a test bounds it."),
    ("minor", "Lead-0 vintage included the target", "fixed", "History now comes from a strict-origin vintage."),
    ("minor", "Grading matched chart rows by exact date", "fixed", "Matches on model name."),
    ("minor", "Measured-scale threshold lenient", "fixed", "Reported as a range from the whole basket; the page shades from its upper end."),
    ("minor", "Calibration factors fitted on a different configuration", "fixed", "Fitted on the published configuration; METHODS says where they are a no-op."),
    ("nit", "Own-card rule scored worse than 'last gap'", "fixed", "Equal blend of the two rules."),
    ("nit", "Claude 3.5 Haiku entered vintages 13 days early", "fixed", "Vintages use canonical release dates."),
    ("nit", "All-lab slope draws clipped 19.8%", "noted", "Reported in trend.level_process; the other labs' record series is short and noisy and the clipping bounds are wide (4-60 ECI/yr)."),
]


def build_json(R, plots):
    J = dict(
        metadata=dict(
            as_of=AS_OF, model_version=MODEL_VERSION, seed=SEED, input_hash=input_hash(), runtime_seconds=R["_runtime_seconds"],
            generated_by="python3 capability/run.py",
            prediction_version=PREDICTION_VERSION,
            supersedes=dict(version="cap-v2.4", status="superseded by cap-v2.5 (METHODS section 17); its predictions stay graded",
                            archive="capability/history/capability_forecast_v2.4_superseded.json",
                            record="capability/history/supersessions.json"),
            earlier_versions=[dict(version="cap-v2.4", status="superseded (METHODS section 17; predictions still graded)",
                                   archive="capability/history/capability_forecast_v2.4_superseded.json"),
                              dict(version="cap-v2.3", status="superseded (same method, new inputs; predictions still graded)",
                                   archive="capability/history/capability_forecast_v2.3_superseded.json",
                                   review="capability/research/06-independent-review-v2.3.md"),
                              dict(version="cap-v2.2", status="superseded (AECI layer replaced by aeci-v3.1; predictions still graded)",
                                   archive="capability/history/capability_forecast_v2.2_superseded.json"),
                              dict(version="cap-v2.0", status="superseded after a second independent review (no blockers; five majors)",
                                   archive="capability/history/capability_forecast_v2.0_superseded.json",
                                   review="capability/research/05-adversarial-review-v2.md"),
                              dict(version="cap-v1.0", status="withdrawn after independent review (two blockers, eight majors)",
                                   archive="capability/history/capability_forecast_v1.0_withdrawn.json",
                                   review="capability/research/04-adversarial-review-v1.md")],
            aeci_view=dict(model="aeci-v3.2", source="capability/aeci/output/aeci_forecast.json", grading="capability/aeci/grade.py"),
            scales=dict(
                eci_public="Epoch Capabilities Index, public, Bayesian fit as downloaded on 2026-12-23 (Claude 3.5 Sonnet = 130, GPT-5 = 150). Modelling scale.",
                aeci_post="AECI on the single fit in Anthropic's 4 December 2026 post. The AECI view: aeci-v3.2's numbers, read as an input; "
                          "cap-v2.5 forecasts none of its own.",
                bridge="AECI_post -> public ECI: a straight line fitted on 13 released models (section 16); used to carry aeci-v3.2's "
                       "next-release distributions, and with them the internal models, onto public ECI."),
            interval_convention="median with central 50%, 80% and 95% intervals (lo50/hi50, lo80/hi80, lo95/hi95); null where undefined",
            caveats=[
                f"Small samples: {sum(1 for m in history(R)['claude'] if m.get('eci') is not None)} Claude models with a public ECI, "
                f"{R['release_backtest']['within_family_steps']['n']} within-family steps, {R['v23']['bridge']['n']} models in the AECI-to-public-ECI bridge.",
                "The next-model point forecast is, in effect, 'predecessor + recent record-line slope x elapsed time'. Nothing more elaborate tested better.",
                "Backtest evidence stops at six months ahead (5 folds; 3 with the date unknown, all three under-predictions). Haiku's forecast is beyond it.",
                "All backtest folds lie in 2024-26, one regime of rising pace. Every method under-predicted in it.",
                "Beyond about 1.5 years the bands are a scenario projection driven by stated priors, not a validated forecast.",
                "Above the measured-scale threshold (see scale) today's benchmark basket no longer identifies the scale; values there are flagged, not meaningful measurements.",
                "Frontier paths on the 'hold' and faster scenarios carry a pooled under-prediction correction whose out-of-sample test is thin (see projection.bias_term).",
                "Both indices are re-estimated on every update. AECI rests on first-party internal benchmarks; the AECI view is aeci-v3.2's, with its own caveats.",
                "The internal models enter only through the bridge and aeci-v3.2's next-release distributions; that route has no real-time backtest (they were published on 2026-12-04).",
                "Benchmark predictions are anchored on each family's last score; families near a ceiling get a saturation statement instead.",
                "Release dates come from the site's release forecaster; its errors pass straight through.",
                "The model cannot see regime changes it has no data on (new architectures, export controls, a compute shock, a pause).",
            ],
            plots=plots),
        headline=R["headline"], history=history(R), scale=R["scale"], trend=R["trend"], families=R["families"], aeci=R["aeci"],
        links=R["links"], next_models=R["next_models"], projection=R["projection"], v23=R["v23"], v25=R["v25"],
        backtest=dict(machine=R["machine_backtest"], release=R["release_backtest"], irt_refit_check=R["irt_refit_check"],
                      benchmarks=dict(design=R["links"]["backtest_design"], by_benchmark={r["benchmark"]: r["backtest"] for r in R["links"]["table"]},
                                      calibration_pooled=R["links"]["calibration_pooled"]),
                      v23_selection=R["v23"]["selection"]["summary"], v23_release=R["v23"]["release_backtest"],
                      v23_frontier=R["v23"]["frontier_backtest"]["table"]),
        reference_class=R["reference_class"], open_predictions=R["open_predictions"],
        review=[dict(finding=a, title=b, disposition=c, action=d_) for a, b, c, d_ in REVIEW],
        review_second=[dict(finding=a, title=b, disposition=c, action=d_) for a, b, c, d_ in REVIEW2])
    dump_json(J, OUT / "capability_forecast.json")
    return J


def _tab(rows, cols, heads=None, fmt=None):
    heads = heads or cols
    fmt = fmt or {}
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c)
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                cells.append("-")
            elif c in fmt:
                cells.append(fmt[c](v))
            elif isinstance(v, bool):
                cells.append("yes" if v else "no")
            elif isinstance(v, float):
                cells.append(f"{v:.2f}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def _iv(s, nd=1, lv="80"):
    if not s or s.get("median") is None:
        return "-"
    return f"{s['median']:.{nd}f} ({s['lo' + lv]:.{nd}f} to {s['hi' + lv]:.{nd}f})"


def section_17(J, A):
    from .prereg_v25 import PREREGISTRATION
    v, sl = J["v25"], J["v23"]["selection"]
    c1, fr = v["change_1"], v["issued_frontier"]
    lab = {"A": "A: trend (unchanged)", "B_old": "B, cap-v2.4", "B": "B, cap-v2.5", "P_old": "P, cap-v2.4", "P": "P, cap-v2.5 (published)"}
    A("## 17. cap-v2.5's changes\n\n### 17.1 Pre-registration\n\n" + PREREGISTRATION + "\n")
    rg = c1["regressions"]
    A("### 17.2 Change 1: the backtest\n\n" + _tab([dict(m=lab[k], **c1["summary"][k]) for k in lab],
        ["m", "n", "bias", "mae", "rmse", "crps", "cov50", "cov80", "cov95"],
        ["Method", "n", "Bias", "MAE", "RMSE", "CRPS", "Cov 50%", "Cov 80%", "Cov 95%"]) + "\n\n" +
      _tab(c1["paired"], ["a", "b", "n_folds", "n_targets", "diff", "lo90", "hi90", "a_better_in"],
           ["New", "Old", "Folds", "Targets", "Mean CRPS difference", "90% low", "90% high", "Folds new better"]) +
      f"\n\n**Result: {c1['verdict']}.** {c1['rule']} The change therefore rests on the two halves of the pool making the same assumption, "
      "not on proven skill. The folds are few and overlap in time, and share the hindsight limits of section 16.3.\n\n"
      f"Releases below their predecessor in the {rg['n_folds']} folds that have one: {rg['observed']} observed; expected {rg['expected']['P_old']} under "
      f"cap-v2.4's pool and {rg['expected']['P']} under cap-v2.5's (A {rg['expected']['A']}, B {rg['expected']['B_old']} -> {rg['expected']['B']}). "
      "That no release has ever scored lower is the same fact the condition assumes, so this is not independent support.\n\n"
      "Diagnostic, not used: correlation of successive within-family bridge residuals, " +
      "; ".join(f"{k} {r['correlation']} (n = {r['n_pairs']} pairs)" for k, r in c1["residual_carry_over"].items()) + ".\n\n" +
      _tab([dict(t=f["target"], l=f["lead_months"], y=f["y"], q=f["prev_eci"], k=f["share_keeping_order"], o=f["P_old"]["err"], n=f["P"]["err"],
                 co=f["P_old"]["crps"], cn=f["P"]["crps"], po=f["p_below_predecessor"]["P_old"], pn=f["p_below_predecessor"]["P"]) for f in sl["folds"]],
           ["t", "l", "y", "q", "k", "o", "n", "co", "cn", "po", "pn"],
           ["Target", "Lead (mo)", "Actual", "Predecessor", "Share of B draws kept", "Error, v2.4", "Error, v2.5", "CRPS, v2.4", "CRPS, v2.5",
            "P(below), v2.4", "P(below), v2.5"]) + "\n\nChance that the next model scores below its predecessor, live:\n\n" +
      _tab([dict(e=r["entity"], **r["p_regression"], a=J["next_models"]["entities"][r["entity"]]["eci_components"]["p_regression"]["trend_A"],
                 b0=J["next_models"]["entities"][r["entity"]]["eci_components"]["p_regression"]["bridged_B_unconditioned"],
                 b=J["next_models"]["entities"][r["entity"]]["eci_components"]["p_regression"]["bridged_B"]) for r in v["change_table"]["next_models"]],
           ["e", "v24", "new_inputs", "v25", "a", "b0", "b"],
           ["Family", "cap-v2.4", "New inputs only", "cap-v2.5", "Trend half", "Bridged half, before", "Bridged half, after"],
           {k: (lambda x: f"{x:.1%}") for k in ("v24", "new_inputs", "v25", "a", "b0", "b")}) + "\n")
    A("### 17.3 Change 2: the scenario check\n\n" +
      _tab([dict(s=k, p=r["phase_in_years"], w=" to ".join(r["window"]), g=r["gain_median"], b=r["pre_break_median"], sh=r["share_below_pre_break"])
            for k, r in v["phase_in_check"].items()], ["s", "p", "w", "g", "b", "sh"],
           ["Scenario", "Phase-in (years)", "Window", "Median gain", "Pre-break pace", "Share of paths below it"], {"sh": lambda x: f"{x:.1%}"}) +
      "\n\nThe test asks for more than 70% of slowdown paths. Reversion is reported, not tested. The scenarios themselves did not change.\n")
    A("### 17.4 Change 4: what the frontier predictions predict\n\n" + fr["note"] + "\n\n" +
      _tab([dict(d=r["date"], p=r["p_record_stands"], i=_iv(r["eci"], 2), i95=f"{r['eci']['lo95']} to {r['eci']['hi95']}", q=_iv(r["path"], 2)) for r in fr["rows"]],
           ["d", "p", "i", "i95", "q"], ["Date", "Chance the record stands", "Issued prediction (80%)", "95%", "Path on today's scale (80%)"],
           {"p": lambda x: f"{x:.1%}"}) +
      "\n\n**Next-model predictions, checked.** Their rule is the first public ECI Epoch publishes for the model, with no frozen record in it, so "
      "they have no such mismatch. Epoch's refits do shift the scale a little before the model is scored (the 256 models in both of the last two "
      "downloads moved by -0.35 on average, sd 0.78); the forecast has no separate term for that.\n")
    ct = v["change_table"]
    A("### 17.5 What moved, cap-v2.4 -> cap-v2.5\n\n" + ct["note"] + "\n\n" +
      _tab([dict(q="Next " + r["entity"], a=_iv(r["v24"]), b=_iv(r["new_inputs"]), c=_iv(r["v25"]), d="same") for r in ct["next_models"]] +
           [dict(q="Anthropic frontier, " + r["date"], a=_iv(r["v24"]), b=_iv(r["new_inputs"]), c=_iv(r["v25_path"]),
                 d=_iv(r["v25_issued"]) if r["v25_issued"] else "none issued") for r in ct["frontier"]],
           ["q", "a", "b", "c", "d"], ["Quantity", "cap-v2.4", "New inputs and date", "+ change 1 = cap-v2.5", "Issued (change 4)"]) + "\n\n" +
      "\n".join(f"- {c}" for c in J["headline"]["changes_since_previous"]) + "\n")


def write_methods(J):
    md = []
    A = md.append
    nm, P, rb, mb, irt, tr, ae, L = J["next_models"]["entities"], J["projection"], J["backtest"]["release"], J["backtest"]["machine"], \
        J["backtest"]["irt_refit_check"], J["trend"], J["aeci"], J["links"]
    lp = tr["level_process"]
    A(f"# Capability model: methods\n\nModel version `{MODEL_VERSION}`, as of {AS_OF}. Every number here is written by "
      "`python3 capability/run.py` from `capability/output/capability_forecast.json`; do not edit by hand.\n\n"
      "**cap-v2.5 (2026-12-24)** makes four changes to cap-v2.4: the bridged half of the next-model forecast learns the predecessor's public "
      "ECI; the slowdown scenario is checked after its phase-in, not over calendar 2027; the hub, Artificial Analysis and Vals scores are "
      "refreshed; and the frozen frontier predictions follow their own grading rule. Section 17 has the pre-registration, the backtest and what "
      "moved; cap-v2.4's output is archived at `history/capability_forecast_v2.4_superseded.json`.\n\n"
      "**cap-v2.4 (2026-12-23)** was cap-v2.3's method, unchanged, on new inputs: Epoch's index refitted with 36 more models (Opus 5.6 and "
      "Sonnet 5.6 among them), that day's release forecast and aeci-v3.2.\n\n"
      "**cap-v2.3 (2026-12-06)** replaced cap-v2.2's AECI layer with aeci-v3.1 (`capability/aeci/`, read as an input) and brought "
      "Anthropic's internal-model evidence into the public-ECI forecast through a bridge (leave-one-out-checked in range, extrapolated above 179.4). What changed and why is in section 16; "
      "cap-v2.2's output is archived at `history/capability_forecast_v2.2_superseded.json` and its predictions are still graded.\n\n"
      "**v1 was withdrawn.** An independent adversarial review of cap-v1.0 (`research/04-adversarial-review-v1.md`) found two blockers "
      "and eight major problems: the headline backtest left out its worst fold and compared against weak baselines; several benchmark "
      "predictions contradicted scores already observed; and the long-range band was an untested prior. v1's output is kept, unedited, "
      "at `history/capability_forecast_v1.0_withdrawn.json`, and its predictions stay on file marked withdrawn. Section 14 lists each "
      "finding and what changed.\n")
    A("## 1. What is forecast, and how far to trust each part\n\n"
      "| Output | Status |\n|---|---|\n"
      "| Public ECI of the next Opus, Sonnet, Fable/Mythos (1-3 months out) | Trend component tested on all past releases (about 2.5-3 ECI points RMSE; no better than a two-line baseline, its core); the internal-model component (section 16) has no real-time test |\n"
      f"| Public ECI of the next Haiku (about {12 * nm['haiku']['median_lead_years']:.0f} months out) | Outside anything tested |\n"
      "| Benchmark scores of the next models | Anchored on each family's last score; thinly tested (none to 30 folds per benchmark) |\n"
      "| AECI (the AECI view) | Not forecast here: aeci-v3.2's numbers, read as an input (its README and METHODS) |\n"
      f"| Frontier to {P['backtested_through']} | The uncorrected code was backtested at this horizon and under-predicted; the published, corrected configuration is tested only to six months |\n"
      "| Frontier beyond that, to 2030 | Scenario projection driven by stated priors |\n\n"
      "**Primary scale.** " + ae["primary_scale"] + "\n")
    A("## 2. Data\n\n`build_data.py` writes the canonical tables under `capability/data/` and logs every rename, date conflict, merge and "
      "dropped row in `build_log.csv` (v2: every non-exact name match is logged, and dated variants of a model no longer merge into a "
      f"sibling). Nothing is interpolated. Models: {len(__import__('pandas').read_csv(ROOT / 'data' / 'raw' / 'eci_public.csv'))} with a public ECI plus the Claude releases Epoch does not score. Index values: "
      "public ECI with 90% credible intervals and Epoch's 500 joint posterior draws; every AECI value Anthropic has printed, by card. "
      "Benchmark scores: one row per benchmark and model in one stated configuration. Release dates for the next models come from "
      "`forecast/output/forecast.json`.\n")
    a_ = lp["anthropic"]
    A("## 3. The level process\n\nOne process produces the record line for both layers of the model.\n\n"
      "- **Fit.** Record-setting releases since Claude 3 Opus. Level now and recent slope are drawn with equal weight from three "
      "recent-trend forms: trailing-12-month line, trailing-24-month line, and the last segment of a piecewise line with unknown "
      "changepoint. v1's stacking over seven forms is gone: its weights were corner solutions that flipped between forms, and the "
      "all-history forms under-predicted in every fold.\n"
      "- **Uncertainty.** " + lp["bootstrap"] + "\n"
      "- **Paths.** From today, pace(t) = kappa x log10(compute growth) + a0 x m(t), with a scenario for m(t) drawn per path (section 10), "
      "plus a random walk whose annual sd is the sd of past 12-month frontier gains.\n"
      "- **Correction.** On the 'hold' and faster scenarios only, beta x g(h) is added to the Anthropic line, with beta pooled across both "
      "frontier series and g tapering in from zero and out by 1.5 years (section 7.2).\n"
      "- **Frontier.** The running maximum held at T is max(leader's own value drawn from Epoch's posterior, line level lagged by the "
      "standing record's age + scatter).\n\n"
      f"Anthropic today: level {_iv(a_['level_now'])}, recent slope {_iv(a_['recent_slope'])} ECI/yr, pre-break slope "
      f"{_iv(a_['pre_break_slope'])}, total slope ratio {_iv(a_['total_slope_ratio'], 2)}. {lp['like_for_like']} "
      f"All labs: recent slope {_iv(lp['all_lab']['recent_slope'])}. {lp['all_lab']['note']}\n\n### Was there a break?\n\n" +
      _tab([dict(series=k, lw=v["linear"]["bic_weight"], hw=v["hinge"]["bic_weight"], jw=v["jump"]["bic_weight"], qw=v["quadratic"]["bic_weight"],
                 pre=v["hinge"]["slope_pre"], post=v["hinge"]["slope_post"], ratio=v["hinge"]["ratio"], n=v["hinge"]["n"])
            for k, v in (("Anthropic, public ECI", tr["anthropic_public_eci"]), ("All labs, public ECI", tr["all_lab_public_eci"]))],
           ["series", "n", "lw", "hw", "jw", "qw", "pre", "post", "ratio"],
           ["Series", "n", "BIC wt linear", "hinge", "jump", "quadratic", "Slope before", "after", "Ratio"]) +
      "\n\nAnthropic's public-ECI records bend upward. For all labs together the data no longer say: the late-2026 records of other labs "
      "(GPT-6.3 Astra, GPT-Ada) lift the hinge form to about the same weight as a straight line, with a break it cannot date. In cap-v2.3 "
      "the straight line led and the hinge pointed down. (cap-v2.2 also fitted the Nov 6 AECI fit here; "
      "that analysis fed only the removed what-if and is dropped in v2.3: aeci-v3.2 models AECI.) The other labs' line is fitted on non-Anthropic records only; "
      f"{lp['all_lab']['share_of_slope_draws_clipped']:.0%} of its slope draws hit the clipping bounds.\n")
    F = J["families"]
    A("## 4. Next model in a family\n\n" + F["gain_model"]["note"] + "\n\n"
      "The line gain is the recent slope times the time already elapsed since the predecessor, plus the simulated path from today to the "
      "release date (drawn from the release forecaster). c and s are the median and robust sd of log(actual step / line gain) over the "
      f"{F['gain_model']['n_steps']} past within-family steps: c = {F['gain_model']['median_log_ratio']}, s = {F['gain_model']['log_sd']}. "
      f"Measurement sd {F['gain_model']['measurement_sd']} ECI (Epoch's posterior sd for recent Anthropic models). "
      "This is the reviewer's two-line baseline with a distribution around it. " + F["twin"] + "\n\n" + F["offsets_note"] + "\n")
    v3 = J["v23"]
    bd = v3["bridge"]
    A("## 5. AECI\n\n" + ae["note"] + " Version " + ae["version"] + ", as of " + ae["as_of"] + ". Scale: " + ae["scale"] + "\n\n"
      "cap-v2.2 modelled the AECI printed in each model's own card from eight cards (rolling RMSE 3.9; the reviews called it judgement, "
      "not a tested forecast) and mapped public ECI onto the November 6 fit. Both were superseded by aeci-v3.1 on 2026-12-06; the "
      "code is kept in `capmodel/aeci.py` and not run. cap-v2.2's open own-card predictions stay frozen in "
      "`history/predictions_2026-11-16_cap-v2.1.json` and are graded under their original rules (`history/supersessions.json`; "
      "section 16.7).\n\n"
      f"Internal frontier now: {ae['internal_frontier_now']['value']} ({ae['internal_frontier_now']['model']}); released frontier "
      f"{ae['released_frontier_now']['value']} ({ae['released_frontier_now']['model']}). aeci-v3.2's caveats, as it states them:\n\n" +
      "\n".join(f"- {c}" for c in ae["caveats"]) + "\n")
    A("## 6. Benchmarks\n\n" + L["method"] + "\n\n" +
      _tab([dict(t=r["title"], kind=r["kind"], n=r["n"], ceil=r.get("ceiling"), est=r.get("ceiling_estimated"), best=r["best_observed"],
                 adm=(r.get("tier") or "no"), nb=(r["backtest"] or {}).get("n"), ma=(r["backtest"] or {}).get("mae_anchored"),
                 mc=(r["backtest"] or {}).get("mae_curve_level"), mp=(r["backtest"] or {}).get("mae_prev_in_family"), cv=(r["backtest"] or {}).get("cov80"), bi=(r["backtest"] or {}).get("bias_anchored"))
            for r in L["table"]], ["t", "kind", "n", "ceil", "est", "best", "nb", "ma", "mc", "mp", "bi", "cv", "adm"],
           ["Benchmark", "Link", "Models", "Ceiling", "Estimated", "Best observed", "Backtest folds", "MAE anchored", "MAE v1 curve level",
            "MAE previous-in-family", "Bias", "80% coverage", "Status"]) +
      "\n\n**Admission rule.** " + L["admission_rule"] + "\n\nWhy each indicative benchmark is not graded:\n\n" +
      "\n".join(f"- **{next(r['title'] for r in L['table'] if r['benchmark'] == k)}**: {'; '.join(L['tiers'][k]['reasons'])}." for k in L["indicative"]) +
      "\n\nNot published at all:\n\n" + "\n".join(f"- **{x['title']}**: {x['reason']}." for x in L["excluded"]) +
      "\n\nSaturation statements (published instead of numbers for families at the ceiling):\n\n" +
      "\n".join(f"- {x['statement']} Families at or above 90%: {', '.join(x['families_at_or_above_90pct']) or 'none'}." for x in L["saturation_statements"]) +
      f"\n\nPooled over benchmarks, anchored intervals cover {L['calibration_pooled']['raw_cov50']:.0%} / {L['calibration_pooled']['raw_cov80']:.0%} / "
      f"{L['calibration_pooled']['raw_cov95']:.0%} at nominal 50 / 80 / 95% ({L['calibration_pooled']['n_folds']} fold-benchmarks); the 50% "
      f"intervals are stretched by {L['calibration_pooled']['factor50']}; the 80% and 95% factors are 1 (no-op).\n")
    A("## 7. Backtests\n\n### 7.1 Claude releases, all folds\n\n" + rb["design"] + "\n")
    names = {"model": "Model, date given", "model_date_unknown": "**Model, date not given**", "prev_plus_slope": "Baseline: previous + 12-month Anthropic slope x elapsed (date given)",
             "prev_plus_slope_date_unknown": "Baseline: same, date not given", "prev_in_family": "Baseline: previous model in family",
             "family_mean_step": "Baseline: previous + family's mean step", "trailing_12m_linear": "Baseline: trailing-12-month all-lab line",
             "all_history_linear": "Baseline: all-history all-lab line"}
    for ld, lab in (("0.0", "Day-of (lead 0)"), ("0.25", "3 months ahead"), ("0.5", "6 months ahead")):
        s = rb["summary_by_lead"][ld]
        A(f"**{lab}**\n\n" + _tab([dict(method=names[k], **s[k]) for k in names if k in s],
                                   ["method", "n", "bias", "mae", "rmse", "crps", "cov50", "cov80", "cov95"],
                                   ["Method", "n", "Bias (actual - predicted)", "MAE", "RMSE", "CRPS", "Cov 50%", "Cov 80%", "Cov 95%"]) + "\n")
    A("Paired differences in absolute error (model minus baseline; negative = model better), bootstrap 90% interval over folds:\n\n" +
      _tab(rb["paired_differences"], ["lead_years", "date", "b", "n", "mae_a", "mae_b", "diff", "lo90", "hi90", "a_better_in"],
           ["Lead (yr)", "Date", "Baseline", "n", "MAE model", "MAE baseline", "Difference", "90% low", "90% high", "Folds model better"]) +
      "\n\n**Verdict.** " + rb["verdict"] + "\n\n**What the sample supports.** " + rb["what_n_supports"] + "\n\n"
      f"Within-family steps: {rb['within_family_steps']['n']} observed, {rb['within_family_steps']['n_negative']} negative, smallest "
      f"+{rb['within_family_steps']['min']}. Variants tested on the same folds (no bias term; no step ratio; record line + pooled family "
      "offset; a stacked mix of the two) are in the JSON; none is better beyond noise. Monte Carlo noise: a second seed gives RMSE " +
      ", ".join(f"{m['rmse_seed_b']} vs {m['rmse_seed_a']} at {m['lead_years']} yr" for m in rb["monte_carlo_noise"]) + ".\n")
    A("### 7.2 The projection code itself\n\n" + mb["design"] + "\n")
    co = mb["correction"]
    for key, lab in (("anthropic", "Anthropic frontier"), ("all_lab", "All-lab frontier")):
        m = mb[key]
        A(f"**{lab}** ({m['n_folds']} folds, {m['n_origins']} origins, {m['n_distinct_outcomes']} distinct outcomes)\n\n" +
          _tab(m["table"], ["horizon_years", "variant", "n", "n_with_nonzero_correction", "bias", "mae", "rmse", "crps", "cov50", "cov80", "cov95"],
               ["Horizon (yr)", "Variant", "n", "Folds with a correction", "Bias", "MAE", "RMSE", "CRPS", "Cov 50%", "Cov 80%", "Cov 95%"]) +
          "\n\nCalibration factors (50/80/95%), fitted on 'published_config': " +
          "; ".join(f"{h} yr: {c['factor50']}/{c['factor80']}/{c['factor95']}" for h, c in m["calibration"].items()) + ".\n")
    A("**The correction.** The uncorrected process under-predicted both frontiers in this window. Block by block (half-years of origin), the "
      "slope of error on horizon was:\n\n" + _tab(co["blocks"], ["series", "block", "n", "beta", "se"], ["Series", "Origins in", "Folds", "Slope (ECI/yr)", "se"]) +
      f"\n\n| Estimate | ECI/yr |\n|---|---|\n| Anthropic series alone (unshrunk; v2.0 used this x 0.8) | {co['unshrunk']['anthropic']} |\n"
      f"| All-lab series alone | {co['unshrunk']['all_lab']} |\n| Random-effects pooled mean (used) | {co['pooled']['mu']} (se {co['pooled']['se']}) |\n"
      f"| Between-block sd | {co['pooled']['between_block_sd']} |\n| Predictive sd for a new block (used as the term's sd) | {co['pooled']['predictive_sd']} |\n\n"
      + co["why_pooled"] + " Shape: " + co["shape"] + f". Applied to: {', '.join(co['applies_to'])}. Not applied to: {', '.join(co['not_applied_to'])} "
      "(slowdown and reversion are the claim that the recent pace does not persist; the other labs' backtest rejected a correction). "
      f"Size: {co['size_at_end_2027']} ECI on those paths at end-2027, {co['permanent_size_after_1_5_years']} from mid-2028 on. " + co["thin_test"] +
      " 80% and 95% bands covered throughout; the 50% band was too narrow around a biased median, which the 50% factor repairs where it is above 1. "
      "Factors equal to 1 are a no-op.\n")
    A("### 7.3 Leave-future-out IRT refit\n\n" + irt["design"] + " " + irt["v1_bug"] + "\n\n"
      f"Reproduction on all data: correlation {irt['full_data_reproduction']['corr']} with Epoch's ECI, RMSE {irt['full_data_reproduction']['rmse_above_140']} "
      f"above ECI 140. Target shift, vintage vs published: mean absolute {irt['target_shift']['mean_abs']}, max {irt['target_shift']['max_abs']} "
      f"over {irt['target_shift']['n']} folds.\n\n" +
      _tab([dict(lead=k, meth=m, n=v[m]["n"], rv=v[m]["vintage"]["rmse"], rp=v[m]["published"]["rmse"], bv=v[m]["vintage"]["bias"], bp=v[m]["published"]["bias"])
            for k, v in irt["comparison_by_lead"].items() for m in v], ["lead", "meth", "n", "rv", "rp", "bv", "bp"],
           ["Lead (yr)", "Method", "n", "RMSE vintage", "RMSE published", "Bias vintage", "Bias published"]) + "\n\n" + irt["caveat"] + "\n")
    cal = rb["calibration"]
    A("## 8. Calibration\n\nConformal-style: per nominal level, the factor by which an interval must be stretched about its median to cover "
      "the stated share of backtest outcomes, learned from earlier folds when scoring and from all folds for the live forecast; floored at 1.\n\n" +
      _tab([dict(set="Ability, date given, lead 0", **cal["date_given_lead_0"]), dict(set="Ability, date not given, 3-6 months", **cal["date_unknown_leads_3_6_months"]),
            dict(set="Benchmarks, anchored, pooled", **L["calibration_pooled"])],
           ["set", "n_folds", "raw_cov50", "raw_cov80", "raw_cov95", "factor50", "factor80", "factor95", "factor80_unfloored"],
           ["Set", "Folds", "Raw 50%", "Raw 80%", "Raw 95%", "Factor 50%", "80%", "95%", "80% factor before floor"]) +
      "\n\nFor ability the raw intervals already cover at or above nominal on all folds, so the factors are 1 and calibration changes "
      "nothing there. That is a statement about the folds we have, not about longer leads. The frontier bands use the factors in 7.2.\n")
    A("## 9. Next-model predictions\n\n" + J["next_models"]["note"] + "\n\n" +
      _tab([dict(e=v["predicted_name"], d=f"{v['release_date']['median']} ({v['release_date']['q10']} to {v['release_date']['q90']})",
                 prev=v["previous_eci"], eci=_iv(v["eci"]), e95=f"{v['eci']['lo95']:.1f} to {v['eci']['hi95']:.1f}",
                 a=_iv(v["eci_components"]["trend_A"]), b=_iv(v["eci_components"]["bridged_aeci_B"]) if v["eci_components"]["bridged_aeci_B"] else "-",
                 av=(_iv(v["aeci_view"]["mixture_graded"]) if v["aeci_view"].get("number_published") else "no number (offset only)"),
                 pr=v["p_regression_below_predecessor"], tested=v["lead_tested"]) for v in nm.values()],
           ["e", "d", "prev", "eci", "e95", "a", "b", "av", "pr", "tested"],
           ["Next model", "Release (median, 10-90%)", "Predecessor ECI", "Public ECI, published (80%)", "95%", "Trend component A (80%)",
            "Bridged aeci-v3.2, B (80%)", "AECI view: aeci-v3.2 graded mixture (80%)", "P(below predecessor)", "Lead within tested range"],
           {"pr": lambda v: f"{v:.1%}"}) + "\n\nBenchmarks (median, 80% interval; 'saturated' = statement only; '-' = the family's latest model has no score to anchor on). Only graded rows enter the scorecard:\n\n" +
      _tab([dict(b=next(r["title"] for r in L["table"] if r["benchmark"] == k),
                 st=("graded" if k in L["graded"] else "indicative"),
                 **{e: (_iv(v["benchmarks"][k], 0 if v["benchmarks"][k].get("median", 0) > 300 else 1) if v["benchmarks"][k].get("available")
                        else ("saturated" if v["benchmarks"][k].get("saturated") else "-")) for e, v in nm.items()}) for k in L["admitted"]],
           ["b", "st", "opus", "sonnet", "haiku", "fable_mythos"], ["Benchmark", "Status", "Opus", "Sonnet", "Haiku", "Fable / Mythos"]) + "\n")
    A("## 10. Projection to 2030\n\n" + P["validation_statement"] + "\n\n### Scenarios\n\n" +
      _tab([dict(s=r["scenario"], d=r["definition"], p27=f"{r['pace_anthropic_2027']['median']} ({r['pace_anthropic_2027']['lo80']} to {r['pace_anthropic_2027']['hi80']})",
                 u27=r["pace_anthropic_2027_without_correction_median"], p28=r["pace_anthropic_2028"]["median"], p30=r["pace_anthropic_2030"]["median"],
                 b27=(f"{r['after_phase_in']['share_below_pre_break']:.0%} ({r['after_phase_in']['window'][0]} to {r['after_phase_in']['window'][1]})" if "after_phase_in" in r else "-"), e30=r["end_2030_anthropic_frontier_median"]) for r in P["scenarios"]],
           ["s", "d", "p27", "u27", "p28", "p30", "b27", "e30"],
           ["Scenario", "Definition", "Record-line gain in 2027, correction included (80%)", "Same, without correction", "2028", "2030",
            "Share of paths below pre-break pace in the year after the phase-in (cap-v2.5)", "Frontier, end-2030 (median)"]) +
      f"\n\nMixture: {P['mixture_pace_2027']['realised_gain_2027_median']} ECI gained in 2027 ({P['mixture_pace_2027']['without_correction_median']} without "
      f"the correction); pre-break pace {P['mixture_pace_2027']['pre_break_slope_median']}, recent pace {P['mixture_pace_2027']['recent_slope_median']}." +
      "\n\n### Weights\n\n" + P["weights_are"] + "\n\n" +
      _tab([dict(w=k, **v) for k, v in P["weights"].items()], ["w", "slowdown", "reversion", "hold", "compounding", "explosive"],
           ["Weighting", "Slowdown", "Reversion", "Hold", "Compounding", "Explosive"]) +
      "\n\nWhy the central prior looks as it does. The weights were set in cap-v2.0 and have not been changed since; this is the reasoning given then. For reversion or slower (40%): the all-lab frontier showed no break (weaker on today's data, section 3); the AECI result depends "
      "on the link function and on unreleased models; compute growth cannot stay at 5x/yr; scenario-style forecasts have run at 60-75% of "
      "predicted pace. For hold (38%): Anthropic's public-ECI records do bend, and the two earlier breaks in the reference class both "
      "persisted for a year or more. For compounding and explosive (22%): Anthropic's S-1/A says the AI R&D threshold is met on the "
      "'expect' prong; point forecasters have under-predicted benchmark progress. The unweighted evidence average: " +
      P["evidence_average_detail"]["warning"] + "\n\n### Results (central weights; mixture bands calibrated)\n\n" +
      _tab([dict(d=h["date"], e80=_iv(h["anthropic_eci"]), e95=f"{h['anthropic_eci']['lo95']:.0f} to {h['anthropic_eci']['hi95']:.0f}",
                 o=_iv(h["non_anthropic_eci"]), l=_iv(h["all_lab_eci"]), ld=h["share_of_paths_anthropic_leads"],
                 fl=h["anthropic_eci"]["median_beyond_measured_scale"], sh=h["anthropic_eci"]["share_of_paths_beyond_measured_scale"]) for h in P["headline"]],
           ["d", "e80", "e95", "o", "l", "ld", "fl", "sh"],
           ["Date", "Anthropic frontier, public ECI (80%)", "95%", "Other labs' frontier (80%)", "All-lab frontier = larger of the two (80%)",
            "Anthropic leads in", "Median beyond measured scale", "Share of paths beyond it"],
           {"sh": lambda v: f"{v:.0%}", "ld": lambda v: f"{v:.0%}"}) +
      "\n\nLayer agreement: the frontier median is never below the median implied by the next-model layer's own draws (largest shortfall "
      f"{P['layer_agreement']['max_shortfall']} ECI across quarters).\n" +
      f"\n\n**Measured scale.** {J['scale']['rule']} Range: {J['scale']['range_eci'][0]} to {J['scale']['range_eci'][1]}; shaded from "
      f"{J['scale']['beyond_measured_scale_above_eci']}; display cap {J['scale']['display_cap_eci']:.0f}. At today's frontier "
      f"{J['scale']['share_of_basket_90pct_solved_at_frontier_now']:.0%} of the basket is already 90% solved.\n\n"
      "### Sensitivity to the prior\n\n" +
      _tab([s for s in P["sensitivity"] if s["series"] == "anthropic_frontier_eci"], ["weighting", "date", "median", "lo80", "hi80"],
           ["Weighting", "Date", "Median", "80% low", "80% high"], {k: (lambda v: f"{v:.0f}") for k in ("median", "lo80", "hi80")}) +
      "\n\n### Research note 1's central path\n\n" + P["reconciliation_with_research_note_1"]["explanation"] +
      f" Note 1: +65, about {P['reconciliation_with_research_note_1']['research_note_1_central_level_2030']:.0f} by end-2030. Ours, all-lab: " +
      ", ".join(f"{k} {v:.0f}" for k, v in P["reconciliation_with_research_note_1"]["ours_all_lab_by_scenario"].items()) +
      f"; mixture median {P['reconciliation_with_research_note_1']['ours_all_lab_median_2030']:.0f}.\n\n### Time horizon\n\n" + P["metr_horizon"]["statement"] +
      "\n\n### Against external forecasts\n\n" + _tab(P["external_comparison"], ["source", "quantity", "theirs", "ours", "why"],
                                                      ["Source", "Quantity", "Theirs", "Ours", "Why they differ"]) + "\n")
    A("## 11. Assumptions that are not estimated\n\n| Assumption | Value | Source |\n|---|---|---|\n"
      "| Residual distribution | Student-t, 4 df | robustness choice |\n| Floor on trend residual scale | 0.75 ECI | Epoch posterior sd at the frontier is 1-2 points |\n"
      "| Recent-trend forms and their weights | three forms, equal | review decision; all-history forms under-predict |\n"
      "| Correction: which scenarios, and its taper | hold and faster; in from 0, peak at 0.5 yr, out by 1.5 yr | second-review decision |\n"
      "| Gain floor; log-ratio sd floor | 0.3 ECI; 0.25 | keep the multiplicative step defined |\n"
      "| ECI per 10x compute | 9 +/- 2 | research note 1 |\n| Compute growth paths | low / central / high | `driver_scenarios_2026_2030.csv` |\n"
      "| Multiplier ranges per scenario; 60-100% realisation haircut | scenario table | research note 3; AI 2027 ran at 58-75% of pace |\n"
      "| Scenario weights | table above | prior |\n"
      "| Bridge form and window | straight line; released models of the last 24 months | pre-registration (section 16.1) |\n"
      "| Weight of the bridged aeci-v3.2 component | 0.5 (equal pool), kept unless a candidate beat it | pre-registration (section 16.1) |\n"
      "| Weight of case (a), the November internal model ships | 0 for every family, as published by aeci-v3.2 (aeci-v3.1: Opus/Fable 0.5, Sonnet 0.10) | Anthropic says it does not plan to deploy that model |\n"
      "| Saturation and staleness thresholds | 90% of ceiling; six months | review decision |\n"
      "| Family offset drift (post-2027 family paths) | 1.5 ECI per sqrt(year) | judgement |\n| Fable = Mythos | identical | Anthropic |\n")
    A("## 12. Limitations\n\n" + "\n".join(f"- {c}" for c in J["metadata"]["caveats"]) + "\n"
      "- Machine-backtest folds overlap (monthly origins, horizons up to 1.5 years): 30 Anthropic folds are about three independent half-years.\n"
      "- The scenario weights used in the backtest are today's prior; the backtest tests the code and the bias, not the weights.\n"
      "- Links use ability point estimates and, for site charts, Claude models only. OSWorld mixes three eval versions; HLE and SWE-bench Pro are first-party.\n"
      "- Public ECI for past models is today's fit (the vintage check suggests this matters little).\n")
    A("## 13. What would change the forecast\n\n"
      "- The next two Anthropic record-setters: near the 20-25 ECI/yr line supports 'hold'; two near 15 shifts weight to reversion.\n"
      "- Epoch scoring more of Opus 5.6 and Sonnet 5.6 (nine benchmarks each so far): Opus 5.6 is the Anthropic record and anchors the next Opus.\n"
      "- Whether the November internal model is released after all: aeci-v3.2 gives that no weight; the bridge puts it at about public ECI "
      f"{v3['internal_models'][-1]['eci_mean']:.0f}. The first Epoch score of the next frontier release tests the bridge where it extrapolates.\n"
      "- Whether other labs' late-2026 step up lasts: the weights still lean on there being no industry-wide break, and that evidence is weaker now.\n"
      "- New, harder benchmarks entering Epoch's basket would raise the measured-scale ceiling.\n- Delivered compute against the S-1 commitments; export restrictions.\n")
    A("## 14. What the reviews changed\n\n### First review (v1 -> v2.0)\n\n" +
      _tab(J["review"], ["finding", "title", "disposition", "action"], ["Finding", "Issue", "Disposition", "What was done"]) +
      "\n\n### Second review (v2.0 -> v2.1)\n\nVerdict: no blockers; publishable after targeted fixes (`research/05-adversarial-review-v2.md`). "
      "v2.0's output is archived at `history/capability_forecast_v2.0_superseded.json`.\n\n" +
      _tab(J["review_second"], ["finding", "title", "disposition", "action"], ["Finding", "Issue", "Disposition", "What was done"]) +
      "\n\nWhat moved (v2.0 -> v2.1, then v2.2), as recorded in v2.2's archived output:\n\n" +
      "\n".join(f"- {c}" for c in json.loads((ROOT / "history" / "capability_forecast_v2.2_superseded.json").read_text())["headline"]["changes_since_previous"]) + "\n")
    A("## 15. cap-v2.2's 'with Model 4' what-if (superseded)\n\n"
      "cap-v2.2 carried a what-if, `variants.with_model_4`, that re-weighted its paths by the unreleased internal model in the Fable 5.2 "
      "card (AECI 178.78 on the Nov 6 fit; very probably the post's September internal model, 181.8 on the post's fit). cap-v2.3 dropped it: "
      "its level and next-release channels were replaced by aeci-v3.1's next-release distributions through the bridge, which use all three "
      "internal models on one fit; its trend channel, which cap-v2.2 found the weakest, is not carried forward. Its full output is in "
      "`history/capability_forecast_v2.2_superseded.json` and its method text in this file's git history (cap-v2.2, section 15).\n")
    from .prereg_v23 import PREREGISTRATION
    sl = v3["selection"]
    nm_ = {"A": "A: trend (cap-v2.2's method)", "B": "B: aeci-v3.2 through the bridge, conditioned on the predecessor (section 17)", "P": "P: equal pool of A and B", "two_line": "Two-line rule"}
    A("## 16. The internal-model layer (cap-v2.3; B is conditioned since cap-v2.5, section 17)\n\n" + v3["what"] + "\n\n### 16.1 Pre-registration\n\n" + PREREGISTRATION + "\n")
    A("### 16.2 The bridge\n\n" + v3["bridge_note"] + "\n\n"
      f"Fit: public ECI = {bd['a']} + {bd['b']} x AECI_post (se of b {bd['se_b']}); n = {bd['n']}; in-sample RMSE {bd['rmse_in_sample']}, residual sd "
      f"{bd['residual_sd']}, leave-one-out RMSE {bd['loo_rmse']} (largest leave-one-out miss {bd['loo_max_abs']}); largest residual "
      f"{bd['max_residual']['residual']:+.2f} ({bd['max_residual']['model']}: scored without thinking in the post, with it by Epoch). "
      f"Residual scale used: {bd['sd_used']} (the larger of the residual sd and the leave-one-out RMSE).\n\n" +
      _tab(bd["sample"], ["model", "public_date", "aeci_post", "eci", "fitted", "residual", "loo_error"],
           ["Model", "Released", "AECI (post)", "Public ECI", "Fitted", "Residual", "Leave-one-out error"]) +
      "\n\nThe three internal models, mapped (Student-t predictive intervals, coefficient uncertainty included):\n\n" +
      _tab(v3["internal_models"], ["name", "internal_date", "aeci_post", "eci_mean", "predictive_sd", "lo80", "hi80", "lo95", "hi95", "extrapolation_above_fit"],
           ["Internal model", "Internal date", "AECI (post)", "Public ECI", "sd", "80% low", "80% high", "95% low", "95% high", "AECI points above the fit"]) +
      "\n\nNot candidates, shown for sensitivity (pre-registration): " +
      "; ".join(f"{r['form']}: n {r['n']}, RMSE {r['rmse_in_sample']}, LOO {r['loo_rmse']}, Nov internal model {r['internal_models']['Internal model Nov 2026']}"
                for r in v3["bridge_sensitivity_forms"]) + ".\n")
    A("### 16.3 The pre-registered comparison\n\n" + sl["design"] + "\n\n" +
      "\n\n".join(f"**{lab}**\n\n" + _tab([dict(m=nm_[k], **(sl["summary"][lab][k] or {})) for k in ("A", "B", "P", "two_line") if sl["summary"][lab][k]],
                                             ["m", "n", "bias", "mae", "rmse", "crps", "cov50", "cov80", "cov95"],
                                             ["Method", "n", "Bias", "MAE", "RMSE", "CRPS", "Cov 50%", "Cov 80%", "Cov 95%"])
                    for lab in ("pooled", "1 month", "3 months")) +
      "\n\nPaired CRPS differences (bootstrap over target models):\n\n" +
      _tab(sl["paired"], ["a", "b", "n_folds", "n_targets", "diff", "lo90", "hi90", "a_better_in"],
           ["Candidate", "Against", "Folds", "Targets", "Mean difference", "90% low", "90% high", "Folds candidate better"]) +
      f"\n\n**Decision: {sl['chosen']}.** " + sl["decision"] + " " + sl["coverage_note"] + "\n\nEvery fold:\n\n" +
      _tab([dict(t=f["target"], l=f["lead_months"], o=f["origin"], y=f["y"], ie="yes" if f["internal_evidence"] else "no", n=f["bridge_n"],
                 a=f["A"]["err"], b=f["B"]["err"], p=f["P"]["err"], tl=(f["two_line"] or {}).get("err"),
                 ca=f["A"]["crps"], cb=f["B"]["crps"], cp=f["P"]["crps"]) for f in sl["folds"]],
           ["t", "l", "o", "y", "ie", "n", "a", "b", "p", "tl", "ca", "cb", "cp"],
           ["Target", "Lead (mo)", "Origin", "Actual ECI", "Internal model above released frontier", "Bridge n", "Error A", "Error B", "Error P",
            "Error two-line", "CRPS A", "CRPS B", "CRPS P"]) +
      "\n\naeci-v3.2 folds not shared (reported, not dropped after the fact):\n\n" +
      _tab(sl["skipped"], ["target", "lead_months", "origin", "reason"], ["Target", "Lead (mo)", "Origin", "Why there is no shared fold"]) +
      "\n\nFolds with an internal model already above the released frontier at the origin: " + ", ".join(sl["internal_evidence_folds"]["targets"]) +
      ". " + sl["internal_evidence_folds"]["note"] + "\n")
    rt = v3["release_backtest"]
    A("### 16.4 Next release, every cap-v2.2 fold, at 0/1/3/6/12 months\n\n"
      "Release date given. cap-v2.5 differs from cap-v2.2 only on folds where a bridged aeci-v3.2 distribution exists (the shared folds above); "
      "everywhere else it is the same forecast, and the count of folds where they differ is shown.\n\n" +
      _tab([dict(l=r["lead_months"], n=(r["cap_v2_2"] or {}).get("n"), r2=(r["cap_v2_2"] or {}).get("rmse"), b2=(r["cap_v2_2"] or {}).get("bias"),
                 c2=(r["cap_v2_2"] or {}).get("crps"), r3=(r["cap_v2_3"] or {}).get("rmse"), b3=(r["cap_v2_3"] or {}).get("bias"),
                 c3=(r["cap_v2_3"] or {}).get("crps"), dd=(r["cap_v2_3"] or {}).get("n_folds_differing_from_v2_2"),
                 rt=(r["two_line"] or {}).get("rmse"), bt_=(r["two_line"] or {}).get("bias")) for r in rt],
           ["l", "n", "r2", "b2", "c2", "r3", "b3", "c3", "dd", "rt", "bt_"],
           ["Lead (mo)", "Folds", "RMSE cap-v2.2", "Bias cap-v2.2", "CRPS cap-v2.2", "RMSE cap-v2.5", "Bias cap-v2.5", "CRPS cap-v2.5",
            "Folds where they differ", "RMSE two-line", "Bias two-line"]) + "\n")
    fb = v3["frontier_backtest"]
    A("### 16.5 Frontier, at 0/3/6/12 months\n\n" + fb["design"] + " " + fb["zero_months"] + " " + fb["cap_v2_3_note"] + " " + fb["coverage_note"] + "\n\n" +
      _tab([dict(h=r["horizon_months"], n=r["n"], k=r["n_distinct_outcomes"], b2=r["cap_v2_2"]["bias"], r2=r["cap_v2_2"]["rmse"], c2=r["cap_v2_2"]["crps"],
                 v2=r["cap_v2_2"]["cov80"], bt_=r["two_line"]["bias"], rt=r["two_line"]["rmse"]) for r in fb["table"]],
           ["h", "n", "k", "b2", "r2", "c2", "v2", "bt_", "rt"],
           ["Horizon (mo)", "Folds", "Distinct outcomes", "Bias cap-v2.2 = cap-v2.5", "RMSE", "CRPS", "Cov 80%", "Bias two-line", "RMSE two-line"]) + "\n")
    vo = v3["internal_models_out"]
    A("### 16.6a The 'Internal models: in / out' control\n\n" + vo["description"] + " The page's control switches every public-ECI "
      "number it shows (next-model cards, chart, frontier bands) between the two; 'out' is labelled a what-if and is never graded. "
      "Full series: `v23.internal_models_out`.\n")
    sv = v3["sensitivity"]
    A("### 16.6 With and without the internal evidence (a disclosed judgement)\n\n" + v3["untested"] + " " + sv["note"] + "\n\n" +
      _tab([dict(v=r["label"], o=_iv(r["next_eci"]["opus"]), s=_iv(r["next_eci"]["sonnet"]), f=_iv(r["next_eci"]["fable_mythos"]),
                 f26=_iv(r["anthropic_frontier"]["2026-12-31"]), f27a=_iv(r["anthropic_frontier"]["2027-06-30"]), f27=_iv(r["anthropic_frontier"]["2027-12-31"]))
            for r in sv["rows"]], ["v", "o", "s", "f", "f26", "f27a", "f27"],
           ["Variant", "Next Opus", "Next Sonnet", "Next Fable/Mythos", "Frontier 2026-12-31", "2027-06-30", "2027-12-31"]) + "\n")
    rc = v3["reconciliation"]
    A("### 16.7 How cap-v2.5 and aeci-v3.2 reconcile\n\n" + rc["how"] + "\n\n" +
      _tab([dict(e=r["entity"], am=_iv(r["aeci_mixture"]), ca=f"{r['aeci_case_a']} -> {r['case_a_bridged']['median']:.1f}", b=_iv(r["bridged_B"]),
                 a=_iv(r["trend_A"]), p=_iv(r["published"]), back=r["published_median_on_aeci_scale"], ok="yes" if r["consistent"] else "no")
            for r in rc["next_release"]], ["e", "am", "ca", "b", "a", "p", "back", "ok"],
           ["Family", "aeci-v3.2 graded mixture, AECI (80%)", "Case (a) -> public ECI", "Bridged, public ECI (80%)", "Trend A (80%)",
            "cap-v2.5 published (80%)", "cap-v2.5 median on the AECI scale", "Consistent"]) + "\n\n" +
      "\n".join(f"- {r['entity']}: {r['reading']}" for r in rc["next_release"]) + "\n\nReleased frontier:\n\n" +
      _tab([dict(d=r["date"], a=_iv(r["aeci_released_frontier"]), b=_iv(r["bridged"]), c=_iv(r["cap_v2_3_anthropic_frontier"]),
                 x=r["difference_of_medians"], ok="yes" if r["bridged_median_inside_cap_80"] else "no") for r in rc["released_frontier"]],
           ["d", "a", "b", "c", "x", "ok"], ["Date", "aeci-v3.2 released frontier, AECI (80%)", "Bridged to public ECI (80%)",
                                             "cap-v2.5 Anthropic frontier (80%)", "cap-v2.5 minus bridged (medians)", "Bridged median inside cap-v2.5 80%"]) +
      f"\n\nEnd-2027 (aeci-v3.2 scenario): bridged {_iv(rc['end_2027_scenario']['bridged'])} against cap-v2.5 "
      f"{_iv(rc['end_2027_scenario']['cap_v2_3'])}. " + rc["end_2027_scenario"]["note"] +
      f"\n\nToday: the best known Anthropic model ({rc['internal_frontier_now']['model']}, AECI {rc['internal_frontier_now']['aeci']}) bridges to "
      f"public ECI {rc['internal_frontier_now']['bridged']['eci_mean']} (80% {rc['internal_frontier_now']['bridged']['lo80']} to "
      f"{rc['internal_frontier_now']['bridged']['hi80']}), against the best released model's {rc['internal_frontier_now']['released_public_record']['eci']} "
      f"({rc['internal_frontier_now']['released_public_record']['model']}). It is not added to the public frontier series.\n\n"
      "**The 'looks 5-8 points low' note is gone because its cause is gone.** cap-v2.2's own-card AECI medians (next Opus 177.9, Fable/Mythos "
      "182.5) were on each card's own fit, which refits stretch at the top; they could not see the internal models. This model makes no AECI "
      "forecast; the AECI view is aeci-v3.2's, and the public-ECI view uses the internal models through the bridge, so the two views are "
      "consistent by construction to the extent the table above shows. cap-v2.2's own-card predictions are superseded, not edited: they "
      "stay frozen and are graded under their original rules, recorded as cap-v2.2 with `superseded_by` aeci-v3.1 in the scorecard.\n")
    A("### 16.8 What moved\n\nSee section 17.5 for cap-v2.4 -> cap-v2.5. The move from cap-v2.3 to cap-v2.4 is in `CHANGELOG.md`.\n\n"
      "### 16.9 Grading\n\n"
      "- cap-v2.5's frozen predictions: `history/predictions_2026-12-24_cap-v2.5.json` (public ECI of the next model in each family, the "
      "graded benchmark, and Anthropic's released frontier on public ECI at 2026-12-31 and 2027-12-31), each with its resolution rule and "
      "expiry. `run.py` never overwrites a frozen snapshot.\n"
      "- Graded on 2026-12-23: the next Opus and next Sonnet public-ECI predictions of cap-v2.2 and cap-v2.3, against Opus 5.6 (174.70) and "
      "Sonnet 5.6 (168.94). All four values fell inside the 80% intervals; both Sonnet medians were 4 to 5 points too high (`scorecard.csv`). "
      "These are two outcomes, not four.\n"
      "- cap-v2.4's predictions (`history/predictions_2026-12-23_cap-v2.4.json`) stay open and are graded as cap-v2.4.\n"
      "- cap-v2.3's other predictions (`history/predictions_2026-12-06_cap-v2.3.json`) stay open and are graded as cap-v2.3.\n"
      "- cap-v2.2's other predictions (`history/predictions_2026-11-16_cap-v2.1.json`) stay open and are graded under their own rules, recorded "
      "as `graded_as` cap-v2.2; the four own-card AECI rows also carry `superseded_by` aeci-v3.1 (`history/supersessions.json`).\n"
      "- The AECI model's predictions (aeci-v3.1 and aeci-v3.2) are graded by `capability/aeci/grade.py`, not here.\n")
    section_17(J, A)
    (ROOT / "METHODS.md").write_text("\n".join(md))
