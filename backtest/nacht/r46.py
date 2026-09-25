# Runde 46: Strategien HINTEREINANDER verbinden - immer nur 1 Trade im ganzen Konto (ueber alle Maerkte); nach Ausstieg sucht das System den naechsten.
# Vergleich mit parallel (1 Position je Markt). Prop-Simulation.
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r43.py").read(); src = src[:src.index("V = {")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
IBVA = ibx[wva][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
MCLx = OEL[0]
def kette(teile):
    """teile: Liste (markt, df, risikofaktor) in Prioritaetsreihenfolge -> ein Trade gleichzeitig ueber alles"""
    x = pd.concat([df.assign(p=i, m=m, f=f) for i, (m, df, f) in enumerate(teile)]).sort_values(["t_ein", "p"])
    frei = 0; keep = []
    for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()):
        k = t0 >= frei; keep.append(k); frei = t1 if k else frei
    return x[np.array(keep)]
def usd_mix(x, rg):
    out = []
    for (m, f), g in x.groupby(["m", "f"]): out.append(usd(g, m, rg * f))
    return pd.concat(out)
GOLD = [("MGC", g, 1) for g in G_ALT]
TEILE = {"Gold ruhig + MES + MNQ-IB(T3)": GOLD + [("ES", MES, 1), ("MNQ", IBN, 1)],
         "Gold ruhig + MES + MNQ-IB(VA)": GOLD + [("ES", MES, 1), ("MNQ", IBVA, 1)],
         "+ Oel": GOLD + [("ES", MES, 1), ("MNQ", IBN, 1), ("MCL", MCLx, 1)],
         "+ Oel + Gold-IB": GOLD + [("ES", MES, 1), ("MNQ", IBN, 1), ("MCL", MCLx, 1), ("MGC", IBG, 1)],
         "+ Oel + Gold-IB + MNQ-IB(VA)": GOLD + [("ES", MES, 1), ("MNQ", IBN, 1), ("MCL", MCLx, 1), ("MGC", IBG, 1), ("MNQ", IBVA, 1)]}
rows = []
for nm, teile in TEILE.items():
    for modus in ("parallel", "hintereinander"):
        if modus == "parallel":
            per_m = {}
            for m, df, f in teile: per_m.setdefault((m, f), []).append(df)
        for rg, firma in itertools.product((300, 400, 500, 600), ("Lucid", "MFFU")):
            if modus == "parallel":
                fak = {"MGC": 1, "ES": 0.5, "MNQ": 0.5, "MCL": 0.5}
                ms_ = {}
                for m, df, f in teile: ms_.setdefault(m, []).append(df)
                t = pd.concat([usd(einzeln(l), m, rg * fak[m]) for m, l in ms_.items()])
            else:
                t = usd_mix(kette(teile), rg)
            tv = tage(t); s = sim_hyb(tv, tv, firma); j = tv.index.year
            rows.append(dict(paket=nm, modus=modus, risiko=rg, firma=firma, tr_mon=len(t) / 60, wr=(t.R > 0).mean(), usd_mon=tv.sum() / 60,
                             **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")},
                             schlechtestes_jahr=min(tv[j == q].sum() for q in range(2022, 2027))))
    print(nm, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r46.pkl"); pd.set_option("display.width", 270); pd.set_option("display.max_rows", 200)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print("\n== beste je Firma nach Ø ausgezahlt (geplatzt <= 10 %)")
for firma in ("Lucid", "MFFU"):
    print(e[(e.firma == firma) & (e.geplatzt <= 0.10)].sort_values("je_konto", ascending=False).head(8).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
