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
    assert set(OUT["next_release"]) == {"opus", "opus_overlay", "sonnet", "fable", "haiku"}
    for v in OUT["next_release"].values():
        q = v["aeci"]
        assert q["lo95"] <= q["median"] <= q["hi95"]
        assert v["expected_date"]["q10"] <= v["expected_date"]["median"] <= v["expected_date"]["q90"]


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


def test_map_to_post_identity():
    post = grade.post_values()
    fit = {k: v[0] * 1.2 - 30 for k, v in post.items()}
    a, b, sd, n = grade.map_to_post(fit, post)
    assert b == pytest.approx(1 / 1.2) and sd == pytest.approx(0, abs=1e-6) and n == grade.MAX_OVERLAP


def test_map_to_post_needs_overlap():
    with pytest.raises(ValueError):
        grade.map_to_post({"Opus 5.5": 180.0, "Fable 5.2": 182.0})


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
    for f in ("opus", "sonnet", "fable", "haiku"):
        assert f"next_{f}" in ids
    for s in ("internal", "released"):
        for c in ("2026-12-31", "2027-03-31", "2027-06-30", "2027-12-31"):
            assert f"{s}_frontier_{c}" in ids
    assert all(p.get("expires") and p.get("resolution") for p in d["predictions"])
