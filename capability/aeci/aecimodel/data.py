"""Data layer: derive the model's tables in data/ from committed sources.

Sources (all read-only):
  data/raw/post_2026-12-04_figures.csv   the post's embedded figure tables (fetch_post.py)
  ../../forecast/data/anthropic_releases.csv   public release dates
  ../../data/benchmarks.json (charts.aeci)     cross-check of the post's values (site copy)
  ../data/raw/aeci_all.csv                     every AECI value printed in a system card (by fit)
  ../data/index_values.csv                     Epoch public ECI (2026-11 fit) for Claude models

Writes:
  data/models.csv      one row per Anthropic model in the post: dates, AECI, loss, lag
  data/openai.csv      OpenAI's rows in Figure 2 / 3 (public settings; diagnostics only)
  data/card_fits.csv   every (fit, model, value) on any AECI fit, including the post as a fit
  data/public_eci.csv  Epoch public ECI for every Claude model (for the Sonnet/Haiku mapping)

live_released() (v3.2) reads one more value, never written to the tables above and never used in a
fit or a backtest: the current released frontier, an early version of Opus 5.6 ("Model 6").
"""
from __future__ import annotations

import pandas as pd

from .common import DATA, RAW, REPO, dec_to_date, to_date, yr

POST_TO_RELEASE = {
    "Claude 2": "claude2", "Claude 3 Opus": "opus3", "3.5 Sonnet": "sonnet35", "3.6 Sonnet": "sonnet35new",
    "3.7 Sonnet": "sonnet37", "Opus 4": "opus4", "Opus 4.1 (no thinking)": "opus41", "Sonnet 4.5": "sonnet45",
    "Opus 4.5": "opus45", "Opus 4.6": "opus46", "Mythos Preview": "mythosprev", "Opus 4.7": "opus47",
    "Opus 4.8": "opus48", "Fable 5": "fable5", "Opus 5": "opus5", "Fable 5.1": "fable51", "Opus 5.5": "opus55",
    "Fable 5.2": "fable52",
}
# loss labels in Figure 1 that differ from Figure 2's
LOSS_LABEL = {"Opus 4.1 (no thinking)": "Opus 4.1"}

# Epoch public-ECI names for each release id (for the ECI -> post-AECI mapping)
ECI_NAME = {
    "claude2": "Claude 2", "opus3": "Claude 3 Opus", "sonnet35": "Claude 3.5 Sonnet",
    "sonnet35new": "Claude 3.5 Sonnet (October 2024)", "sonnet37": "Claude 3.7 Sonnet", "opus4": "Claude Opus 4",
    "opus41": "Claude Opus 4.1", "sonnet45": "Claude Sonnet 4.5", "opus45": "Claude Opus 4.5",
    "opus46": "Claude Opus 4.6", "opus47": "Claude Opus 4.7", "opus48": "Claude Opus 4.8", "fable5": "Claude Fable 5",
    "opus5": "Claude Opus 5", "fable51": "Claude Fable 5.1", "opus55": "Claude Opus 5.5", "fable52": "Claude Fable 5.2",
    "sonnet4": "Claude Sonnet 4", "sonnet46": "Claude Sonnet 4.6", "sonnet5": "Claude Sonnet 5",
    "sonnet55": "Claude Sonnet 5.5", "haiku3": "Claude 3 Haiku", "haiku35": "Claude 3.5 Haiku",
    "haiku45": "Claude Haiku 4.5", "haiku55": "Claude Haiku 5.5", "sonnet3": "Claude 3 Sonnet",
}

CARD_FIT_ORDER = ["opus4.8", "fable5", "opus5", "fable5.1", "opus5.5", "sonnet5.5", "haiku5.5", "fable5.2", "post"]
CARD_TO_FIT = {"Opus 4.8 card": "opus4.8", "Mythos 5 card": "fable5", "Opus 5 card": "opus5",
               "Mythos 5.1 card": "fable5.1", "Opus 5.5 card": "opus5.5", "Sonnet 5.5 card": "sonnet5.5",
               "Haiku 5.5 card": "haiku5.5", "Mythos 5.2 card": "fable5.2"}
# model names in card files -> post labels (Mythos twins are scored as Fable in the post)
CARD_TO_POST = {"Mythos Preview": "Mythos Preview", "Mythos 5": "Fable 5", "Opus 5": "Opus 5",
                "Mythos 5.1": "Fable 5.1", "Opus 5.5": "Opus 5.5", "Mythos 5.2": "Fable 5.2", "Opus 4.7": "Opus 4.7",
                "Opus 4.8": "Opus 4.8", "3 Opus": "Claude 3 Opus", "3.5 Sonnet": "3.5 Sonnet",
                "3.5 Sonnet (new)": "3.6 Sonnet", "3.7 Sonnet": "3.7 Sonnet", "Opus 4": "Opus 4",
                "Sonnet 4.5": "Sonnet 4.5", "Opus 4.5": "Opus 4.5", "Opus 4.6": "Opus 4.6",
                "Sonnet 5.5": "Sonnet 5.5", "Haiku 5.5": "Haiku 5.5",
                "Internal Model (unreleased)": "Internal Model (Nov 6 card)"}


