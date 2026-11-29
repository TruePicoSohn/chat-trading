# r750b: Zahlen fuers Investor-PDF (r750): Rueckrechnung je System auf 100K (Index R 1.250, Gold, BTC 625 $) und Verteilung FTMO 100K (streng, 2.000 Pfade) fuer den Plan.
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
g = {"__name__": "modul"}; src = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('VAR = {"A ')], g)
KAL, tage, G2, var, ftmo_p, T0 = g["KAL"], g["tage"], g["G2"], g["var"], g["ftmo_p"], g["T0"]
idx = T0 + pd.to_timedelta(KAL, unit="D")
def reihe(tg): return pd.Series([sum(u for u, _ in d) for d in tg], index=idx)
PLAN = var(1250, 625, 0); NAS = tage(1250, None); NG = tage(1250, G2)
ges, nas = reihe(PLAN), reihe(NAS); gold = reihe(NG) - nas; btc = ges - reihe(NG)
tr = np.array([u for d in PLAN for u, _ in d]); mon = ges.groupby(ges.index.to_period("M")).sum(); eq = ges.cumsum()
K = dict(trades=len(tr), treffer=100 * (tr > 0).mean(), pf=tr[tr > 0].sum() / -tr[tr < 0].sum(), netto=ges.sum(), dd=(eq.cummax() - eq).max(), schlechtester_tag=ges.min(),
         monate_pos=100 * (mon > 0).mean(), jahre=ges.groupby(ges.index.year).sum().round(0).to_dict(), kurven=dict(ges=eq, nas=nas.cumsum(), gold=gold.cumsum(), btc=btc.cumsum()),
         korr=pd.DataFrame(dict(nas=nas, gold=gold, btc=btc)).corr().round(2).to_dict())
rng = np.random.default_rng(7502); tn = 504; starts = [rng.integers(0, len(KAL) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
A = np.array([s["netto"] for s in (ftmo_p([PLAN[a + i] for a in st_ for i in range(20)][:tn], kal_p, True, 10000) for st_ in starts)])
pickle.dump(dict(K=K, vert=A / 24), open(S + "r750b.pkl", "wb"))
print(f"Trades {K['trades']}, Treffer {K['treffer']:.0f} %, PF {K['pf']:.2f}, Netto {K['netto']:,.0f}, DD {K['dd']:,.0f}, schlechtester Tag {K['schlechtester_tag']:,.0f}, Monate+ {K['monate_pos']:.0f} %")
print("Jahre", K["jahre"]); print("Korrelation", K["korr"]); print(f"Verteilung Median {np.median(A)/24:,.0f}, 5 % {np.quantile(A,.05)/24:,.0f}, 95 % {np.quantile(A,.95)/24:,.0f}")
