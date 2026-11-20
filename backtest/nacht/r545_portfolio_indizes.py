# Runde 545: Mean-Reversion (RSI2<15 ueber SMA200, Kauf naechste Eroeffnung, raus Schluss>SMA5, max 10 Tage) auf 5 Indizes (NAS100, US500 aus 1-s-Ticks;
# DAX, FTSE, Nikkei aus Kassasitzungs-Tageswerten der Ticks) + Gold-Monatswechsel (k=3) + Gold "3 Down" (Kauf naechste Eroeffnung, raus erster hoeherer Schluss).
# Je Baustein: Trades, PF, Jahre plus, Rang gegen Zufall. Portfolio als Vantage-Konto (Hebel je Position), Monate mit Entnahme je 12.
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import tagesdaten, M, rsi2
rng = np.random.default_rng(545)
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def mr(D, spread, name, thr=15, regel="rsi"):
    c = D.c; cv, ov = c.to_numpy(), D.o.to_numpy(); s5 = c.rolling(5).mean().to_numpy(); ok = (c > c.rolling(200).mean()).to_numpy(); r = rsi2(c).to_numpy(); n = len(cv)
    dn = ((c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3))).to_numpy()
    sig = (r < thr) & ok if regel == "rsi" else dn & ok; aus = (lambda j: cv[j] > s5[j]) if regel == "rsi" else (lambda j: cv[j] > cv[j - 1])
    i = 0; T = []
    while i < n - 2:
        if not sig[i]: i += 1; continue
        e_i = i + 1; x_i = None
        for jj in range(e_i, min(n, e_i + 11)):
            if aus(jj) or jj == e_i + 10: x_i = jj; break
        if x_i is None: break
        T.append((D.index[e_i], D.index[x_i], (cv[x_i] - ov[e_i] - spread) / ov[e_i] - 0.04 / 365 * (D.index[x_i] - D.index[e_i]).days, name, x_i - e_i)); i = x_i + 1
    R = np.array([t[2] for t in T]); hold = np.array([t[4] for t in T]); kand = np.flatnonzero(ok[:-12]); zz = []
    for _ in range(300):
        w = rng.choice(kand, len(T)); h = rng.choice(hold, len(T)); zz.append(np.mean((cv[np.minimum(w + h, n - 1)] - ov[np.minimum(w + 1, n - 1)] - spread) / ov[np.minimum(w + 1, n - 1)]))
    j = pd.Series(R).groupby([t[0].year for t in T]).sum()
    print(f"{name:14s}: {len(R):3d} Tr ({D.index[0]:%Y}-{D.index[-1]:%Y}), Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}, Rang gegen Zufall {np.mean(np.array(zz) < R.mean()):.0%}", flush=True)
    return T
def tom(D, spread, k=3):
    C = D.c; per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])[1:]; T = []
    for f in erst:
        e, a = f - 1, f - 1 + k
        if a < len(C): T.append((C.index[e], C.index[a], (C.iloc[a] - C.iloc[e] - spread) / C.iloc[e] - 0.04 / 365 * (C.index[a] - C.index[e]).days, "Gold-Monatsw.", k))
    return T
alle = []
for name, key, spread in (("NAS100", "NAS100", 2.0), ("US500", "SP500", 0.8)):
    qs, _, (auf, zu) = M[key]; alle += mr(tagesdaten(qs, auf, zu), spread, name)
for name, sym, spread in (("DAX", "grxeur", 2.0), ("FTSE", "ukxgbp", 1.5), ("Nikkei", "jpxjpy", 10.0)):
    f = f"daten/index_tage_{sym}.csv"
    if os.path.exists(f):
        D = pd.read_csv(f, index_col=0); D.index = pd.to_datetime(D.index); D = D[D.index.day_of_week < 5]; alle += mr(D, spread, name)
qs, _, (auf, zu) = M["Gold"]; G = tagesdaten(qs, auf, zu); alle += tom(G, 0.35); alle += mr(G, 0.35, "Gold 3-Down", regel="3down")
def konto(trades, hebel, kap0=10000.0, von="2018-11-01"):
    T = sorted([t for t in trades if t[0] >= pd.Timestamp(von)], key=lambda x: x[1]); kap = kap0; hoch = kap0; ent = {}; kurve = []; ti = 0
    for m in pd.period_range(von, T[-1][1], freq="M"):
        while ti < len(T) and T[ti][1].to_period("M") == m: kap += kap * hebel * T[ti][2]; ti += 1
        e = max(0.0, kap - hoch); ent[m] = e; kap -= e; kurve.append(kap)
    s = pd.Series(ent); fen = [(s.iloc[i:i + 12] > 0).sum() for i in range(0, len(s) - 11)]; k = np.array(kurve)
    return np.median(fen), min(fen), (s > 0).mean(), s.mean(), ((np.maximum.accumulate(k) - k) / np.maximum.accumulate(k)).max()
print()
namen = sorted(set(t[3] for t in alle))
for auswahl in (["NAS100", "US500"], ["NAS100", "US500", "Gold-Monatsw."], ["NAS100", "US500", "DAX", "FTSE", "Nikkei"], namen):
    tr = [t for t in alle if t[3] in auswahl]
    for h in (1, 2):
        med, mn, ant, schnitt, dd = konto(tr, h)
        print(f"Portfolio {'+'.join(auswahl):60s} Hebel {h}x: Monate mit Entnahme je 12 Median {med:.0f} (min {mn}), {ant:.0%} aller Monate, Schnitt {schnitt:,.0f} $/Monat je 10.000 $, max. Rueckgang {dd:.0%}", flush=True)