def family_of(rid: str) -> str:
    if rid.startswith(("fable", "mythos")):
        return "fable"
    for f in ("opus", "sonnet", "haiku"):
        if rid.startswith(f):
            return f
    return "legacy"


# v3.2: the released frontier since 2026-12-21. The post does not plot Opus 5.6. Its system card (footnote 1)
# says an early version of it is "Model 6", whose value on the post's fit the site read off Figure 1 of
# Anthropic Working Paper 2026-04 (data/benchmarks.json, aeci.internal_models.paper_points).
LIVE_RELEASED = dict(paper_name="Model 6", release_id="opus56", name="Opus 5.6")
LIVE_LABEL = "Opus 5.6, early version (Model 6); released model not separately valued"
SAME_FIT_NOTE = "the data behind Kaplan (2026)"      # the figure's own statement that it uses the post's scores


def live_released() -> dict:
    """The live released frontier's value and provenance, read from the committed site data."""
    import json
    im = json.loads((REPO / "data" / "benchmarks.json").read_text())["charts"]["aeci"]["internal_models"]
    p = next(x for x in im["paper_points"] if x["paper_name"] == LIVE_RELEASED["paper_name"])
    if SAME_FIT_NOTE not in p["derivation"]:
        raise ValueError("Model 6's value is not documented as being on the post's fit")
    pub = releases().set_index("release_id").loc[LIVE_RELEASED["release_id"], "date"]
    return dict(name=LIVE_RELEASED["name"], label=LIVE_LABEL, release_id=LIVE_RELEASED["release_id"],
                family=family_of(LIVE_RELEASED["release_id"]), aeci=float(p["score"]), public_date=pub,
                internal_date=p["date"], value_type=p["value_type"], accuracy=p["accuracy"], source=p["source"],
                source_url=p["source_url"])


def load_post() -> pd.DataFrame:
    return pd.read_csv(RAW / "post_2026-12-04_figures.csv", dtype={"x": float, "y": float})


def releases() -> pd.DataFrame:
    r = pd.read_csv(REPO / "forecast" / "data" / "anthropic_releases.csv")
    r["date"] = pd.to_datetime(r["date"]).dt.date
    return r


def build_models() -> pd.DataFrame:
    p = load_post()
    f2 = p[(p.figure == "fig2") & (p.series.isin(["ant", "oth", "int"]))]
    f1 = p[p.figure == "fig1_anthropic"].set_index("label")
    rel = releases().set_index("release_id")
    rows = []
    for _, r in f2.iterrows():
        lab = r["label"]
        loss_lab = LOSS_LABEL.get(lab, lab)
        loss = float(f1.loc[loss_lab, "y"]) if loss_lab in f1.index else float("nan")
        t_int = float(r["x"])
        d_int = dec_to_date(t_int)
        if r["series"] == "int":
            rows.append(dict(name=lab, release_id="", family="internal", kind="internal", series="internal",
                             t_internal=t_int, internal_date=d_int, public_date=None, t_public=None,
                             aeci=float(r["y"]), loss=loss, lag_days=None))
            continue
        rid = POST_TO_RELEASE[lab]
        pub = rel.loc[rid, "date"]
        rows.append(dict(name=lab, release_id=rid, family=family_of(rid), kind="released",
                         series="top" if r["series"] == "ant" else "other", t_internal=t_int,
                         internal_date=d_int, public_date=pub, t_public=yr(pub), aeci=float(r["y"]), loss=loss,
                         lag_days=(pub - d_int).days))
    df = pd.DataFrame(rows).sort_values(["t_internal", "aeci"]).reset_index(drop=True)
    return df


def build_openai() -> pd.DataFrame:
    p = load_post()
    f2 = p[(p.figure == "fig2") & (p.series == "oai")]
    f3 = p[p.figure == "fig3_openai"].set_index("label")
    rows = []
    for _, r in f2.iterrows():
        lab = r["label"]
        loss = float(f3.loc[lab, "x"]) if lab in f3.index else float("nan")
        rows.append(dict(name=lab, t=float(r["x"]), date=dec_to_date(float(r["x"])), aeci=float(r["y"]), loss=loss))
    return pd.DataFrame(rows).sort_values("t").reset_index(drop=True)


