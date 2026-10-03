# Runde 314b: Pruefung "Brooks Ausbruch-Ruecklauf" (MNQ): Eroeffnungsspanne aus n Kerzen, Schluss ausserhalb, erster Ruecklauf-Kerze (tieferes Hoch+Tief) bleibt ausserhalb
# der Spanne -> Stop-Einstieg ueber/unter der Ruecklaufkerze. Nachbarn: Kerzen 5/10/15/20/30 Min x Spannenlaenge (Minuten 30/60/90/120) x Halten 30/60/120/16:00, Kosten x2,
# je Jahr, Muenz-p, Korrelation mit dem Sitzungsplan, Plan + Baustein (Sharpe).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
X = matrizen("MNQ"); O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; rng = np.random.default_rng(14)
@numba.njit
def br(bO, bH, bL, bC, n):
    nb = len(bC)
    if nb <= n + 1: return -1, 0
    oh = bH[:n].max(); ol = bL[:n].min(); bu = False; bd = False
    for t in range(n, nb - 1):
        if bC[t] > oh: bu = True
        if bC[t] < ol: bd = True
        if t > n:
            if bu and not bd and bL[t] > oh and bL[t] < bL[t - 1] and bH[t] < bH[t - 1]: return t, 1
            if bd and not bu and bH[t] < ol and bH[t] > bH[t - 1] and bL[t] > bL[t - 1]: return t, -1
    return -1, 0
def signal(k, spanne):
    n = spanne // k; nb = (e - 30 - r0) // k; idx = r0 + np.arange(nb) * k; st = np.arange(0, nb * k, k)
    bO = O[:, idx]; bC = C[:, idx + k - 1]; bH = np.maximum.reduceat(H[:, r0:r0 + nb * k], st, axis=1); bL = np.minimum.reduceat(L[:, r0:r0 + nb * k], st, axis=1)
    sg = np.full(S, -1); d = np.zeros(S, int)
    for s in range(S): sg[s], d[s] = br(bO[s], bH[s], bL[s], bC[s], n)
    has = sg >= 0; nxt0 = r0 + (np.maximum(sg, 0) + 1) * k; sh = bH[np.arange(S), np.maximum(sg, 0)]; sl = bL[np.arange(S), np.maximum(sg, 0)]
    trig = np.where((d > 0)[:, None], H > sh[:, None], L < sl[:, None]) & (j >= nxt0[:, None]) & (j < (nxt0 + k)[:, None])
    ein = np.where(has & trig.any(1), trig.argmax(1), -1); return ein.astype(np.int64), np.where(ein >= 0, d, 0).astype(np.int64)
def lauf_(en, dr, hold, kost=1.74):
    r = sim(X["PH"], X["PL"], X["P"], en, dr, e, hold, np.zeros(S), np.zeros(S), kost); ok = ~np.isnan(r); return r, ok
print("Kerze | Spanne | Halten | N | PF Lernen/Pruefen/2026 | Summe $")
erg = {}
for k in (5, 10, 15, 20, 30):
    for sp in (30, 60, 90, 120):
        if sp % k or sp // k < 2: continue
        en, dr = signal(k, sp)
        for hold in (30, 60, 120, 0):
            r, ok = lauf_(en, dr, hold); q = [pf(r[ok & (X["per"] == p)]) for p in range(3)]; erg[(k, sp, hold)] = (r, en, dr)
            print(f"{k:3d}m | {sp:3d} | {hold if hold else '16:00':>5} | {ok.sum():4d} | {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} | {np.nansum(r) * 2:+8,.0f}", flush=True)
r, en, dr = erg[(15, 90, 60)]
r2, ok2 = lauf_(en, dr, 60, 3.48); print(f"\n15m/90/60 Min doppelte Kosten: {pf(r2[ok2 & (X['per'] == 0)]):.2f}/{pf(r2[ok2 & (X['per'] == 1)]):.2f}/{pf(r2[ok2 & (X['per'] == 2)]):.2f}")
ok = ~np.isnan(r); g = pf(r[ok]); z = []
for _ in range(500):
    d2 = np.where(dr != 0, rng.choice(np.array([-1, 1]), S), 0); rr, oo = lauf_(en, d2, 60); z.append(pf(rr[oo]))
print(f"Muenze: p = {np.mean(np.array(z) >= g):.3f} (PF gesamt {g:.2f}, Muenze 95 % {np.quantile(z, 0.95):.2f}) | je Jahr: " + " ".join(f"{y}:{np.nansum(r[ok & (X['jahr'] == y)]) * 2:+,.0f}" for y in range(2021, 2027)))
print(f"long {pf(r[ok & (dr > 0)]):.2f} ({(ok & (dr > 0)).sum()}) | short {pf(r[ok & (dr < 0)]):.2f} ({(ok & (dr < 0)).sum()})")
datum = X["datum"].strftime("%Y-%m-%d")
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = TR.dt.astype(str); plan = TR.groupby("dt").usd.sum()
neu = pd.Series(np.nan_to_num(r) * 2.0, index=datum); dd = pd.concat([plan.rename("plan"), neu.rename("neu")], axis=1).fillna(0); dd = dd[dd.index >= "2021-10-01"]
print(f"Korrelation mit Plan (Tage): {dd.corr().iloc[0, 1]:.2f}")
for nm, s in (("Plan", dd.plan), ("neu", dd.neu), ("Plan + neu", dd.plan + dd.neu), ("Plan + 2 x neu", dd.plan + 2 * dd.neu)):
    eq = s.cumsum(); print(f"  {nm:15s} Sharpe {s.mean() / s.std() * np.sqrt(252):.2f}  max. Rueckgang {(eq - eq.cummax()).min():+,.0f} $  Summe {s.sum():+,.0f} $")
