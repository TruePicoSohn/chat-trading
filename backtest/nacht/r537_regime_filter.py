# Runde 537: Vorab festgelegter Volatilitaets-Filter fuer die MFFU-tauglichen Nasdaq-Tagesstrategien: "handeln nur, wenn die 20-Tage-Schwankung
# (Std. der Tagesrenditen) ueber ihrem Median der letzten 250 Tage liegt" (und Gegenprobe: nur ruhige Phasen). Bausteine: P (r521, 1 MNQ) und
# Mean-Reversion-Tageshandel (RSI2<15 ohne Trendfilter, Kauf 09:30 / Verkauf 16:00, ohne Stop, 1 MNQ). Je Jahr $ und PF; zusammen; MFFU-Monate.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
src = open("nacht/r486_mffu_builder.py").read().split("def auswerten")[0].replace('return {"Auszahlungen": len(auszahl),', 'return {"liste": [d for d, _ in auszahl], "Auszahlungen": len(auszahl),')
exec(src)
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
qs, _, (auf, zu) = M["NAS100"]; D = tagesdaten(qs, auf, zu); ret = D.c.pct_change(); vol = ret.rolling(20).std(); hoch = (vol > vol.rolling(250).median()).shift(1)   # Stand Vortag
r = rsi2(D.c); sig = (r < 15).shift(1).fillna(False)    # Signal am Vortag
MR = pd.Series(((D.c - D.o - 1.74) * 2.0)[sig.astype(bool)].values, index=D.index[sig.astype(bool)])
P = pd.read_csv("nacht/r521_p_basis_trades.csv"); P = P.groupby("datum").usd.sum(); P.index = pd.to_datetime(P.index)
H = hoch.reindex(pd.to_datetime(sorted(set(P.index) | set(MR.index)))).fillna(False).astype(bool)
for name, S in (("P (Box-Ausbruch)", P), ("Mean-Reversion Tag", MR), ("P + MR (je 1 MNQ)", P.add(MR, fill_value=0))):
    S = S[S.index >= "2018-01-01"]; h = H.reindex(S.index).fillna(False).astype(bool)
    for filt, sel in (("alle Tage", np.ones(len(S), bool)), ("nur hohe Schwankung", h.to_numpy()), ("nur ruhige Phasen", ~h.to_numpy())):
        x = S[sel]; j = x.groupby(x.index.year).sum()
        print(f"{name:20s} {filt:20s}: {len(x):4d} Tage, {x.sum():+8,.0f} $, PF {pf(x.to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)} | " + " ".join(f"{y}:{v:+.0f}" for y, v in j.items()), flush=True)
def mffu(serie, name):
    s = serie.groupby(level=0).sum().sort_index(); alle = pd.bdate_range(s.index[0], s.index[-1]); dd = {d.strftime("%Y-%m-%d"): [v] for d, v in s.items()}
    tl = [(d.strftime("%Y-%m-%d"), dd.get(d.strftime("%Y-%m-%d"), [])) for d in alle]; E = []
    for st in range(0, max(1, len(tl) - 252), 10):
        rr = simuliere(tl, st, max_tage=252); E.append((len({(x.year, x.month) for x in rr["liste"]}), rr["netto"], rr["Evals"]))
    E = np.array(E); print(f"  MFFU {name}: Monate mit Auszahlung Median {np.median(E[:, 0]):.0f} (Mittel {E[:, 0].mean():.1f}), keiner {(E[:, 0] == 0).mean():.0%}, netto Median {np.median(E[:, 1]):,.0f} $, Evals {np.median(E[:, 2]):.0f}")
S = P.add(MR, fill_value=0); S = S[S.index >= "2018-01-01"]; h = H.reindex(S.index).fillna(False).astype(bool)
for k in (3, 5, 8): mffu(S * k, f"P+MR x{k} alle Tage"); mffu(S[h] * k, f"P+MR x{k} nur hohe Schwankung")