def build_card_fits(models: pd.DataFrame) -> pd.DataFrame:
    a = pd.read_csv(REPO / "capability" / "data" / "raw" / "aeci_all.csv")
    a = a[a["value_type"].isin(["printed", "figure_read", "anchor_by_definition"])]
    a = a[a["fit_card"].isin(CARD_TO_FIT)]
    rows = []
    for _, r in a.iterrows():
        rows.append(dict(fit=CARD_TO_FIT[r["fit_card"]], card_date=r["card_date"], model=CARD_TO_POST[r["model"]],
                         value=float(r["value"]), own_card=int(r["own_card"]), value_type=r["value_type"],
                         public_date=r["public_release_date"]))
    pub = models.set_index("name")
    for _, r in models.iterrows():
        rows.append(dict(fit="post", card_date="2026-12-04", model=r["name"], value=r["aeci"], own_card=0,
                         value_type="post_figure_data", public_date=r["public_date"]))
    df = pd.DataFrame(rows)
    df["fit_order"] = df["fit"].map({f: i for i, f in enumerate(CARD_FIT_ORDER)})
    # internal date of each model where the post gives one
    df["t_internal"] = df["model"].map(pub["t_internal"].to_dict())
    return df.sort_values(["fit_order", "t_internal", "model"]).reset_index(drop=True)


def build_public_eci() -> pd.DataFrame:
    iv = pd.read_csv(REPO / "capability" / "data" / "index_values.csv")
    iv = iv[(iv.scale == "eci_public") & (iv.fit == "epoch_bayes_2026-11")].drop_duplicates("model_id")
    rel = releases().set_index("release_id")
    rows = []
    for rid, nm in ECI_NAME.items():
        m = iv[iv.model_id == nm]
        if m.empty:
            continue
        m = m.iloc[0]
        rows.append(dict(release_id=rid, eci_name=nm, family=family_of(rid), public_date=rel.loc[rid, "date"],
                         t_public=yr(rel.loc[rid, "date"]), eci=float(m["value"]),
                         eci_lo90=m["lo"], eci_hi90=m["hi"]))
    return pd.DataFrame(rows).sort_values("t_public").reset_index(drop=True)


def build_all(write=True):
    models = build_models()
    oai = build_openai()
    fits = build_card_fits(models)
    eci = build_public_eci()
    if write:
        models.to_csv(DATA / "models.csv", index=False)
        oai.to_csv(DATA / "openai.csv", index=False)
        fits.to_csv(DATA / "card_fits.csv", index=False)
        eci.to_csv(DATA / "public_eci.csv", index=False)
    return dict(models=models, openai=oai, fits=fits, eci=eci)


FILES = {"models": "models.csv", "openai": "openai.csv", "fits": "card_fits.csv", "eci": "public_eci.csv"}


def load_all(sources=None):
    """Read the derived tables (after build_all) with dates parsed. `sources` may map each key to a
    file-like object instead of the file in data/ (used by normalise)."""
    src = sources or {k: DATA / v for k, v in FILES.items()}
    m = pd.read_csv(src["models"])
    for c in ("internal_date", "public_date"):
        m[c] = pd.to_datetime(m[c]).dt.date
    m.loc[m.kind == "internal", "public_date"] = None
    o = pd.read_csv(src["openai"])
    f = pd.read_csv(src["fits"])
    e = pd.read_csv(src["eci"])
    e["public_date"] = pd.to_datetime(e["public_date"]).dt.date
    return dict(models=m, openai=o, fits=f, eci=e)


def normalise(built: dict):
    """The tables from build_all(write=False), round-tripped through CSV in memory so they are
    exactly what load_all would read from disk, without writing anything."""
    import io
    src = {}
    for k in FILES:
        buf = io.StringIO()
        built[k].to_csv(buf, index=False)
        buf.seek(0)
        src[k] = buf
    return load_all(src)


def check_against_site(models: pd.DataFrame) -> list[str]:
    """Cross-check the parsed values against the site's copy in data/benchmarks.json. Returns problems."""
    import json
    b = json.loads((REPO / "data" / "benchmarks.json").read_text())["charts"]["aeci"]
    probs = []
    site = {p["post_label"]: p["score"] for p in b["released_dec4_post"]["points"]}
    for p in b["internal_models"]["points"]:
        site[p["label"].replace(", ", " ").replace("Internal model", "Internal model")] = p["score"]
    for _, r in models.iterrows():
        key = r["name"]
        if key in site and abs(site[key] - r["aeci"]) > 1e-9:
            probs.append(f"{key}: post table {r['aeci']} vs site {site[key]}")
    return probs
