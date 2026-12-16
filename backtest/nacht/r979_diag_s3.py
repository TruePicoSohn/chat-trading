# Diagnose S3: Stopweite und Ergebnis ohne Kosten (MNQ NY), nur Beschreibung
import numpy as np, pandas as pd, collections
src = open("nacht/r979_bigtrade_sitzungen.py").read(); exec(src[:src.index("SITZ = {")])
SR = []
_lauf = lauf
def lauf(O, H, L, C, k0, d, e, sl, tp, kend):
    x = _lauf(O, H, L, C, k0, d, e, sl, tp, kend); SR.append((abs(e - sl), d * (x - e) / abs(e - sl))); return x
ld = Lader("/home/user/btc/databento/MNQ_trades/20*/*.parquet", 1); ds = sorted(ld.dat); hist = collections.deque(maxlen=20); erg = collections.defaultdict(list)
for tag in pd.date_range(pd.Timestamp(ds[0]) + pd.Timedelta(days=1), pd.Timestamp(ds[-1]) - pd.Timedelta(days=1), freq="D"):
    if tag.dayofweek > 4: continue
    a = (tag + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC").value; G = ld.fenster(a, a + N * 60 * NS)
    if G is None or len(G) < 30000: continue
    G = G[G.inst == G.groupby("inst")["size"].sum().idxmax()].sort_values("t", kind="stable"); O, H, L, C = kerzen(G.t.to_numpy(), G.price.to_numpy().astype(float), a, N)
    G = G[G.side.isin(["B", "A"])]; g = G.groupby(["t", "side"], sort=False).agg(q_=("size", "sum"), pmin=("price", "min"), pmax=("price", "max")).reset_index()
    o = (g.t.to_numpy(), np.where(g.side.to_numpy() == "B", 1, -1), g.q_.to_numpy().astype(float), g.pmin.to_numpy(), g.pmax.to_numpy())
    ok, fl, h = filter_fn(o, a, hist)
    if ok:
        SR.clear(); out = handel(O, H, L, C, fl, 1.75, 0.25)
        for x, (R, rg) in zip([x for x in out if x["art"] != "Umkehr"] , SR): erg[x["art"]].append((R, rg))
    hist.append(h)
for art, v in sorted(erg.items()):
    v = np.array(v); print(f"{art:12s} n {len(v):4d} | Stopweite Median {np.median(v[:,0]):6.2f} Pkt (25-75 %: {np.percentile(v[:,0],25):.2f}-{np.percentile(v[:,0],75):.2f}) | ohne Kosten {v[:,1].mean():+.3f} R, PF {v[v[:,1]>0,1].sum()/-v[v[:,1]<0,1].sum():.2f}")
