# Runde 275: "Mehr Hebel in Impulsphasen" - mit SL/TP wie im Plan, aber groessere Position, wenn vor dem Einstieg ein starker Impuls war.
# Fuer JEDEN Trade des MNQ-Sitzungsplans (r240, exakt): Impuls-Kontext vor dem Einstieg (5/15/30 Min): starke 1m-Kerze (Koerper >= 2 x ATR14) IN Trade-Richtung,
# GEGEN die Trade-Richtung oder keine. Vergleich Ergebnis je Trade (Lernen/Pruefen/Test). Dann Lucid 50K: Groesse x2/x3 bei Impuls vs. gleichmaessig groesser (gleiches Risiko).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
exec(open("nacht/r251.py").read().split("starts = [")[0])            # r240-Maschine, konto12, TAGE, MON
d = markt.lade("MNQ").reset_index(drop=True); O1, H1, L1, C1 = (d[x].to_numpy(np.float64) for x in "ohlc")
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); key = (ny.dt.strftime("%Y-%m-%d") + " " + (ny.dt.hour * 60 + ny.dt.minute).astype(str)).to_numpy()
POS = {k: i for i, k in enumerate(key)}
tr = np.maximum(H1 - L1, np.abs(H1 - np.r_[C1[0], C1[:-1]])); ATR = pd.Series(tr).rolling(14).mean().shift(1).to_numpy(); IMP = (C1 - O1) / ATR
BASIS = dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1)
rows = []
for s_, q in BASIS.items():
    if s_ in ("P", "L"): rr = trades(s_, SP if s_ == "P" else SL, q[0], q[1], q[2], s_)
    elif s_ == "C": rr = trades("C", SC, q, 0, 0, "C")
    elif s_ == "B": rr = gen_B(q)
    elif s_ == "I": rr = gen_I(q)
    else: rr = [(a, b, c_, d_, e_, f * q, g_ * q) for (a, b, c_, d_, e_, f, g_) in EXA[s_]]
    if s_ in ("B", "C"): rr = [x for x in rr if x[1] not in NW]
    rows += [(s_,) + tuple(x[1:]) for x in rr]
TR = pd.DataFrame(rows, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"])
for fen in (5, 15, 30):
    ctx = []
    for r in TR.itertuples():
        i = POS.get(f"{r.dt} {int(r.ein)}")
        if i is None or i < fen: ctx.append("?"); continue
        w = IMP[i - fen:i] * r.dr
        ctx.append("Impuls mit" if np.nanmax(w) >= 2 else ("Impuls gegen" if np.nanmin(w) <= -2 else "ruhig"))
    TR[f"k{fen}"] = ctx
TR["per"] = np.where(TR.dt < "2024-01-01", "Lernen 21-23", np.where(TR.dt < "2026-01-01", "Pruefen 24-25", "Test 2026"))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"{len(TR)} Plan-Trades\n")
for fen in (5, 15, 30):
    g = TR[TR[f"k{fen}"] != "?"].groupby([f"k{fen}", "per"]).usd.agg(["count", "mean", lambda v: pf(v.to_numpy())]).round(2); g.columns = ["N", "Mittel $", "PF"]
    print(f"=== Kontext {fen} Min vor dem Einstieg"); print(g.unstack("per").to_string()); print()
# Lucid: Faktor bei "Impuls mit" (15 Min) vs. gleichmaessig groesser mit gleichem mittleren Einsatz
starts = [i for i in range(0, len(TAGE), 5) if TAGE[i] <= "2025-09-30"]
def lauf(gew):
    T2 = TR.copy(); T2["usd"] = T2.usd * gew; T2["mae"] = T2.mae * gew
    p, t, _ = konto_ex([(r.s, r.dt, r.ein, r.aus, r.dr, r.usd, r.mae) for r in T2.itertuples()])
    M = []; NET = []; BL = []
    for s in starts:
        aus, pl, geb = konto12(p, t, s); M.append(len({MON[i] for i, _ in aus})); NET.append(sum(b for _, b in aus) - geb); BL.append(pl)
    w = np.array(TAGE) >= "2026-01-01"
    return np.median(M), np.mean(BL), np.median(NET), np.percentile(NET, 5), pf(p[p != 0]), p[w].sum()
imp = (TR.k15 == "Impuls mit").to_numpy(); anteil = imp.mean()
print(f"Anteil Trades mit Impuls (15 Min, in Richtung): {anteil:.0%}")
print("Aufstellung | Auszahlungsmonate | geplatzt/Jahr | Netto/Jahr Median (5 % schlechteste) | PF | 2026")
for nm, gew in (("normal (x1)", np.ones(len(TR))), ("Impuls x2", np.where(imp, 2.0, 1.0)), ("Impuls x3", np.where(imp, 3.0, 1.0)),
                ("gleichmaessig wie Impuls x2", np.full(len(TR), 1 + anteil)), ("gleichmaessig wie Impuls x3", np.full(len(TR), 1 + 2 * anteil)),
                ("ruhig x2 (Gegenprobe)", np.where(TR.k15.to_numpy() == "ruhig", 2.0, 1.0))):
    m, b, n, n5, p_, t26 = lauf(gew)
    print(f"  {nm:30s} | {m:3.0f} | {b:4.1f} | {n:8,.0f} $ ({n5:8,.0f} $) | {p_:.2f} | {t26:+,.0f} $")
