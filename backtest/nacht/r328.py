# Runde 328 (Nacht-Zyklus 23): "FUEHRUNG" ALS FILTER FUER DEN SITZUNGSPLAN. Plan-Trade nur nehmen, wenn MNQ beim Einstieg in Trade-Richtung staerker ist als ES
# (relative Staerke = MNQ-Rendite - ES-Rendite seit 18:00 / seit Vortagsschluss 16:00 / seit 09:30 / letzte 60 Min). Gegenprobe: nur wenn MNQ schwaecher.
# KORREKTUR: erster Lauf nahm die Kerze NACH dem Einstieg (1 Minute Blick voraus) -> jetzt Kerze, die zur Einstiegszeit schliesst.
# Kontrolle: 300 Zufallsfilter mit gleichem Anteil behaltener Trades (je Baustein und gesamt).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = TR.dt.astype(str); TR["usd"] = TR.usd.astype(float)
from rahmen304 import matrizen, ausrichten
X = matrizen("MNQ"); Y = matrizen("ES"); A, _ = ausrichten(X, Y); C = X["C"]; Cq = A["C"]; e = X["end"]
pos = pd.Index(X["datum"].strftime("%Y-%m-%d")).get_indexer(TR.dt); idx = ((TR.ein.to_numpy() - 1 - 1080) % 1440).clip(0, X["C"].shape[1] - 1); ok = pos >= 0   # 'ein' = Schlusszeit -> Kerze, die bei 'ein' schliesst (kein Blick voraus)
def rs(ref):     # ref: Funktion (s, i) -> Referenz-Minute
    out = np.full(len(TR), np.nan)
    for k in np.flatnonzero(ok):
        s, i = pos[k], idx[k]; r = ref(s, i)
        if r is None or r >= i: continue
        a_, b_ = (C[s, i], C[s, r]) if r >= 0 else (C[s, i], C[s - 1, e - 1] if s > 0 else np.nan); qa, qb = (Cq[s, i], Cq[s, r]) if r >= 0 else (Cq[s, i], Cq[s - 1, e - 1] if s > 0 else np.nan)
        out[k] = np.log(a_ / b_) - np.log(qa / qb)
    return out
RS = {"seit 18:00": rs(lambda s, i: 0), "seit Vortagsschluss 16:00": rs(lambda s, i: -1), "seit 09:30": rs(lambda s, i: 930 if i > 930 else None), "letzte 60 Min": rs(lambda s, i: i - 60 if i >= 60 else None)}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); per = np.where(TR.dt < "2024", 0, np.where(TR.dt < "2026", 1, 2)); u = TR.usd.to_numpy(); dr = TR.dr.to_numpy()
rng = np.random.default_rng(328)
def zeile(nm, m, sub):
    m = m & sub; q = [pf(u[sub & m & (per == k)]) for k in range(3)]; base = [pf(u[sub & (per == k)]) for k in range(3)]
    anteil = m.sum() / max(sub.sum(), 1); zuf = []
    for _ in range(300):
        mz = sub & (rng.random(len(u)) < anteil); qz = [pf(u[mz & (per == k)]) for k in range(3)]; zuf.append(all(qz[k] > base[k] for k in range(3)))
    besser = all(q[k] > base[k] for k in range(3))
    return f"  {nm:52s} behalten {anteil:4.0%} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} (ohne {base[0]:.2f}/{base[1]:.2f}/{base[2]:.2f}) Summe {u[m].sum():+9,.0f} $ (ohne {u[sub].sum():+9,.0f}) {'BESSER' if besser else '      '} Zufall besser: {np.mean(zuf):.0%}"
for bs in ["alle"] + sorted(TR.s.unique()):
    sub = np.ones(len(TR), bool) if bs == "alle" else (TR.s == bs).to_numpy()
    print(f"\n### Baustein {bs} ({sub.sum()} Trades)")
    for rn, r in RS.items():
        v = np.isfinite(r) & sub
        if v.sum() < 50: continue
        print(zeile(f"MNQ fuehrt {rn} (in Trade-Richtung)", np.sign(np.nan_to_num(r)) == dr, v))
        print(zeile(f"MNQ hinkt {rn}", np.sign(np.nan_to_num(r)) == -dr, v))
