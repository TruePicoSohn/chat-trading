# Runde 43: MNQ-IB mit neuen Filtern (Wochen-Value-Area, 1h-EMA200) im Paket Gold ruhig + MES + MNQ-IB - Prop
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r41.py").read(); src = src[:src.index("SETS = {")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
src = open("nacht/r39.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("P = {")])
ibx = B[(B.m == "MNQ") & (B.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")].reset_index(drop=True)
F = merkmale("MNQ", ibx.t_ein.to_numpy(np.int64), ibx.dir.to_numpy(), ibx.stop.to_numpy())
wva = F["Profil Woche: ausserhalb Value Area in Richtung"].to_numpy(); e200 = F["1h ueber EMA200 in Richtung"].to_numpy(); t3 = ibx.trend.to_numpy() >= 3
V = {"T>=3 (jetzt)": t3, "Woche ausserhalb VA": wva, "T>=3 oder Woche ausserhalb VA": t3 | wva, "1h ueber EMA200": e200,
     "Woche ausserhalb VA und 1h EMA200": wva & e200, "T>=1 und Woche ausserhalb VA": (ibx.trend.to_numpy() >= 1) & wva}
rows = []
for vn, mk in V.items():
    x = ibx[mk]; R = x.R.to_numpy(); y = pd.to_datetime(x.t_aus, unit="s").dt.year.to_numpy()
    print(f"{vn:36s} n {len(R)} ({len(R)/60:.1f}/Mon) WR {(R>0).mean():.2f} PF {scalp.pf(R):.2f} | 21-23 {scalp.pf(R[y<=2023]):.2f} 24-26 {scalp.pf(R[y>=2024]):.2f} | " + " ".join(f"{q}:{scalp.pf(R[y==q]):.2f}" for q in range(2021, 2027)), flush=True)
    IBV = x[["t_ein", "t_aus", "R", "stop"]].assign(p=0)
    for rg, firma in itertools.product((400, 500), ("Lucid", "MFFU")):
        tv, n = pk([("MGC", G_ALT, 1), ("ES", [MES], 0.5), ("MNQ", [IBV], 0.5)], rg); s = sim_hyb(tv, tv, firma)
        rows.append(dict(mnq_filter=vn, risiko=rg, firma=firma, tr_mon=n / 60, usd_mon=tv.sum() / 60, **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")}))
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
