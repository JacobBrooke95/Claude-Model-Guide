"""Tests for the capability model (v2). Run from the repo root:

    python3 -m unittest discover -s capability/tests -v

They read the committed outputs (run capability/run.py first) and re-derive the properties
they check from the raw tables or by re-running pieces of the model; none of them only
re-reads a value the pipeline wrote about itself."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from scipy.stats import norm  # noqa: E402

from capmodel import v23  # noqa: E402
from capmodel.common import rng, yr, AS_OF  # noqa: E402
from capmodel.level import PHASE_IN  # noqa: E402
from capmodel.data import D  # noqa: E402

def _cap_grade():
    """capability/grade.py under a module name of its own: capability/aeci/ has a grade.py too, and both suites run together."""
    import importlib.util
    if "cap_grade" not in sys.modules:
        spec = importlib.util.spec_from_file_location("cap_grade", ROOT / "grade.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["cap_grade"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["cap_grade"]


SEQ = ("lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95")


def strict(path):
    def bad(x):
        raise ValueError(x)
    return json.loads(Path(path).read_text(), parse_constant=bad)


class Outputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.J = strict(ROOT / "output" / "capability_forecast.json")
        cls.d = D()

    def test_json_is_strict_and_intervals_ordered(self):
        txt = (ROOT / "output" / "capability_forecast.json").read_text()
        self.assertNotIn("NaN", txt)
        self.assertNotIn("Infinity", txt)
        n = [0]

        def walk(o, path=""):
            if isinstance(o, float):
                self.assertTrue(math.isfinite(o), path)
            elif isinstance(o, dict):
                seq = [o.get(k) for k in SEQ]
                if all(isinstance(v, (int, float)) for v in seq):
                    self.assertTrue(all(a <= b + 1e-6 for a, b in zip(seq, seq[1:])), path)
                    n[0] += 1
                for k, v in o.items():
                    walk(v, path + "/" + k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{path}[{i}]")
        walk(self.J)
        self.assertGreater(n[0], 300)

    def test_scenario_weights_sum_to_one(self):
        for name, w in self.J["projection"]["weights"].items():
            self.assertAlmostEqual(sum(w.values()), 1.0, places=3, msg=name)
            self.assertTrue(all(v >= 0 for v in w.values()))

    def test_fold_cutoffs_recomputed_from_the_models_table(self):
        """Independent of the pipeline's own bookkeeping: for every release fold, recompute
        from data/models.csv the newest Anthropic model released before the origin and
        require it to match the fold's recorded cut-off and to precede the origin."""
        m = pd.read_csv(ROOT / "data" / "models.csv")
        m = m[(m.in_public_eci == 1) & (m.lab == "Anthropic")]
        t = m.release_date.map(yr).to_numpy()
        rows = self.J["backtest"]["release"]["per_release"]
        self.assertGreater(len(rows), 100)
        for r in rows:
            before = t[t < r["t0"] - 1e-4]      # t0 is stored rounded to 5 decimals
            self.assertLess(before.max(), r["t0"])
            self.assertAlmostEqual(before.max(), r["cutoff"], places=4, msg=r["fold"])
            self.assertLessEqual(r["t0"], r["t"] + 1e-6)
            tgt_t = yr(m[m.model_id == r["model_id"]].release_date.iloc[0])
            self.assertGreaterEqual(tgt_t, r["t0"] - 1e-4, r["fold"])       # the target itself is not in the fold's data

    def test_future_data_cannot_change_a_fold(self):
        """Perturb every model released on or after the origin (ability +40, dates intact)
        and require the fitted level process to be bit-identical."""
        from capmodel.level import LevelProcess, WEIGHTS
        from capmodel.trend import Series
        for which in ("anthropic", "all"):
            t0 = 2026.2
            s1 = self.d.series(which)
            s2 = Series(s1.t.copy(), s1.Y + 40.0 * (s1.t >= t0)[:, None], s1.y + 40.0 * (s1.t >= t0), s1.names, s1.start)
            out = []
            for s in (s1, s2):
                lp = LevelProcess(s, t0, 10, rng("leak-" + which))
                P = lp.paths(500, WEIGHTS["central"], t0 + 1.0)
                out.append((P["level"].copy(), lp.F0, lp.sigma_w))
            self.assertTrue(np.array_equal(out[0][0], out[1][0]), which)
            self.assertEqual(out[0][1:], out[1][1:])

    def test_machine_folds_precede_their_targets(self):
        m = pd.read_csv(ROOT / "data" / "models.csv")
        t_all = m[m.in_public_eci == 1].release_date.map(yr).to_numpy()
        for key in ("all_lab", "anthropic"):
            for f in self.J["backtest"]["machine"][key]["per_fold"]:
                self.assertLess(f["cutoff"], f["t0"])
                self.assertAlmostEqual(f["t0"] + f["h"], f["t"], places=2)
                self.assertLessEqual(f["cutoff"], t_all[t_all < f["t0"]].max() + 1e-4)

    def test_fable_and_mythos_are_one_entity(self):
        ents = self.J["next_models"]["entities"]
        self.assertEqual(set(ents), {"opus", "sonnet", "haiku", "fable_mythos"})
        ops = [p for p in self.J["open_predictions"] if p["entity"] == "fable_mythos"]
        self.assertEqual({p["family"] for p in ops if p["quantity"] == "eci_public"}, {"fable"})
        self.assertFalse([p for p in self.J["open_predictions"] if p["family"] == "mythos"])      # since cap-v2.3 no AECI predictions are issued here

    def test_regression_is_rare_but_possible(self):
        cl = self.d.claude().sort_values("t")
        steps = cl.groupby("family").eci.diff().dropna()
        self.assertEqual(int((steps < 0).sum()), 0)                      # the record the model is built on
        for e, v in self.J["next_models"]["entities"].items():
            self.assertGreater(v["p_regression_below_predecessor"], 0.0, e)
            self.assertLess(v["p_regression_below_predecessor"], 0.10, e)
            self.assertGreater(v["eci"]["median"], v["previous_eci"], e)

    def test_benchmark_predictions_do_not_contradict_observed_scores(self):
        """For every published benchmark prediction:
        (i)  all interval ends lie in the feasible range;
        (ii) the 95% upper bound is not below the best score the same family has already
             achieved (with lower-capability models);
        (iii) the 95% lower bound is not above the best score achieved by any model at least
             as capable as the low end (95%) of the entity's predicted ECI, when one exists."""
        b = self.d.bench
        meta = self.d.meta.set_index("benchmark")
        fam = {"opus": "opus", "sonnet": "sonnet", "haiku": "haiku", "fable_mythos": "fable"}
        n = 0
        for e, v in self.J["next_models"]["entities"].items():
            for k, p in v["benchmarks"].items():
                if not p.get("available"):
                    continue
                n += 1
                if meta.loc[k, "kind"] == "bounded":
                    self.assertGreaterEqual(p["lo95"], meta.loc[k, "lo"] - 1e-6, (e, k))
                    self.assertLessEqual(p["hi95"], meta.loc[k, "hi"] + 1e-6, (e, k))
                own = b[(b.benchmark == k) & (b.family == fam[e])]
                self.assertGreaterEqual(p["hi95"], own.value.max() - 1e-6, (e, k))
                peers = b[(b.benchmark == k) & (b.eci >= v["eci"]["lo95"])]
                if len(peers):
                    self.assertLessEqual(p["lo95"], peers.value.max() + 1e-6, (e, k))
                # (iv) nor above the best score any model has ever recorded on the benchmark
                self.assertLessEqual(p["lo95"], b[b.benchmark == k].value.max() + 1e-6, (e, k))
                # (v) the family's latest model is the anchor (no stale anchors)
                latest = self.d.claude().query("family == @fam[@e]").sort_values("t").model_id.iloc[-1]
                self.assertEqual(p["previous_in_family"]["model_id"], latest, (e, k))
        self.assertGreater(n, 10)
        for v in self.J["next_models"]["entities"].values():       # withdrawn predictions stay withdrawn
            self.assertNotIn("gdpval_aa", v["benchmarks"])
        self.assertFalse(self.J["next_models"]["entities"]["fable_mythos"]["benchmarks"]["terminal_bench_2_1"].get("available"))

    def test_saturated_families_get_statements_not_numbers(self):
        b = self.d.bench
        links = {r["benchmark"]: r for r in self.J["links"]["table"]}
        fam = {"opus": "opus", "sonnet": "sonnet", "haiku": "haiku", "fable_mythos": "fable"}
        for e, v in self.J["next_models"]["entities"].items():
            for k, p in v["benchmarks"].items():
                r = links[k]
                if r["kind"] != "bounded" or not p.get("available"):
                    continue
                prev = b[(b.benchmark == k) & (b.family == fam[e])].sort_values("t").value.iloc[-1]
                self.assertLess((prev - r["lo"]) / (r["ceiling"] - r["lo"]), 0.9, (e, k))
                self.assertLess((p["median"] - r["lo"]) / (r["ceiling"] - r["lo"]), 0.9, (e, k))    # one rule: nor may the predicted median be
        for r in self.J["links"]["table"]:
            if r["kind"] == "bounded":
                self.assertGreaterEqual(r["ceiling"], r["best_observed"] - 1e-6, r["benchmark"])   # no ceiling below an observed score

    def test_open_predictions_can_resolve(self):
        charts = json.loads((REPO / "data" / "benchmarks.json").read_text())["charts"]
        ids = set()
        for p in self.J["open_predictions"]:
            self.assertNotIn(p["id"], ids)
            ids.add(p["id"])
            self.assertTrue(p["resolution_source"] and p["resolution"] and p["expires"] > AS_OF)
            if p["quantity"] in charts:
                srs = charts[p["quantity"]]["series"].get(p["family"], [])
                self.assertTrue(srs, p["id"])
                age = (pd.Timestamp(AS_OF) - pd.Timestamp(max(x["date"] for x in srs))).days
                self.assertLessEqual(age, 183, p["id"])                  # the series is still being reported for this family

    def test_frontier_floor_is_not_degenerate_and_scale_is_flagged(self):
        b = self.J["projection"]["series"]["anthropic_frontier_eci"]
        self.assertLess(b[0]["lo95"], b[0]["median"])
        thr = self.J["scale"]["beyond_measured_scale_above_eci"]
        for row in b:
            self.assertEqual(row["median_beyond_measured_scale"], row["median"] > thr)
        self.assertNotIn("anthropic_frontier_metr_h50_hours", self.J["projection"]["series"])
        self.assertFalse(self.J["projection"]["metr_horizon"]["implied_horizon_published"])

    def test_layers_agree_numerically(self):
        """The projection's frontier may never sit below what the next-model layer's own draws
        imply (v2.0: about 1 ECI below at 2027-03-31). Checked two ways: the pipeline's
        per-quarter shortfall, and independently from the published medians."""
        la = self.J["projection"]["layer_agreement"]
        self.assertLessEqual(la["max_shortfall"], 0.05)
        tq = [yr(q) for q in self.J["projection"]["quarters"]]
        b = self.J["projection"]["series"]["anthropic_frontier_eci"]
        for e in ("opus", "fable_mythos"):
            v = self.J["next_models"]["entities"][e]
            # by the 90th percentile of its release date the model is out in 90% of paths, so the frontier's
            # 80th percentile must be at least the model's 10th-percentile score, and its median at least the model's lo50 - MC noise
            j = next(i for i, t in enumerate(tq) if t >= yr(v["release_date"]["q90"]))
            self.assertGreaterEqual(b[j]["median"], v["eci"]["lo50"] - 0.3, e)
            self.assertGreaterEqual(b[j]["hi80"], v["eci"]["median"], e)

    def test_scenarios_do_what_their_definitions_say(self):
        P = self.J["projection"]
        sc = {r["scenario"]: r for r in P["scenarios"]}
        pre = P["mixture_pace_2027"]["pre_break_slope_median"]
        self.assertLess(sc["slowdown"]["realised_gain_2027"]["median"], pre)
        # since cap-v2.5 the share is measured over the year after the phase-in completes (prereg_v25, change 2); the limit is unchanged
        w = sc["slowdown"]["after_phase_in"]
        self.assertEqual(w["phase_in_years"], PHASE_IN["slowdown"])
        self.assertAlmostEqual(yr(w["window"][0]), yr(AS_OF) + PHASE_IN["slowdown"], delta=0.01)
        self.assertAlmostEqual(yr(w["window"][1]) - yr(w["window"][0]), 1.0, delta=0.01)
        self.assertGreater(w["share_below_pre_break"], 0.7)
        for k in ("slowdown", "reversion"):
            self.assertFalse(sc[k]["carries_correction"])
            self.assertAlmostEqual(sc[k]["realised_gain_2027"]["median"], sc[k]["pace_anthropic_2027_without_correction_median"], places=1)
        self.assertGreater(sc["hold"]["realised_gain_2027"]["median"], sc["hold"]["pace_anthropic_2027_without_correction_median"])
        self.assertLess(P["bias_term"]["value_used"], P["bias_term"]["unshrunk"]["anthropic"])       # pooled, not Anthropic-only
        fr = self.J["headline"]["frontier"]
        for r in fr:      # the all-lab frontier is the larger of the two lines
            self.assertGreaterEqual(r["all_lab_eci"]["median"], max(r["eci"]["median"], r["non_anthropic_eci"]["median"]) - 1e-6)
            self.assertTrue(0 < r["share_of_paths_anthropic_leads"] < 1)

    def test_headline_block(self):
        h = self.J["headline"]
        self.assertEqual(len(h["families"]), 4)
        self.assertEqual(len(h["frontier"]), 5)
        self.assertTrue(h["backtested_through"] and h["beyond_measured_scale_above"] and h["display_cap_eci"])
        self.assertEqual(h["validated_through"], h["backtested_through"])           # deprecated alias, one version
        self.assertLessEqual(yr(h["backtested_through"]), yr(AS_OF) + 1.0 + 1e-6)   # no rounding up past the tested horizon
        self.assertGreaterEqual(len(h["notes"]), 8)
        self.assertTrue(h["changes_since_previous"])
        for f in h["families"]:
            for bch in f["benchmarks"]:
                self.assertNotIn(bch["benchmark"], ("gdpval_aa",))
                self.assertIn("graded", bch)
        for f in h["families"]:
            self.assertLessEqual(len(f["benchmarks"]), 3)


