# Runde 543: MFFU im eingeschwungenen Zustand: 2-Jahres-Laeufe, Monate mit Auszahlung getrennt fuer Jahr 1 (Eval + Aufbau) und Jahr 2.
# Strom: P (Box-Ausbruch) + Mean-Reversion-Tageshandel NQ (je 1 MNQ) [+ Mean-Reversion Tageshandel S&P je 1 MES], skaliert.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
src = open("nacht/r486_mffu_builder.py").read().split("def auswerten")[0].replace('return {"Auszahlungen": len(auszahl),', 'return {"liste": [d for d, _ in auszahl], "Auszahlungen": len(auszahl),')
exec(src)
def mr(name, thr, pv, kost):
    qs, _, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu); sig = (rsi2(D.c) < thr).shift(1).fillna(False).astype(bool)
    return pd.Series(((D.c - D.o - kost) * pv)[sig].values, index=D.index[sig])
P = pd.read_csv("nacht/r521_p_basis_trades.csv").groupby("datum").usd.sum(); P.index = pd.to_datetime(P.index)
MRN = mr("NAS100", 15, 2.0, 1.74); MRS = mr("SP500", 20, 5.0, 1.0)
def lauf(S, name):
    s = S.groupby(level=0).sum().sort_index(); s = s[s.index >= "2018-01-01"]; alle = pd.bdate_range(s.index[0], s.index[-1]); dd = {d.strftime("%Y-%m-%d"): [v] for d, v in s.items()}
    tl = [(d.strftime("%Y-%m-%d"), dd.get(d.strftime("%Y-%m-%d"), [])) for d in alle]; E = []
    for st in range(0, max(1, len(tl) - 504), 10):
        rr = simuliere(tl, st, max_tage=504); t0 = pd.Timestamp(tl[st][0]); grenze = t0 + pd.Timedelta(days=365)
        m1 = {(x.year, x.month) for x in rr["liste"] if x < grenze}; m2 = {(x.year, x.month) for x in rr["liste"] if x >= grenze}
        E.append((len(m1), len(m2), rr["netto"] / 2, rr["Evals"]))
    E = np.array(E)
    print(f"{name:34s}: {len(E)} Starts | Monate mit Auszahlung Jahr 1 Median {np.median(E[:, 0]):.0f}, JAHR 2 Median {np.median(E[:, 1]):.0f} (Mittel {E[:, 1].mean():.1f}, >=6: {(E[:, 1] >= 6).mean():.0%}, >=10: {(E[:, 1] >= 10).mean():.0%}) | "
          f"netto/Jahr Median {np.median(E[:, 2]):,.0f} $ | Evals in 2 J. {np.median(E[:, 3]):.0f}", flush=True)
for k in (3, 5, 8):
    lauf(P.add(MRN, fill_value=0) * k, f"P + MR-NQ  x{k} MNQ")
    lauf(P.add(MRN, fill_value=0).mul(k).add(MRS * k, fill_value=0), f"P + MR-NQ x{k} + MR-SPX x{k} MES")
