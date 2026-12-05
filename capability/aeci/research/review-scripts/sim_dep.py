import sys, numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1])
from aecimodel import data as dl, mapping, structural as st
from aecimodel.candidates import Obs
from aecimodel.common import AS_OF, yr, month_ends, rng
from aecimodel.releases import ReleaseModel
D = dl.load_all(); models, fits, eci = D["models"], D["fits"], D["eci"]
t0 = yr(AS_OF)
ob = Obs(models.t_internal.values, models.aeci.values, t0, models.loss.values)
grid = np.array([yr(d) for d in month_ends(AS_OF, "2027-12-31")])
grid = np.unique(np.r_[np.arange(t0+7/365, grid[-1], 7/365), grid])
kmap = {3:1.0, 6:1.0, 12:2.35}
N=8000
P = st.internal_paths(ob, grid, N, rng(500), kmap=kmap, model="ens")
look = st.PathLookup(ob, grid, P)
fam = mapping.family_points(models, eci, fits)
relm = ReleaseModel()
r0 = 179.4
dec31 = yr("2026-12-31")
def run(comonotone, p_freeze=0.5, offset_mode="pool", seed=1):
    g = np.random.default_rng(seed)
    lags = st.lag_pool(models); pause = yr(st.PAUSE_DATE)
    u = g.random(N)
    R = np.full(N, r0); res = {}
    for f in ("opus","sonnet","fable","haiku"):
        offs, sds = st.offset_pool(fam, f)
        days, cdf = relm.cdf[f]
        uu = u if comonotone else g.random(N)
        Dd = t0 + np.interp(uu*cdf[-1], np.r_[0,cdf], np.r_[0,days])/365
        L = g.choice(lags, N)/365; te = Dd-L
        if f in st.FREEZE_FAMS:
            frz = g.random(N) < p_freeze; te = np.where(frz, np.minimum(te, pause), te)
        if offset_mode == "recent" and f in st.FRONTIER_FAMS:
            O = np.maximum(g.normal(4.0, 2.0, N), 0)   # alternative: released models sit ~2.4-7 below disclosed internal models
        else:
            O = st.sample_offsets(offs, sds, N, g, {"haiku":3.0,"sonnet":1.0}.get(f,0.0))
        V = st.release_value(look.at(te), O, g)
        res[f] = (np.median(V), np.mean(V>=186.3-1e-9), np.mean(np.abs(V-186.3)<0.5), np.mean(Dd<=dec31))
        R = np.where(Dd<=dec31, np.maximum(R, V), R)
    return res, np.quantile(R,[0.1,0.5,0.9]), np.mean(R>r0)
for c in (False, True):
    res, q, p = run(c)
    print("comonotone" if c else "independent", "R(2026-12-31) q10/50/90", np.round(q,2), "P(R>179.4)", round(p,3))
    for k,v in res.items(): print("  ", k, "median %.2f P(>=186.3) %.2f P(|V-186.3|<0.5) %.2f P(by Dec31) %.2f" % v)
res,q,p = run(False, offset_mode="recent")
print("frontier offsets ~N(4,2):", {k: round(v[0],2) for k,v in res.items()}, "R end-2026 median", round(q[1],2))
# Haiku: at fixed date
for d in ("2027-01-31","2027-07-11"):
    print("I median at", d, round(float(np.median(look.at(np.full(N, yr(d))))),2))
offs, sds = st.offset_pool(fam, "haiku"); print("haiku offsets", offs, sds)
offs, sds = st.offset_pool(fam, "sonnet"); print("sonnet offsets", np.round(offs,2))
offs, sds = st.offset_pool(fam, "opus"); print("frontier offsets", np.round(offs,2))
