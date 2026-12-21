"""Tests for the AECI forecast model. Run: python3 -m pytest capability/aeci/tests -q"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from aecimodel import backtest as bt  # noqa: E402
from aecimodel import data as dl  # noqa: E402
from aecimodel import mapping, structural  # noqa: E402
from aecimodel.candidates import Obs, all_candidates, regime_gain  # noqa: E402
from aecimodel.common import AS_OF, DATA_CUTOFF, dec_to_date, yr  # noqa: E402

import grade  # noqa: E402

OUT = json.loads((HERE / "output" / "aeci_forecast.json").read_text())


@pytest.fixture(scope="module")
def D():
    return dl.load_all()


# ---------------- data


def test_post_values_match_site_copy(D):
    assert dl.check_against_site(D["models"]) == []


def test_post_table_contents(D):
    m = D["models"]
    assert len(m[m.kind == "released"]) == 18 and len(m[m.kind == "internal"]) == 3
    v = m.set_index("name").aeci
    assert v["Claude 2"] == 117.0 and v["Fable 5.2"] == 179.4
    assert v["Internal model Aug 2026"] == 175.8 and v["Internal model Sep 2026"] == 181.8
    assert v["Internal model Nov 2026"] == 186.3
    loss = m.set_index("name").loss
    assert loss["Internal model Nov 2026"] == pytest.approx(0.2246)
    assert loss["Internal model Sep 2026"] == pytest.approx(0.2305)


def test_lags_match_known_values(D):
    lag = D["models"].set_index("name").lag_days
    assert lag["Fable 5.1"] == 25 and 47 <= lag["Fable 5.2"] <= 48
    assert lag[["Opus 4", "3.5 Sonnet", "Opus 4.5"]].between(3, 13).all()


def test_no_value_dated_after_cutoff(D):
    assert D["models"].internal_date.max() <= dt.date.fromisoformat(DATA_CUTOFF)


def test_fits_never_mixed_in_one_series(D):
    # every card-fit value is labelled with its fit, and the post rows are exactly the post table
    f = D["fits"]
    assert set(f[f.fit == "post"].model) == set(D["models"].name)
    assert f.groupby(["fit", "model"]).size().max() == 1


def test_dec_to_date_convention():
    assert dec_to_date(2026.857) == dt.date(2026, 11, 10)
    assert abs(yr(dec_to_date(2025.723)) - 2025.723) < 1 / 365


# ---------------- candidates


def test_candidates_monotone_and_floored(D):
    m = D["models"]
    ob = Obs(m.t_internal.values, m.aeci.values, yr(AS_OF), m.loss.values)
    T = np.array([yr("2027-01-31"), yr("2027-06-30"), yr("2027-12-31")])
    for nm, c in all_candidates().items():
        s = c.sample(ob, T, 300, np.random.default_rng(0))
        assert s.shape == (300, 3), nm
        assert (s >= ob.frontier - 1e-9).all(), nm
        assert (np.diff(s, axis=1) >= -1e-9).all(), nm


def test_regime_definitions():
    tau = np.array([0.0, 0.5, 1.0])
    assert np.allclose(regime_gain(15, 30, tau, "hold"), 30 * tau)
    rv = regime_gain(15, 30, tau, "revert")
    assert (np.diff(rv) > 0).all() and rv[-1] < 30 and rv[-1] > 15
    cp = regime_gain(15, 30, tau, "compound")
    assert cp[-1] == pytest.approx(30 / np.log(2))


def test_obs_excludes_origin_and_later(D):
    t, y, l = bt.series_points(D["models"], "internal")
    ob = bt.obs_at(t, y, l, yr("2026-09-01"))
    assert ob.t.max() < yr("2026-09-01")
    assert "Internal model Sep 2026" not in set(D["models"][D["models"].t_internal.isin(ob.t)].name)


def test_released_series_uses_public_dates(D):
    t, y, _ = bt.series_points(D["models"], "released")
    # Fable 5.2 is internal on 2026-09-22 but public on 2026-11-09: unknown to the public on 2026-10-01
    ob = bt.obs_at(t, y, None, yr("2026-10-01"))
    assert ob.frontier == 177.4


def test_crps_sanity():
    x = np.random.default_rng(0).standard_normal(20000)
    assert bt.crps_sample(x, 0.0) == pytest.approx((np.sqrt(2) - 1) / np.sqrt(np.pi), abs=0.01)


# ---------------- backtest output


def test_every_fold_reported():
    f = pd.read_csv(HERE / "output" / "backtest_folds.csv")
    g = f[(f.series == "internal")]
    n = g.groupby(["model", "h"]).size().unstack()
    assert (n.nunique() == 1).all()          # every model scored on the same folds
    assert set(n.columns) == {3, 6, 12}
    assert pd.to_datetime(g.target_date).max() <= pd.Timestamp(DATA_CUTOFF)


def test_selection_rule_applied():
    s = OUT["backtest"]["selection"]["internal"]
    if s["chosen"] != "ens":
        row = [r for r in s["log"] if r["model"] == s["chosen"]][0]
        assert row["rel_to_default"] <= -0.10 and row["hi90"] < 0
    else:
        assert not any(r["qualifies"] for r in s["log"])


def test_calibration_rule_applied():
    for r in OUT["backtest"]["calibration"]["internal"]:
        k = OUT["backtest"]["calibration"]["applied_k"][str(r["h"])]
        if r["apply"]:
            assert k == r["k_fit"] and k >= 1
        else:
            assert k == 1.0


# ---------------- live output


def test_fans_ordered_and_above_floor():
    now_i = OUT["headline"]["internal_frontier_now"]["value"]
    now_r = OUT["headline"]["released_frontier_now"]["value"]
    for r in OUT["fan"]["internal"]:
        assert r["lo95"] <= r["lo80"] <= r["median"] <= r["hi80"] <= r["hi95"]
        assert r["lo95"] >= now_i - 1e-9
    for r in OUT["fan"]["released"]:
        assert r["lo95"] >= now_r - 1e-9
    med = [r["median"] for r in OUT["fan"]["internal"]]
    assert all(a <= b + 1e-9 for a, b in zip(med, med[1:]))


def test_released_not_above_internal_in_median():
    fi = {r["date"]: r["median"] for r in OUT["fan"]["internal"]}
    for r in OUT["fan"]["released"]:
        assert r["median"] <= fi[r["date"]] + 0.5


def test_next_release_all_families():
    want = {"opus", "sonnet", "fable", "haiku"} | ({"opus_overlay"} if OUT["release_dates_joint"]["pause_variant"] else set())
    assert set(OUT["next_release"]) == want
    for k, v in OUT["next_release"].items():
        assert v["expected_date"]["q10"] <= v["expected_date"]["median"] <= v["expected_date"]["q90"]
        if k == "haiku":
            assert v["in_headline"] is False and "aeci" not in v
            q = v["offset_below_internal_frontier"]
        else:
            assert v["case_a"]["aeci"] == 186.3
            q = v["case_b"]["aeci"]
        assert q["lo95"] <= q["median"] <= q["hi95"]


def test_haiku_not_in_headline():
    assert "haiku" not in OUT["headline"]["next_release"]


def test_predecessors_are_latest_releases():
    nr = OUT["next_release"]
    assert nr["sonnet"]["predecessor"]["model"] == "Sonnet 5.6"
    assert nr["sonnet"]["predecessor"]["aeci"] is None                 # no value exists; none may be invented
    assert nr["sonnet"]["predecessor"]["last_valued"]["model"] == "Sonnet 5.5"
    assert nr["haiku"]["predecessor"]["model"] == "Haiku 5.5"
    assert nr["opus"]["predecessor"]["model"] == "Opus 5.6" and nr["fable"]["predecessor"]["model"] == "Fable 5.2"
    assert nr["opus"]["predecessor"]["aeci"] == 183.6 and "Model 6" in nr["opus"]["predecessor"]["basis"]


def test_live_released_value_is_only_a_floor(D):
    # v3.2: an early Opus 5.6 (Model 6) floors the live released paths; it is never a data point of the model
    live = dl.live_released()
    b = json.loads((HERE.parents[1] / "data" / "benchmarks.json").read_text())["charts"]["aeci"]["internal_models"]
    m6 = [p for p in b["paper_points"] if p["paper_name"] == "Model 6"][0]
    assert live["aeci"] == m6["score"] == 183.6 and "released model not separately valued" in live["label"]
    assert not (D["models"].aeci == live["aeci"]).any() and "opus56" not in set(D["models"].release_id)
    assert "opus56" not in {p.get("release_id") for p in OUT["mapping"]["family_points"]}
    assert OUT["headline"]["released_frontier_now"]["value"] == live["aeci"]
    for k in ("released", "released_structural", "released_statistical"):
        assert all(r["lo95"] >= live["aeci"] - 1e-9 for r in OUT["fan"][k])
    assert live["aeci"] not in [p["aeci"] for p in OUT["history"]["points"]]


def test_haiku_sonnet_mapping_matches_site(D):
    # the site's chain (data/benchmarks.json charts.aeci.converted_nov6): Sonnet 5.5 175.8, Haiku 5.5 168.6
    co = mapping.card_overlap(D["fits"]).set_index("model")
    assert co.loc["Sonnet 5.5", "mapped"] == pytest.approx(175.8, abs=0.06)
    assert co.loc["Haiku 5.5", "mapped"] == pytest.approx(168.6, abs=0.06)
    pw = mapping.nov6_to_post(D["fits"])
    assert pw["coef"] == pytest.approx([160.213, 1.0281, 1.1431], abs=6e-4) and pw["n"] == 14


def test_offset_pools_v3(D):
    fp = mapping.family_points(D["models"], D["eci"], D["fits"])
    offs, _ = structural.offset_pool(fp, "opus")
    assert len(offs) == 5 and np.isclose(sorted(offs)[-1], 6.9)       # no structural pre-Aug zeros
    s_offs, _ = structural.offset_pool(fp, "sonnet")
    assert len(s_offs) == 3                                            # Sonnet 4.6, 5, 5.5 only


# the last release forecast that carried the 11-30 pause overlay (it was retired when Opus 5.6 shipped)
OVERLAY_SNAPSHOT = HERE.parents[1] / "forecast" / "history" / "forecast_2026-12-20.json"


def test_pause_curve_reproduces_published_overlay():
    from aecimodel.releases import ReleaseModel, build_pause_cdfs
    rm = ReleaseModel(OVERLAY_SNAPSHOT)
    assert rm.overlay is not None
    mine = build_pause_cdfs(rm)["opus_pause"]
    pub = rm.cdf["opus_overlay"]
    for d in (10, 26, 56, 120, 179):
        assert np.interp(d, *mine) == pytest.approx(np.interp(d, *pub), abs=1e-3)


def _look(D, end="2027-06-30"):
    m = D["models"]
    ob = Obs(m.t_internal.values, m.aeci.values, yr(AS_OF), m.loss.values)
    grid = np.arange(yr(AS_OF) + 0.02, yr(end) + 0.02, 0.02)
    return structural.PathLookup(ob, grid, structural.internal_paths(ob, grid, 1500, np.random.default_rng(1)))


def test_pause_variant_still_works_with_an_overlay(D):
    from aecimodel.releases import ReleaseModel
    rm = ReleaseModel(OVERLAY_SNAPSHOT)
    fp = mapping.family_points(D["models"], D["eci"], D["fits"])
    s = {v: structural.simulate_releases(_look(D), rm, fp, D["models"], 1500, np.random.default_rng(2), yr("2027-06-30"),
                                         variant=v, p_freeze=structural.P_FREEZE_V31) for v in ("model", "pause")}
    for f in ("opus", "fable", "sonnet"):                     # the pause can only delay
        assert np.median(s["pause"][f][0][0]) >= np.median(s["model"][f][0][0]) - 1e-9
    assert np.isclose(s["pause"]["opus"][0][1], 186.3).mean() > 0.4      # v3.1's case (a) weights still act


def test_no_overlay_means_no_pause_variant(D):
    from aecimodel.releases import ReleaseModel
    rm = ReleaseModel()
    j, f = OUT["release_dates_joint"], OUT["fan"]["released_pause_variant"]
    if rm.overlay is None:
        assert f is None and "opus_overlay" not in OUT["next_release"] and j["pause_variant"] is False
        assert all(v["pause"] is None for v in j["p_any_release_by"].values())
        fp = mapping.family_points(D["models"], D["eci"], D["fits"])
        with pytest.raises(ValueError, match="no active pause overlay"):
            structural.simulate_releases(_look(D), rm, fp, D["models"], 1500, np.random.default_rng(2), yr("2027-06-30"),
                                         variant="pause")
    else:
        assert f and "opus_overlay" in OUT["next_release"] and j["pause_variant"] is True


def test_joint_dates_rho_limits():
    from aecimodel.releases import ReleaseModel, sample_joint
    rm = ReleaseModel()
    keys = {f: f for f in ("opus", "fable", "sonnet", "haiku")}
    p = {}
    for rho in (0.0, 1.0):
        s = sample_joint(rm, keys, 40000, np.random.default_rng(0), rho)
        p[rho] = np.mean(np.min(np.vstack(list(s.values())), axis=0) <= (dt.date(2027, 1, 31) - rm.as_of).days)
    margins = [rm.fc["targets"][f]["with_signals"]["by"]["2027-01-31"] for f in keys]
    assert p[0.0] == pytest.approx(1 - np.prod([1 - m for m in margins]), abs=0.01)   # independence
    assert p[1.0] == pytest.approx(max(margins), abs=0.01)                             # comonotone
    j = OUT["release_dates_joint"]["p_any_release_by"]["2027-01-31"]
    assert max(margins) - 0.02 <= j["model"] <= 1 - np.prod([1 - m for m in margins]) + 0.02   # between the two limits
    if j["pause"] is not None:
        assert j["pause"] <= j["model"]


def test_display_and_tested_horizon():
    d = OUT["display"]
    assert d["main_chart_until"] == "2027-06-30" and d["cap"] == 200
    assert OUT["metadata"]["fan_tested_until"] == "2027-11-10"   # 12 months after the last observation
    assert set(OUT["headline"]["internal_frontier"]) == {"2026-12-31", "2027-03-31", "2027-06-30"}


def test_internal_band_uncalibrated():
    a = {r["date"]: r for r in OUT["fan"]["internal"]}
    b = {r["date"]: r for r in OUT["fan"]["internal_widened_v2_reference"]}
    assert a["2027-12-31"]["hi95"] < b["2027-12-31"]["hi95"]
    assert OUT["headline"]["calibration"].startswith("none applied")


def test_released_only_sensitivity_present():
    ro = OUT["released_only_sensitivity"]
    assert ro["trailing_12m_slope"]["released_only"] < ro["trailing_12m_slope"]["with_internal"]
    assert len(ro["twelve_month_folds"]) == 14


def test_normalise_equals_disk(D):
    built = dl.normalise(dl.build_all(write=False))
    for k in ("models", "fits", "eci", "openai"):
        pd.testing.assert_frame_equal(built[k].reset_index(drop=True), D[k].reset_index(drop=True))


def test_beyond_tested_labelled():
    lim = OUT["metadata"]["fan_tested_until"]
    for r in OUT["fan"]["internal"]:
        assert r["beyond_tested"] == (r["date"] > lim)


def test_output_strict_json():
    json.loads((HERE / "output" / "aeci_forecast.json").read_text(),
               parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))


def test_cap_v22_untouched():
    # this module must not write into cap-v2.2's tree
    import subprocess
    r = subprocess.run(["git", "status", "--porcelain", "--", "capability/capmodel", "capability/output",
                        "capability/history", "capability/data", "capability/run.py", "capability/grade.py"],
                       cwd=HERE.parents[1], capture_output=True, text=True)
    assert r.stdout.strip() == ""


# ---------------- mapping


def test_card_mapping_loo_reported(D):
    co = mapping.card_overlap(D["fits"]).set_index("model")
    assert co.loc["Sonnet 5.5", "loo_n"] >= 3 and co.loc["Haiku 5.5", "loo_n"] >= 3
    assert (co.sd >= co.loo_rmse - 1e-9).all()
    # mapped values sit below the anchor (both cards put them below Opus 5.5)
    assert (co.mapped < 177.4).all()


def test_map_to_post_identity_uses_every_shared_model():
    post = grade.post_values()
    fit = {k: v[0] * 1.2 - 30 for k, v in post.items()}
    a, b, sd, n, method = grade.map_to_post(fit, post)
    assert b == pytest.approx(1 / 1.2) and sd == pytest.approx(0, abs=1e-6) and n == len(post) and method == "affine"


def test_map_to_post_fallbacks():
    post = grade.post_values()
    a, b, sd, n, method = grade.map_to_post({"Opus 5.5": 175.0}, post, value=167.0)
    assert method.startswith("anchor") and n == 1 and b == pytest.approx(1 / grade.STRETCH_PRIOR)
    assert a + b * 175.0 == pytest.approx(177.4)          # the shared model maps onto its post value
    assert sd > 2.0                      # 8 points from the anchor: the stretch uncertainty counts
    with pytest.raises(grade.Unmappable):
        grade.map_to_post({"Some other model": 180.0}, post)


# ---------------- grading


def _pred(tmp_path, expires="2027-01-31"):
    h = tmp_path / "hist"
    h.mkdir()
    d = tmp_path / "data"
    d.mkdir()
    p = dict(model_version="aeci-vtest", issued="2026-12-05", status="open", predictions=[
        dict(id="next_opus", lo95=180, lo80=182, lo50=184, median=186, hi50=188, hi80=190, hi95=193,
             expires=expires)])
    (h / "predictions_2026-12-05_aeci-vtest.json").write_text(json.dumps(p))
    return h, d


def test_grade_resolves_with_mapping(tmp_path):
    h, d = _pred(tmp_path)
    post = grade.post_values()
    names = ["Fable 5", "Opus 5", "Fable 5.1", "Opus 5.5", "Fable 5.2", "Internal model Nov 2026"]
    (d / "new_fits.csv").write_text("fit_id,model,value\n" + "".join(
        f"newfit,{k},{post[k][0] - 3:.2f}\n" for k in names))
    (d / "resolutions.csv").write_text("prediction_id,fit_id,model,value,source,published\n"
                                       "next_opus,newfit,Opus 5.6,184.0,test,2027-01-01\n")
    # grade uses the real post table; models.csv lives in the real DATA dir
    rows = grade.grade(dt.date(2027, 1, 2), hist=h, data=d, scorecard=tmp_path / "sc.csv")
    assert rows[0]["status"] == "resolved" and rows[0]["mapped"] == pytest.approx(187.0, abs=0.05)
    assert rows[0]["in80"] == 1
    # graded once only
    assert grade.grade(dt.date(2027, 1, 3), hist=h, data=d, scorecard=tmp_path / "sc.csv") == []


def test_grade_one_overlap_card_does_not_crash(tmp_path):
    # the Sonnet 5.5 / Haiku 5.5 situation: a card fit that shares one model with the post
    h, d = _pred(tmp_path)
    (d / "new_fits.csv").write_text("fit_id,model,value\nonecard,Opus 5.5,175.0\n")
    (d / "resolutions.csv").write_text("prediction_id,fit_id,model,value,source,published\n"
                                       "next_opus,onecard,Opus 5.6,184.0,test,2027-01-01\n")
    rows = grade.grade(dt.date(2027, 1, 2), hist=h, data=d, scorecard=tmp_path / "sc.csv")
    assert rows[0]["status"] == "resolved" and rows[0]["map_method"].startswith("anchor")
    assert rows[0]["mapped"] == pytest.approx(177.4 + 9.0 / grade.STRETCH_PRIOR, abs=0.01)


def test_grade_unmappable_does_not_abort(tmp_path):
    h, d = _pred(tmp_path)
    (d / "new_fits.csv").write_text("fit_id,model,value\nalien,Unknown,175.0\n")
    (d / "resolutions.csv").write_text("prediction_id,fit_id,model,value,source,published\n"
                                       "next_opus,alien,Opus 5.6,184.0,test,2027-01-01\n")
    assert grade.grade(dt.date(2027, 1, 2), hist=h, data=d, scorecard=tmp_path / "sc.csv", log=lambda *a: None) == []
    rows = grade.grade(dt.date(2027, 3, 1), hist=h, data=d, scorecard=tmp_path / "sc.csv", log=lambda *a: None)
    assert rows[0]["status"] == "expired"


def test_grade_frontier_takes_max_across_fits(tmp_path):
    h, d = _pred(tmp_path)
    post = grade.post_values()
    names = ["Fable 5", "Opus 5", "Fable 5.1", "Opus 5.5", "Fable 5.2"]
    (d / "new_fits.csv").write_text("fit_id,model,value\n" + "".join(f"fa,{k},{post[k][0] - 3:.2f}\n" for k in names)
                                    + "".join(f"fb,{k},{post[k][0] + 2:.2f}\n" for k in names))
    (d / "resolutions.csv").write_text("prediction_id,fit_id,model,value,source,published\n"
                                       "next_opus,fa,Opus 5.6,183.0,a,2027-01-01\n"
                                       "next_opus,fb,Fable 5.3,190.0,b,2027-02-01\n")
    rows = grade.grade(dt.date(2027, 3, 1), hist=h, data=d, scorecard=tmp_path / "sc.csv")
    assert rows[0]["resolving_model"] == "Fable 5.3" and rows[0]["mapped"] == pytest.approx(188.0, abs=0.05)


def test_grade_expires(tmp_path):
    h, d = _pred(tmp_path, expires="2027-01-31")
    (d / "resolutions.csv").write_text("prediction_id,fit_id,model,value,source,published\n")
    (d / "new_fits.csv").write_text("fit_id,model,value\n")
    assert grade.grade(dt.date(2027, 1, 15), hist=h, data=d, scorecard=tmp_path / "sc.csv") == []
    rows = grade.grade(dt.date(2027, 2, 15), hist=h, data=d, scorecard=tmp_path / "sc.csv")
    assert rows[0]["status"] == "expired"


def test_frozen_predictions_cover_required_quantities():
    files = sorted((HERE / "history").glob("predictions_*_aeci-v*.json"))
    if not files:
        pytest.skip("no frozen predictions yet")
    d = json.loads(files[-1].read_text())
    ids = {p["id"] for p in d["predictions"]}
    for f in ("opus_after_5_6", "sonnet_after_5_6", "fable"):
        assert f"next_{f}" in ids
    assert "next_haiku_offset" in ids
    assert all(p.get("qualifying_release") for p in d["predictions"] if p["id"].startswith("next_"))
    for s in ("internal", "released"):
        for c in ("2026-12-31", "2027-03-31", "2027-06-30", "2027-12-31"):
            assert f"{s}_frontier_{c}" in ids
    assert all(p.get("expires") and p.get("resolution") for p in d["predictions"])


def test_v31_frozen_file_untouched():
    import hashlib
    raw = (HERE / "history" / "predictions_2026-12-05_aeci-v3.1.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "594b530d2ec8c6233452913ed9a41bedf3a50de27e1e1809c6487125f360642a"
    assert json.loads(raw)["status"] == "open"


def _threshold(p):
    import re
    return re.search(r"version number above (\d+\.\d+)", p["qualifying_release"]).group(1)


def test_open_files_share_an_id_only_for_the_same_release():
    # resolutions.csv is keyed on prediction_id alone, so a shared id means one row grades both files
    seen = {}
    for pf in sorted((HERE / "history").glob("predictions_*_aeci-v*.json")):
        d = json.loads(pf.read_text())
        if d["status"] == "open":
            for p in d["predictions"]:
                if p["id"].startswith("next_"):
                    seen.setdefault(p["id"], set()).add((p["family"], _threshold(p)))
    assert {"next_opus", "next_opus_after_5_6", "next_sonnet", "next_sonnet_after_5_6"} <= set(seen)
    assert all(len(v) == 1 for v in seen.values()), seen


def test_grading_two_open_files_does_not_collide(tmp_path):
    import shutil
    h, d = tmp_path / "hist", tmp_path / "data"
    h.mkdir(), d.mkdir()
    for v in ("2026-12-05_aeci-v3.1", "2026-12-21_aeci-v3.2"):
        shutil.copy(HERE / "history" / f"predictions_{v}.json", h)
    (d / "new_fits.csv").write_text("fit_id,model,value\n")
    head = "prediction_id,fit_id,model,value,source,published\n"
    r1 = "next_opus,post,test,184.0,t,2027-01-01\nnext_sonnet,post,test,180.0,t,2027-01-01\n"
    (d / "resolutions.csv").write_text(head + r1)
    run = lambda day: {(r["prediction_id"], r["model_version"]) for r in
                       grade.grade(day, hist=h, data=d, scorecard=tmp_path / "sc.csv", log=lambda *a: None)}
    assert run(dt.date(2027, 1, 2)) == {("next_opus", "aeci-v3.1"), ("next_sonnet", "aeci-v3.1")}
    (d / "resolutions.csv").write_text(head + r1 + "next_opus_after_5_6,post,test,188.0,t,2027-03-01\n"
                                       "next_fable,post,test,188.0,t,2027-03-01\n")
    assert run(dt.date(2027, 3, 2)) == {("next_opus_after_5_6", "aeci-v3.2"), ("next_fable", "aeci-v3.1"),
                                        ("next_fable", "aeci-v3.2")}       # the same Fable release grades both


def test_case_a_weight_zero_v32():
    nr = OUT["next_release"]
    for f in ("opus", "sonnet", "fable"):
        assert nr[f]["mixture"]["case_a_weight"] == 0 and nr[f]["case_a"]["ruled_out"] is True
        assert nr[f]["mixture"]["aeci"] == nr[f]["case_b"]["aeci"]
        assert OUT["headline"]["next_release"][f]["headline_number"].startswith("case b")
    s = OUT["scenarios"]["sensitivity_fable_case_a_weight"]
    assert [r["case_a_weight"] for r in s] == [0.0, 0.5]
    assert s[0]["median"] == nr["fable"]["mixture"]["aeci"]["median"]          # the published run, same draws


def test_display_caveats_verbatim():
    c = OUT["display"]["caveats"]
    assert len(c) == 5 and c[0].startswith("All values are on the single AECI fit")
    assert "Model 6" in c[0] and "two cases" not in " ".join(c)
    assert c[4].endswith("is a scenario, not a tested forecast.")
