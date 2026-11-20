# Runde 542: Vantage-Konto (CFD, Halten ueber Nacht erlaubt) mit den robustesten Bausteinen: Index-Mean-Reversion NAS100 + US500 (RSI2<15 ueber SMA200,
# Kauf naechste Eroeffnung, Verkauf wenn Schluss > SMA5, max 10 Tage) und optional Gold-Monatswechsel (k=3). Hebel je Position 1x/2x/3x des Kontos.
# Monatsende: Gewinn ueber dem bisherigen Hoechststand wird entnommen. Zaehlt Monate mit Entnahme je 12 Monate, Rueckgang, Entnahme je Monat.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
def mr_trades(name, thr=15):
    qs, spread, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu); c = D.c; cv, ov = c.to_numpy(), D.o.to_numpy(); s5 = c.rolling(5).mean().to_numpy()
    ok = (c > c.rolling(200).mean()).to_numpy(); r = rsi2(c).to_numpy(); n = len(cv); i = 0; T = []
    while i < n - 2:
        if not (r[i] < thr and ok[i]): i += 1; continue
        e_i = i + 1; x_i = None
        for jj in range(e_i, min(n, e_i + 11)):
            if cv[jj] > s5[jj] or jj == e_i + 10: x_i = jj; break
        if x_i is None: break
        ret = (cv[x_i] - ov[e_i] - spread) / ov[e_i] - 0.04 / 365 * (D.index[x_i] - D.index[e_i]).days
        T.append((D.index[e_i], D.index[x_i], ret, name)); i = x_i + 1
    return T
def tom_trades(k=3):
    qs, spread, (auf, zu) = M["Gold"]; D = tagesdaten(qs, auf, zu); C = D.c; per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])[1:]; T = []
    for f in erst:
        e, a = f - 1, f - 1 + k
        if a < len(C): T.append((C.index[e], C.index[a], (C.iloc[a] - C.iloc[e] - spread) / C.iloc[e] - 0.04 / 365 * (C.index[a] - C.index[e]).days, "GoldTOM"))
    return T
NQ, SP, GT = mr_trades("NAS100"), mr_trades("SP500"), tom_trades(3)
def konto(trades, hebel, kap0=10000.0, von="2018-11-01"):
    T = sorted([t for t in trades if t[0] >= pd.Timestamp(von)], key=lambda x: x[1]); kap = kap0; hoch = kap0; ent = {}
    monate = pd.period_range(von, T[-1][1], freq="M"); ti = 0; tief = kap0; kurve = []
    for m in monate:
        while ti < len(T) and T[ti][1].to_period("M") == m:
            kap += kap * hebel * T[ti][2]; ti += 1
        tief = min(tief, kap); e = max(0.0, kap - hoch); ent[m] = e; kap -= e; kurve.append(kap)
    s = pd.Series(ent); fen = [(s.iloc[i:i + 12] > 0).sum() for i in range(0, len(s) - 11)]
    k = np.array(kurve); dd = ((np.maximum.accumulate(k) - k) / np.maximum.accumulate(k)).max()
    return np.median(fen), min(fen), s.sum() / len(s), s[s > 0].median() if (s > 0).any() else 0, dd, (s > 0).mean()
print(f"Trades: NAS100 {len(NQ)}, US500 {len(SP)}, Gold-Monatswechsel {len(GT)}")
for name, tr in (("NAS100", NQ), ("NAS100 + US500", NQ + SP), ("NAS100 + US500 + Gold-Monatswechsel", NQ + SP + GT)):
    for h in (1, 2, 3):
        med, mn, schnitt, med_ent, dd, ant = konto(tr, h)
        print(f"{name:38s} Hebel {h}x, Start 10.000 \$: Monate mit Entnahme je 12: Median {med:.0f} (min {mn}) | Anteil Monate {ant:.0%} | Entnahme Schnitt {schnitt:,.0f} \$/Monat, "
              f"wenn Entnahme Median {med_ent:,.0f} \$ | max. Rueckgang {dd:.0%}", flush=True)
