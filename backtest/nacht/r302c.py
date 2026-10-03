# Runde 302c: Pruefung der besten MNQ-Plan-Filter aus r302b. EIGENER FEHLER in r302b: "Uebernachtspanne" nahm nm>=18:00 desselben KALENDERtags
# = den Abend NACH der Sitzung (Blick in die Zukunft). Hier richtig: Sitzungstag d.tag (Wechsel 18:00), Spanne 18:00 Vortag bis 09:29.
# Zusaetzlich: Schwelle nur aus VERGANGENEN Tagen (gleitendes 250-Tage-Quantil), Nachbarschwellen 10-60 %, je Baustein.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
zper = lambda s: np.where(s < "2024", 0, np.where(s < "2026", 1, 2))
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = TR.dt.astype(str); TR["usd"] = TR.usd.astype(float)
d = markt.lade("MNQ").reset_index(drop=True)
d["sd"] = pd.to_datetime(d.tag, unit="D").dt.strftime("%Y-%m-%d")
print("Pruefung Sitzungsdatum:", d[d.nymin == 600].sd.iloc[-1], pd.to_datetime(d[d.nymin == 600].t.iloc[-1], unit="s", utc=True).tz_convert("America/New_York"))
rth = d[(d.nymin >= 570) & (d.nymin < 960)].groupby("sd").agg(h=("h", "max"), l=("l", "min"), o=("o", "first"), c=("c", "last"))
ov = d[(d.nymin >= 1080) | (d.nymin < 570)].groupby("sd").agg(oh=("h", "max"), ol=("l", "min"))
falsch = d.assign(cd=pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"))
falsch = falsch[(falsch.nymin >= 1080) | (falsch.nymin < 570)].groupby("cd").agg(oh=("h", "max"), ol=("l", "min"))
r = rth.join(ov); atr = (r.h - r.l).rolling(14).mean().shift(1)
r["onr"] = (r.oh - r.ol) / atr; r["onr_falsch"] = (falsch.oh - falsch.ol).reindex(r.index) / atr
r["gap"] = (r.o - r.c.shift(1)) / atr
for c_ in ("onr", "onr_falsch", "gap"): r[c_ + "_rang"] = r[c_].rolling(250, min_periods=60).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)   # nur Vergangenheit
T = TR.join(r[["onr_rang", "onr_falsch_rang", "gap"]], on="dt"); frueh = (T.ein < 570).to_numpy(); p = zper(T.dt.to_numpy()); u = T.usd.to_numpy()
base = [pf(u[p == k]) for k in range(3)]; print(f"Basis: PF {base[0]:.2f}/{base[1]:.2f}/{base[2]:.2f}  Summe {u.sum():+,.0f}  N {len(u)}")
def zeig(name, m):
    m = np.asarray(m, bool); q = [pf(u[(p == k) & m]) for k in range(3)]
    print(f"  {name:48s} behalten {m.mean():4.0%}  PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f}  Summe {u[m].sum():+9,.0f}  {'besser' if all(q[k] > base[k] for k in range(3)) else ''}")
for spalte, lab in (("onr_falsch_rang", "ALT (mit Abend danach = Fehler)"), ("onr_rang", "RICHTIG (18:00 Vortag - 09:29)")):
    print(f"\nUebernachtspanne {lab}, Schwelle = Rang unter den letzten 250 Tagen:")
    for q_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6): zeig(f"Rang > {q_:.0%}", (T[spalte] > q_) | frueh)
print("\nGap in Trade-Richtung:"); zeig("Gap in Trade-Richtung", (np.sign(T.gap) == T.dr) | frueh); zeig("Gap gegen Trade-Richtung", (np.sign(T.gap) == -T.dr) | frueh)
print("\nJe Baustein (Uebernachtspanne RICHTIG, Rang > 50 %):")
for b in sorted(T.k.unique()) if "k" in T else []:
    mb = (T.k == b).to_numpy(); ub = u[mb]; pb = p[mb]; m = ((T.onr_rang > 0.5) | frueh).to_numpy()[mb]
    print(f"  {b}: ohne {pf(ub[pb==0]):.2f}/{pf(ub[pb==1]):.2f}/{pf(ub[pb==2]):.2f} | mit Filter {pf(ub[(pb==0)&m]):.2f}/{pf(ub[(pb==1)&m]):.2f}/{pf(ub[(pb==2)&m]):.2f} | ohne-Filter-Rest {pf(ub[(pb<3)&~m]):.2f} N {mb.sum()}")
print("Spalten TR:", list(TR.columns))