class V23(unittest.TestCase):
    """cap-v2.3: the bridge, the internal-model layer, the AECI view and the reconciliation, re-derived from the raw inputs."""
    @classmethod
    def setUpClass(cls):
        cls.J = strict(ROOT / "output" / "capability_forecast.json")
        cls.V = cls.J["v23"]
        cls.A = strict(ROOT / "aeci" / "output" / "aeci_forecast.json")

    def _raw_pairs(self):
        """Independent of capmodel.bridge: the post's values joined to Epoch's raw file by the crosswalk's names."""
        post = pd.read_csv(ROOT / "aeci" / "data" / "models.csv")
        xw = pd.read_csv(ROOT / "aeci" / "data" / "public_eci.csv")
        raw = pd.read_csv(ROOT / "data" / "raw" / "eci_public.csv")
        p = post[post.kind == "released"].merge(xw[["release_id", "eci_name"]], on="release_id").merge(
            raw[["model", "eci"]], left_on="eci_name", right_on="model")
        return p.rename(columns={"aeci": "x", "eci": "y"})

    def test_bridge_refit_from_raw_inputs(self):
        p = self._raw_pairs()
        t0 = yr(AS_OF)
        w = p[(p.t_public < t0) & (p.t_public >= t0 - 2.0)]
        b, a = np.polyfit(w.x, w.y, 1)
        bd = self.V["bridge"]
        self.assertEqual(bd["n"], len(w))
        self.assertEqual(bd["n"], 13)                                   # the 13 models aeci-v3.1's mapping uses
        self.assertAlmostEqual(bd["a"], a, places=2)
        self.assertAlmostEqual(bd["b"], b, places=3)
        res = w.y - (a + b * w.x)
        self.assertAlmostEqual(bd["rmse_in_sample"], float(np.sqrt(np.mean(res ** 2))), places=2)
        self.assertAlmostEqual(abs(bd["max_residual"]["residual"]), float(res.abs().max()), places=1)
        loo = []
        for i in w.index:
            k = w.drop(i)
            bb, aa = np.polyfit(k.x, k.y, 1)
            loo.append(w.y[i] - (aa + bb * w.x[i]))
        self.assertAlmostEqual(bd["loo_rmse"], float(np.sqrt(np.mean(np.square(loo)))), places=2)
        self.assertGreaterEqual(bd["sd_used"], max(bd["loo_rmse"], bd["residual_sd"]) - 1e-6)
        self.assertLess(b, 1.0)                                         # the scales part at the top

    def test_bridge_error_holds_leave_one_out(self):
        bd = self.V["bridge"]
        loo = np.abs([r["loo_error"] for r in bd["sample"]])
        self.assertGreaterEqual(float(np.mean(loo <= 1.2816 * bd["sd_used"])), 0.7)       # ~80% nominal
        self.assertLessEqual(float(loo.max()), 3 * bd["sd_used"])

    def test_internal_models_mapped_with_error_and_extrapolation_flagged(self):
        bd = self.V["bridge"]
        im = {r["name"]: r for r in self.V["internal_models"]}
        self.assertEqual(set(im), {"Internal model Aug 2026", "Internal model Sep 2026", "Internal model Nov 2026"})
        for r in im.values():
            self.assertAlmostEqual(r["eci_mean"], bd["a"] + bd["b"] * r["aeci_post"], places=1)
            self.assertTrue(r["lo95"] < r["lo80"] < r["eci_mean"] < r["hi80"] < r["hi95"])
            self.assertGreaterEqual(r["predictive_sd"], bd["sd_used"])
        nov = im["Internal model Nov 2026"]
        self.assertAlmostEqual(nov["extrapolation_above_fit"], 186.3 - 179.4, places=1)
        self.assertGreater(nov["predictive_sd"], im["Internal model Aug 2026"]["predictive_sd"])   # wider where it extrapolates

    def test_bridge_is_undefined_on_thin_windows(self):
        from capmodel import bridge as br
        pairs = br.load_pairs()
        self.assertFalse(br.Bridge(pairs, yr("2024-11-24")).ok)       # only four models in the window
        self.assertTrue(br.Bridge(pairs, yr("2025-11-01")).ok)

    def test_quantile_sampler_reproduces_aeci_v3_1(self):
        from capmodel import v23
        for fam in ("opus", "sonnet", "fable"):
            e = self.A["next_release"][fam]
            x = v23.aeci_next_draws(e, 200000, rng("t-" + fam))
            q = np.quantile(x, [0.1, 0.5, 0.9])
            m = e["mixture"]["aeci"]
            self.assertLess(abs(q[1] - m["median"]), 0.4, fam)
            self.assertLess(abs(q[0] - m["lo80"]), 0.8, fam)
            self.assertLess(abs(q[2] - m["hi80"]), 0.8, fam)

    def test_published_next_release_follows_the_preregistered_rule(self):
        sel = self.V["selection"]
        pa, pb = sel["paired"]
        qual = [x for x in (pa, pb) if x["hi90"] < 0]
        want = "P" if not qual else min(qual, key=lambda x: sel["summary"]["pooled"][x["a"]]["crps"])["a"]
        self.assertEqual(sel["chosen"], want)
        for e, v in self.J["next_models"]["entities"].items():
            c = v["eci_components"]
            if e == "haiku":
                self.assertEqual(c["rule"], "A")
                self.assertIsNone(c["bridged_aeci_B"])
                self.assertEqual(v["eci"]["median"], c["trend_A"]["median"])
                continue
            self.assertEqual(c["rule"], want)
            if want == "P":
                lo, hi = sorted([c["trend_A"]["median"], c["bridged_aeci_B"]["median"]])
                self.assertTrue(lo - 0.15 <= v["eci"]["median"] <= hi + 0.15, e)
        # every shared fold scores all three candidates; no fold is dropped silently
        self.assertEqual(len(sel["folds"]) + len(sel["skipped"]), len(pd.read_csv(ROOT / "aeci" / "output" / "backtest_next_release.csv")))
        for f in sel["folds"]:
            self.assertTrue(all(k in f for k in ("A", "B", "P", "two_line")))

    def test_internal_models_are_not_in_the_public_frontier(self):
        hist = self.J["history"]["claude"]
        self.assertFalse([m for m in hist if "nternal" in str(m["model_id"])])
        rec = max(m["eci"] for m in hist if m["eci"] is not None)
        fr = [p for p in self.J["open_predictions"] if p["quantity"] == "anthropic_frontier_eci"]
        self.assertEqual(len(fr), 2)
        for p in fr:
            self.assertAlmostEqual(p["prior_record"]["eci"], rec, places=2)       # released models only
            self.assertTrue(p["target_date"] < p["expires"])
        # the standing record is drawn from Epoch's posterior (Fable 5.2's sd is about 2.3), and the bridged Nov internal
        # model is not a floor under the released frontier
        b0 = self.J["projection"]["series"]["anthropic_frontier_eci"][0]
        self.assertGreaterEqual(b0["lo95"], rec - 2 * 2.4)
        nov = next(r for r in self.V["internal_models"] if r["name"] == "Internal model Nov 2026")
        self.assertLess(b0["lo80"], nov["eci_mean"])

    def test_aeci_view_is_the_aeci_model_and_no_aeci_is_forecast_here(self):
        self.assertFalse([p for p in self.J["open_predictions"] if "aeci" in p["quantity"]])
        self.assertEqual(self.J["aeci"]["version"], self.A["metadata"]["model_version"])
        for ent, fam in (("opus", "opus"), ("sonnet", "sonnet"), ("fable_mythos", "fable")):
            av = self.J["next_models"]["entities"][ent]["aeci_view"]
            self.assertEqual(av["case_a"], self.A["next_release"][fam]["case_a"]["aeci"])
            self.assertEqual(av["mixture_graded"]["median"], self.A["next_release"][fam]["mixture"]["aeci"]["median"])
        self.assertFalse(self.J["next_models"]["entities"]["haiku"]["aeci_view"]["number_published"])
        txt = json.dumps(self.J)
        self.assertNotIn("aeci_own_card\"", txt.replace("aeci_own_card rows", ""))
        self.assertNotIn("variants", self.J)

    def test_reconciliation_is_reported_and_true(self):
        rc = self.V["reconciliation"]
        bd = self.V["bridge"]
        self.assertEqual({r["entity"] for r in rc["next_release"]}, {"opus", "sonnet", "fable_mythos"})
        for r in rc["next_release"]:
            back = (r["published"]["median"] - bd["a"]) / bd["b"]
            self.assertAlmostEqual(back, r["published_median_on_aeci_scale"], places=1)
            self.assertEqual(r["inside_aeci_v3_1_80"], r["aeci_mixture"]["lo80"] <= back <= r["aeci_mixture"]["hi80"])
            self.assertTrue(r["reading"])
        self.assertTrue(rc["released_frontier"])

    def test_order_condition(self):
        """cap-v2.5, change 1: only draws of B are kept, lower scores stay possible, and it does nothing when there is nothing to learn."""
        r = rng("t-order")
        y = r.normal(173.0, 3.0, 40000)
        prev = r.normal(174.7, 2.5, 500)
        z, kept = v23.condition_on_predecessor(y, prev, 2.5, rng("t-order-1"))
        self.assertEqual(z.size, y.size)
        self.assertTrue(np.isin(z, y).all())
        self.assertGreater(z.mean(), y.mean())
        self.assertGreater((z < 174.7).mean(), 0.05)                              # no cut-off at the predecessor
        g = np.linspace(150, 200, 4001)                                           # against the closed form
        w = norm.pdf(g, 173, 3) * norm.cdf((g - prev[:, None]) / 2.5).mean(0)
        self.assertAlmostEqual(z.mean(), float((g * w).sum() / w.sum()), delta=0.06)
        far, k2 = v23.condition_on_predecessor(y, prev - 60, 2.5, rng("t-order-2"))
        self.assertTrue(np.array_equal(far, y) and k2 == 1.0)
        for f in self.V["selection"]["folds"]:                                    # a first-of-family fold has no predecessor
            if f["prev_eci"] is None:
                self.assertEqual(f["B"], f["B_old"])

    def test_issued_frontier_follows_its_rule(self):
        """cap-v2.5, change 4: an issued frontier prediction is a prediction of max(frozen record, later first values)."""
        ops = [p for p in self.J["open_predictions"] if p["quantity"] == "anthropic_frontier_eci"]
        self.assertEqual(len(ops), 2)
        path = {h["date"]: h["eci"] for h in self.J["headline"]["frontier"]}
        for p in ops:
            rec = p["prior_record"]["eci"]
            for k in ("lo95", "lo80", "lo50", "median", "hi50", "hi80", "hi95"):
                self.assertGreaterEqual(p[k], rec, p["id"])
            self.assertEqual(p["median"] == rec, p["p_record_stands"] >= 0.5)
        self.assertLess(path["2026-12-31"]["lo80"], ops[0]["prior_record"]["eci"])   # the path keeps today's-scale uncertainty

    def test_index_versions_are_not_spliced(self):
        raw = ROOT / "data" / "raw"
        aa, va = pd.read_csv(raw / "aa_index.csv"), pd.read_csv(raw / "vals_index.csv")
        aa, va = aa[aa.index_name == "AA Intelligence Index"], va[(va["index"] == "Vals Index") & (va.task_key == "overall")]
        b = pd.read_csv(ROOT / "data" / "benchmark_scores.csv")
        for key, vals in (("aa_index", aa[aa.index_version == "v5.0.1"].value), ("aa_index_v51", aa[aa.index_version == "v5.1.1"].value),
                          ("vals_index", va[va.index_version.astype(float) == 2.2].accuracy_pct),
                          ("vals_index_v23", va[va.index_version.astype(float) == 2.3].accuracy_pct)):
            got = b[(b.benchmark == key)].value.round(4)
            self.assertGreater(len(got), 8)
            self.assertTrue(set(got) <= set(vals.round(4)), key)

    def test_sensitivity_without_internal_evidence_is_trend_only(self):
        rows = {r["variant"]: r for r in self.V["sensitivity"]["rows"]}
        nm = self.J["next_models"]["entities"]
        for e in ("opus", "sonnet", "fable_mythos"):
            self.assertAlmostEqual(rows["without"]["next_eci"][e]["median"], nm[e]["eci_components"]["trend_A"]["median"], places=1)
            self.assertAlmostEqual(rows["published"]["next_eci"][e]["median"], nm[e]["eci"]["median"], places=1)
        for q in ("2026-12-31", "2027-12-31"):
            pub = next(h for h in self.J["headline"]["frontier"] if h["date"] == q)["eci"]["median"]
            self.assertAlmostEqual(rows["published"]["anthropic_frontier"][q]["median"], pub, places=1)

    def test_backtest_tables_cover_every_fold(self):
        rt = {r["lead_months"]: r for r in self.V["release_backtest"]}
        self.assertEqual(sorted(rt), [0, 1, 3, 6, 12])
        rb = self.J["backtest"]["release"]["n_folds_by_lead"]
        for k, lm in (("0.0", 0), ("0.25", 3), ("0.5", 6)):
            self.assertEqual(rt[lm]["cap_v2_2"]["n"], rb[k])
            self.assertEqual(rt[lm]["two_line"]["n"], rb[k])
        self.assertEqual(rt[0]["cap_v2_3"]["n_folds_differing_from_v2_2"], 0)
        self.assertEqual(rt[6]["cap_v2_3"]["n_folds_differing_from_v2_2"], 0)
        fb = {r["horizon_months"]: r for r in self.V["frontier_backtest"]["table"]}
        self.assertEqual(sorted(fb), [3, 6, 12])
        self.assertTrue(all(r["cap_v2_3_differs_on"] == 0 for r in fb.values()))

    def test_check_is_read_only(self):
        import hashlib
        import subprocess

        def snap():
            return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.rglob("*")) if p.is_file() and "__pycache__" not in str(p)}
        before = snap()
        r = subprocess.run([sys.executable, str(ROOT / "run.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(before, snap())


class Supersession(unittest.TestCase):
    """cap-v2.2's records: frozen, unedited, still graded; the supersession is an appended record."""
    @classmethod
    def setUpClass(cls):
        cls.S = strict(ROOT / "history" / "supersessions.json")
        cls.F = ROOT / "history" / "predictions_2026-11-16_cap-v2.1.json"

    def test_frozen_file_is_unedited(self):
        import hashlib
        rec = self.S["records"][0]
        self.assertEqual(hashlib.sha256(self.F.read_bytes()).hexdigest(), rec["file_sha256"])
        old = strict(ROOT / "history" / "capability_forecast_v2.2_superseded.json")
        self.assertEqual(strict(self.F)["open_predictions"], old["open_predictions"])       # what cap-v2.2 published

    def test_superseded_ids_are_exactly_the_own_card_rows(self):
        own = {p["id"] for p in strict(self.F)["open_predictions"] if p["quantity"] == "aeci_own_card"}
        self.assertEqual(set(self.S["records"][0]["prediction_ids"]), own)
        self.assertEqual(len(own), 4)
        self.assertEqual(self.S["records"][0]["superseded_by"], "aeci-v3.1")
        self.assertEqual(self.S["labels"][self.F.name]["graded_as"], "cap-v2.2")

    def test_snapshots_are_frozen_and_new(self):
        J = strict(ROOT / "output" / "capability_forecast.json")
        v23 = strict(ROOT / "history" / "predictions_2026-12-06_cap-v2.3.json")
        arch = strict(ROOT / "history" / "capability_forecast_v2.3_superseded.json")
        v24 = strict(ROOT / "history" / "predictions_2026-12-23_cap-v2.4.json")
        arch24 = strict(ROOT / "history" / "capability_forecast_v2.4_superseded.json")
        now = strict(ROOT / "history" / "predictions_2026-12-24_cap-v2.5.json")
        self.assertTrue(v23["frozen"] and v24["frozen"] and now["frozen"])
        self.assertEqual(v24["open_predictions"], arch24["open_predictions"])     # what cap-v2.4 published
        self.assertEqual(v23["open_predictions"], arch["open_predictions"])       # what cap-v2.3 published
        self.assertEqual(now["open_predictions"], J["open_predictions"])
        ids = [p["id"] for S in (strict(self.F), v23, v24, now) for p in S["open_predictions"]]
        self.assertEqual(len(ids), len(set(ids)))                                 # no version reuses another's ids

    def test_first_graded_rows_are_the_frozen_predictions(self):
        """The rows graded on 2026-12-23 carry the frozen numbers, their own version's label and Epoch's first values."""
        import csv
        frozen = {p["id"]: p for n in ("predictions_2026-11-16_cap-v2.1.json", "predictions_2026-12-06_cap-v2.3.json")
                  for p in strict(ROOT / "history" / n)["open_predictions"]}
        with open(ROOT / "scorecard.csv", newline="") as fh:
            rows = {r["id"]: r for r in csv.DictReader(fh)}
        for pre, label in (("2026-11-16:cap-v2.1", "cap-v2.2"), ("2026-12-06:cap-v2.3", "cap-v2.3")):
            for ent, actual in (("opus", 174.70), ("sonnet", 168.94)):
                r_, p = rows[f"{pre}:{ent}:next:eci"], frozen[f"{pre}:{ent}:next:eci"]
                self.assertEqual((r_["status"], r_["graded_as"], r_["superseded_by"]), ("resolved", label, ""))
                self.assertEqual([float(r_[k]) for k in ("median", "lo80", "hi80")], [p[k] for k in ("median", "lo80", "hi80")])
                self.assertAlmostEqual(float(r_["actual"]), actual)
                self.assertEqual(r_["in80"] == "1", p["lo80"] <= actual <= p["hi80"])

    def test_grader_grades_superseded_predictions_under_their_own_rule(self):
        grade = _cap_grade()
        import io
        import contextlib
        fake = {"opus": {"model": "Claude Opus 5.6", "date": "2026-12-20", "family": "opus"}}
        saved = (grade.next_release, grade.lookup, grade.FIRST, grade.ROOT)
        # an empty scorecard: the real one already holds the 2026-12-23 grades, and a graded prediction is not graded twice
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "data").symlink_to(ROOT.parent / "data")
        bare = Path(tmp.name) / "capability"
        bare.mkdir()
        for q in ROOT.iterdir():
            if q.name != "scorecard.csv":
                (bare / q.name).symlink_to(q)
        try:
            grade.ROOT = bare
            grade.next_release = lambda rels, fam, issued: fake.get(fam)
            grade.lookup = lambda q, fam, rel: ((180.0, "test") if q in ("aeci_own_card", "eci_public") else (None, "test"))
            grade.FIRST = ROOT / "history" / "__no_such_file__.csv"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                grade.main(["--dry-run", "--today", "2027-01-05"])
        finally:
            grade.next_release, grade.lookup, grade.FIRST, grade.ROOT = saved
        out = buf.getvalue()
        self.assertIn("2026-11-16:cap-v2.1:opus:next:aeci_own_card [cap-v2.2, superseded by aeci-v3.1]: predicted 177.94", out)
        self.assertIn("2026-11-16:cap-v2.1:opus:next:eci [cap-v2.2]: predicted 173.86", out)
        self.assertIn("2026-12-06:cap-v2.3:opus:next:eci [cap-v2.3]", out)
        self.assertIn("2026-12-23:cap-v2.4:opus:next:eci [cap-v2.4]", out)
        self.assertIn("2026-12-24:cap-v2.5:opus:next:eci [cap-v2.5]", out)

    def test_frontier_grading_rule(self):
        grade = _cap_grade()
        p = dict(target_date="2026-12-31", prior_record=dict(model="Claude Fable 5.2", eci=173.44))
        rels = [dict(model="Claude Opus 5.6", date="2026-12-20", family="opus", access="ga"),
                dict(model="Claude Mythos 5.3", date="2026-12-21", family="mythos", access="restricted")]
        saved = grade.lookup
        try:
            grade.lookup = lambda q, fam, rel: (None, "not yet")
            self.assertIsNone(grade.frontier_value(p, "2026-12-06", rels, {}, [], __import__("datetime").date(2027, 1, 5))[0])   # grace period
            self.assertIsNone(grade.frontier_value(p, "2026-12-06", rels, {}, [], __import__("datetime").date(2027, 2, 5))[0])   # value missing
            grade.lookup = lambda q, fam, rel: (176.0, "test") if rel["model"] == "Claude Opus 5.6" else (None, "never scored")
            v = grade.frontier_value(p, "2026-12-06", rels, {}, [], __import__("datetime").date(2027, 2, 5))
            self.assertEqual(v[0], 176.0)                                   # restricted Mythos skipped, max with the record
            grade.lookup = lambda q, fam, rel: (170.0, "test")
            self.assertEqual(grade.frontier_value(p, "2026-12-06", rels, {}, [], __import__("datetime").date(2027, 2, 5))[0], 173.44)
        finally:
            grade.lookup = saved


class Units(unittest.TestCase):
    def test_irt_vintage_cache_matches_a_fresh_refit(self):
        from capmodel import irt
        d = D()
        pub = d.eci_models.set_index("model_id").eci
        df = pd.read_csv(ROOT / "data" / irt.VINTAGE_FILE)
        obs = irt.load_inputs()
        for k in (sorted(df.date.unique())[5], sorted(df.date.unique())[-1]):
            fresh = irt.fit_irt(obs[obs.t <= k + irt.DATE_TOL], pub)[0].round(3)
            cached = df[df.date == k].set_index("model").ability
            self.assertEqual(set(fresh.index), set(cached.index))
            self.assertLess(float((fresh - cached[fresh.index]).abs().max()), 0.01)
        # the target of each release-date vintage is in its own vintage (the v1 bug)
        last = d.claude().sort_values("t").iloc[-1]
        self.assertIn(last.model_id, set(df[df.date == round(float(last.t), 4)].model))
        # and NOT in the strict-origin vintage used as its lead-0 history
        from capmodel.backtest import STRICT_EPS
        self.assertNotIn(last.model_id, set(df[df.date == round(float(last.t) - STRICT_EPS, 4)].model))

    def test_name_matcher_keeps_dated_variants_apart(self):
        import build_data as bd
        m = pd.read_csv(ROOT / "data" / "models.csv")
        f = bd.make_matcher(list(m.model_id))
        self.assertEqual(f("Claude 3.5 Sonnet (20241022)"), "Claude 3.5 Sonnet (October 2024)")
        self.assertEqual(f("claude-3-5-sonnet-20241022"), "Claude 3.5 Sonnet (October 2024)")
        self.assertEqual(f("claude-3-5-sonnet-20240620"), "Claude 3.5 Sonnet")
        self.assertEqual(f("Claude Opus 5.5 (Max)"), "Claude Opus 5.5")
        for name in ("Mistral Large (2411)", "DeepSeek-R1 (0528)", "Claude Opus 5.5 (preview 2)"):
            got = f(name)
            self.assertTrue(got is None or bd._n(got) == bd._n(name), (name, got))   # never merged into a sibling
        log = pd.read_csv(ROOT / "data" / "build_log.csv")
        self.assertGreater(int((log.step == "name_match").sum()), 20)                # merges are logged

    def test_release_date_sampler_matches_forecaster_median(self):
        from capmodel.predict import ReleaseDates
        from capmodel.common import to_date
        rd = ReleaseDates()
        for fam in ("opus", "sonnet", "haiku", "fable"):
            days = rd.sample_days(fam, 40000, rng("t" + fam))
            target = (to_date(rd.fc["targets"][fam]["with_signals"]["median"]) - rd.as_of).days
            self.assertLess(abs(float(np.median(days)) - target), 6, fam)

    def test_step_model_is_positive_before_measurement_noise(self):
        from capmodel import families as fam
        g = fam.predict_step(170.0, np.linspace(-2, 8, 2000), 0.0, 0.6, 0.0, rng("step"))
        self.assertGreaterEqual(float(g.min()), 170.0)

    def test_grading_first_value_and_expiry(self):
        grade = _cap_grade()
        import re
        self.assertEqual(grade.main(["--dry-run"]), 0)
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            grade.main(["--dry-run", "--today", "2029-01-01"])
        import csv
        with open(ROOT / "scorecard.csv", newline="") as fh:
            done = [r["id"] for r in csv.DictReader(fh)]
        self.assertEqual(len(done), len(set(done)))
        ids = {p["id"] for f in (ROOT / "history").glob("predictions_*.json") if not strict(f).get("withdrawn") for p in strict(f)["open_predictions"]}
        self.assertTrue(set(done) <= ids)                                 # graded rows are frozen predictions
        n_open = len(ids) - len(done)
        m = re.search(r"graded (\d+), expired (\d+)", buf.getvalue())
        self.assertEqual(int(m.group(1)) + int(m.group(2)), n_open)       # every open prediction is accounted for, none dropped
        self.assertIn("0 still open", buf.getvalue())

    def test_grading_matches_chart_rows_by_model_name(self):
        grade = _cap_grade()
        rel = {"model": "Claude Opus 5.5", "date": "2026-09-23"}       # one day off the chart's date
        val, src = grade.lookup("hle", "opus", rel)
        self.assertAlmostEqual(val, 64.4)


if __name__ == "__main__":
    unittest.main()
