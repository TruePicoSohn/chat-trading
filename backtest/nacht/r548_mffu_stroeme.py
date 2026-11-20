# Runde 548: MFFU mit MEHREREN intraday-Stroemen (alle flat zum Sitzungsende): P (NQ Box-Ausbruch, 1 MNQ), MR-Tag NQ (RSI2<15, 1 MNQ), MR-Tag S&P (RSI2<20, 1 MES),
# Gold "3 Down" als Sitzung (SMA200, 1 MGC). Einzeln je Jahr, Korrelation, und MFFU 2-Jahres-Simulation mit Skalierung (Monate mit Auszahlung Jahr 1 / Jahr 2).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
src = open("nacht/r486_mffu_builder.py").read().split("def auswerten")[0].replace('return {"Auszahlungen": len(auszahl),', 'return {"liste": [d for d, _ in auszahl], "Auszahlungen": len(auszahl),')
exec(src)
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def mr(name, thr, pv, kost):
    qs, _, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu); sig = (rsi2(D.c) < thr).shift(1).fillna(False).astype(bool)
    return pd.Series(((D.c - D.o - kost) * pv)[sig].values, index=D.index[sig])
P = pd.read_csv("nacht/r521_p_basis_trades.csv").groupby("datum").usd.sum(); P.index = pd.to_datetime(P.index)
MRN = mr("NAS100", 15, 2.0, 1.74); MRS = mr("SP500", 20, 5.0, 1.0)
qs, _, (auf, zu) = M["Gold"]; G = tagesdaten(qs, auf, zu); c = G.c; dn = ((c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3)) & (c > c.rolling(200).mean())).shift(1).fillna(False).astype(bool)
GD = pd.Series(((G.c - G.o - 0.6) * 10.0)[dn].values, index=G.index[dn])
# Gold-Sitzung beginnt 18:00 am Vortag -> Datum = Handelstag (Ende 16:50), passt zu den anderen Tagesdaten
ST = {"P": P, "MR-NQ": MRN, "MR-SPX": MRS, "Gold-3Down": GD}
ST = {k: v[(v.index >= "2018-01-01") & (v.index <= "2026-10-31")] for k, v in ST.items()}
for k, v in ST.items():
    j = v.groupby(v.index.year).sum(); print(f"{k:11s}: {len(v):4d} Tage, {v.sum():+8,.0f} $, PF {pf(v.to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)} | " + " ".join(f"{y}:{x:+.0f}" for y, x in j.items()))
T = pd.DataFrame(ST).fillna(0.0); T = T.groupby(level=0).sum(); print("Korrelation der Tages-Ergebnisse:\n" + T.corr().round(2).to_string())
S = T.sum(axis=1); j = S.groupby(S.index.year).sum(); eq = S.cumsum()
print(f"ALLE 4 je 1 Kontrakt: {S.sum():+,.0f} $, PF (Tage) {pf(S[S != 0].to_numpy()):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}, max. Rueckgang {(eq.cummax() - eq).max():,.0f} $, "
      f"Monate plus {(S.groupby(S.index.to_period('M')).sum() > 0).mean():.0%} | " + " ".join(f"{y}:{x:+.0f}" for y, x in j.items()))
def lauf(S, name):
    alle = pd.bdate_range(S.index[0], S.index[-1]); dd = {d.strftime("%Y-%m-%d"): [v] for d, v in S.items() if v != 0}
    tl = [(d.strftime("%Y-%m-%d"), dd.get(d.strftime("%Y-%m-%d"), [])) for d in alle]; E = []
    for st in range(0, max(1, len(tl) - 504), 10):
        rr = simuliere(tl, st, max_tage=504); g = pd.Timestamp(tl[st][0]) + pd.Timedelta(days=365)
        E.append((len({(x.year, x.month) for x in rr["liste"] if x < g}), len({(x.year, x.month) for x in rr["liste"] if x >= g}), rr["netto"] / 2, rr["Evals"]))
    E = np.array(E)
    print(f"  MFFU {name:24s}: Monate mit Auszahlung Jahr 1 Median {np.median(E[:, 0]):.0f}, Jahr 2 Median {np.median(E[:, 1]):.0f} (Mittel {E[:, 1].mean():.1f}, >=6: {(E[:, 1] >= 6).mean():.0%}) | "
          f"netto/Jahr Median {np.median(E[:, 2]):,.0f} $ (25 % {np.percentile(E[:, 2], 25):,.0f}) | Evals 2 J. {np.median(E[:, 3]):.0f}", flush=True)
for k in (1, 2, 3, 4): lauf(S * k, f"alle 4 Stroeme x{k}")
