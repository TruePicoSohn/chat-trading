# Runde 157: (a) Kombi-Signal: lineare Regression der 60-Min-Rendite auf standardisierte Tick-Merkmale, NUR auf 2025 geschaetzt, 2026 geprueft.
# (b) Ereignis-Studie Kapitulation / Uebertreibung: 60-Min-Rendite im aeussersten Bereich + Volumen x-fach -> Rendite danach 15/60/240 Min.
# Handelbar nur, wenn Netto nach ca. 5 Bp Kosten > 0. MBT-Ticks 2025 (Lernen) / 2026 (Pruefen).
import numpy as np, pandas as pd
F = pd.read_pickle("nacht/r156_F.pkl"); Z, jahr, ok, M = pd.read_pickle("nacht/r156_Z.pkl"); lc = np.log(M.c)
Z[240] = (lc.shift(-240) - lc) * 1e4
cols = [c for c in F.columns if c != "Stunde NY"]
X = F[cols].replace([np.inf, -np.inf], np.nan); tr = ok & (jahr == 2025); te = ok & (jahr == 2026)
mu, sd = X[tr].mean(), X[tr].std(); Xs = ((X - mu) / sd).clip(-5, 5).fillna(0)
y = Z[60]; s = tr & y.notna().to_numpy()
beta = np.linalg.lstsq(np.c_[np.ones(s.sum()), Xs[s].to_numpy()], y[s].to_numpy(), rcond=None)[0]
score = pd.Series(np.c_[np.ones(len(Xs)), Xs.to_numpy()] @ beta, index=Xs.index)
print("== (a) Kombi-Signal (60 Min), geschaetzt 2025:")
for yr, m_ in (("2025 (Lernen)", tr), ("2026 (Pruefen)", te)):
    sc, z = score[m_], y[m_]; v = z.notna(); sc, z = sc[v], z[v]
    print(f"  {yr}: IC {sc.rank().corr(z.rank()):.3f}")
    for q in (0.9, 0.99, 0.999):
        hi, lo = sc.quantile(q), sc.quantile(1 - q)
        print(f"     oberste {1 - q:.1%}: Ø {z[sc >= hi].mean():+.1f} Bp (n={int((sc >= hi).sum())}) | unterste: Ø {z[sc <= lo].mean():+.1f} Bp | Long-Short netto nach 5 Bp: {((z[sc >= hi].mean() - z[sc <= lo].mean()) / 2 - 5):+.1f} Bp")
print("\n== (b) Ereignisse: 60-Min-Rendite extrem + Volumen (Rendite danach in Bp, Ø und Anteil positiv):")
r60 = F["Rendite 60m"]; vr = F["Volumen rel. 60m"]
for yr in (2025, 2026):
    m_ = ok & (jahr == yr); q = r60[m_]
    for nm, cond in (("Abverkauf unterstes 1 %", r60 <= q.quantile(0.01)), ("Abverkauf 1 % + Volumen > 2x", (r60 <= q.quantile(0.01)) & (vr > 2)),
                     ("Anstieg oberstes 1 %", r60 >= q.quantile(0.99)), ("Anstieg 1 % + Volumen > 2x", (r60 >= q.quantile(0.99)) & (vr > 2))):
        c_ = cond.to_numpy() & m_
        # nur erstes Ereignis je 60 Min (keine Ueberlappung)
        ix = np.flatnonzero(c_); keep = []; last = -10**9
        for i in ix:
            if i - last >= 60: keep.append(i); last = i
        keep = np.array(keep, int)
        txt = " | ".join(f"{h}m: {Z[h].to_numpy()[keep].mean():+.1f} ({(Z[h].to_numpy()[keep] > 0).mean():.0%})" for h in (15, 60, 240))
        print(f"  {yr} {nm:32s} n={len(keep):4d} -> {txt}")
