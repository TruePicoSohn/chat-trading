# Runde 52: 20 Skripte? Vergleich: 15 Bots in 4 Skripten (je Symbol hintereinander) vs. 15/20 Bots als eigene Skripte
# (jeder Bot eigene Position - auf EINEM Tradovate-Konto nicht moeglich, da je Symbol verrechnet wird; nur als Obergrenze) vs. 20 Bots in 4 Skripten.
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r51.py").read(); src = src[:src.index("out = []")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
def Cx(m, nm): return C[(C.m == m) & (C.name == nm)][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
B15 = {k: v for k, v in basis_bots.items() if k[2] != "Oel Crabel (Paket)"}
B15[("MCL", "NY", "Oel NYSE 5m ruhig")] = [Cx("MCL", "nyse0930_5 3R T>=3 ruhig")]
B15[("MCL", "NY", "Oel Stretch")] = [Cx("MCL", "S4 Stretch, Stop Eroeffnung, bis Schluss [ruhig+T>=3]")]
B15[("MCL", "NY", "Oel NYSE 15m ruhig")] = [Cx("MCL", "nyse0930_15 2R T>=3 ruhig")]
# 5 weitere robuste Bots (PF >= 1,5, beide Zeitraeume >= 1,2, >= 4 von 5 Jahren plus, >= 40 Trades), andere Grundstrategie als vorhandene
vorhanden = {"asien20_30", "asien18_60", "london03_15", "crabel", "comex0820_15", "S2", "nyse0930_5", "nyse0930_15", "london03_30", "MNQ-IB", "S5", "S4"}
K = S[(S.pf >= 1.5) & (S.pf_is >= 1.2) & (S.pf_oos >= 1.2) & (S.jahre_plus >= 4) & (S.n >= 40)].copy()
K["basis"] = K.name.str.split(" ").str[0]
K = K[~K.apply(lambda r: (r.m, r.basis) in {(k[0], n.split(" ")[0]) for k in B15 for n in [k[2]]} or r.basis in vorhanden and False, axis=1)]
K = K.sort_values("avgR", ascending=False).groupby(["m", "basis"]).head(1)
print("== Zusatz-Kandidaten"); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print(K.drop(columns="basis").head(12).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
B20 = dict(B15)
for r in K.head(5).itertuples(): B20[(r.m, "extra", r.name)] = [Cx(r.m, r.name)]
pol = POL["dynamisch 15 % / 8 %"]
def lauf(bots, je_symbol_hintereinander=True):
    global DAYS
    if je_symbol_hintereinander:
        T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    else:
        T_ = [einzeln(bots[k]).assign(m=k[0]) for k in bots]
    TR = pd.concat(T_).sort_values("t_aus"); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    out = {}
    for firma in ("Lucid", "MFFU"):
        ss = list(range(0, len(DAYS) - 500, 5)); res = [konto_ev(s, pol, firma) for s in ss]
        st = np.array([r[0] for r in res]); erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        out[firma] = dict(tr_mon=len(TR) / 60, bestanden=(st == "bestanden").mean(), geplatzt=(st == "geplatzt").mean(), erste_ausz_tag=np.median(erste),
                          ausgezahlt_12m=np.mean([sum(x for _, x in r[1]) for r in res]))
    return out
V = {"15 Bots in 4 Skripten (je Symbol hintereinander)": (B15, True),
     "15 Bots als 15 eigene Skripte (theoretisch)": (B15, False),
     "20 Bots in 4 Skripten": (B20, True),
     "20 Bots als 20 eigene Skripte (theoretisch)": (B20, False)}
rows = []
for vn, (b, h) in V.items():
    o = lauf(b, h)
    for firma, d in o.items(): rows.append(dict(variante=vn, bots=len(b), firma=firma, **d))
    print(vn, flush=True)
print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
