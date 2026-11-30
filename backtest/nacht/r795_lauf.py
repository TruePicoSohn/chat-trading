#!/usr/bin/env python3
# r795: 200 neue Intraday-Strategien (flat zum Sitzungsende) auf MNQ und Micro-Gold - genau nach r795_vorab.json.
# Aufruf: cd backtest/nacht && python3 r795_lauf.py   [--probe  = nur 2 Jahre, Programmtest, kein Ergebnis]
import sys, time, traceback, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from multiprocessing import Pool
import r788_lib as L8
import r795_katalog as KAT
SP = L8.SP; PROBE = "--probe" in sys.argv
KOST = {"MNQ": 1.0, "GOLD": 0.25}
ZEIT = {"MNQ": ((2010, 2017), (2018, 2026)), "GOLD": ((2013, 2019), (2020, 2026))}
FRUEHER = {"O": "ORB (r537/r668)", "E": "ORB-Fehlausbruch", "G": "Luecken (r538)", "V": "VWAP", "S33": "Noise Area (r574)", "S34": "Noise Area (r574)"}
for i in range(1, 11): FRUEHER[f"K{i:02d}"] = "Intraday-Momentum (r574b)"

@numba.njit(cache=True)
def motor(o, h, l, c, day, last, le, se, bE, sE, bL, sL, lx, sx, stL, stS, tpL, tpS, tx, maxtag, hold):
    n = len(c); EI = []; XI = []; DD = []; PI = []; PO = []
    pos = 0; ei = -1; pin = 0.0; sl = np.nan; tp = np.nan; cur = -1; ntag = 0
    for i in range(n):
        if day[i] != cur:
            cur = day[i]; ntag = 0
        if pos != 0 and ei < i:
            px = np.nan
            if pos == 1:
                if (not np.isnan(sl)) and l[i] <= sl: px = o[i] if o[i] <= sl else sl
                elif (not np.isnan(tp)) and h[i] >= tp: px = o[i] if o[i] >= tp else tp
            else:
                if (not np.isnan(sl)) and h[i] >= sl: px = o[i] if o[i] >= sl else sl
                elif (not np.isnan(tp)) and l[i] <= tp: px = o[i] if o[i] <= tp else tp
            if not np.isnan(px):
                EI.append(ei); XI.append(i); DD.append(pos); PI.append(pin); PO.append(px); pos = 0
        if pos != 0:
            ex = last[i] or (ei < i and (tx[i] or (pos == 1 and lx[i]) or (pos == -1 and sx[i]) or (hold > 0 and i - ei >= hold)))
            if ex:
                EI.append(ei); XI.append(i); DD.append(pos); PI.append(pin); PO.append(c[i]); pos = 0
        if pos == 0 and (not last[i]) and ntag < maxtag and (not tx[i]):
            best = 1e18; dr = 0; pr = 0.0
            if (not np.isnan(bE[i])) and h[i] >= bE[i]:
                p_ = o[i] if o[i] > bE[i] else bE[i]; d_ = abs(o[i] - bE[i])
                if d_ < best: best = d_; dr = 1; pr = p_
            if (not np.isnan(sE[i])) and l[i] <= sE[i]:
                p_ = o[i] if o[i] < sE[i] else sE[i]; d_ = abs(o[i] - sE[i])
                if d_ < best: best = d_; dr = -1; pr = p_
            if (not np.isnan(bL[i])) and l[i] <= bL[i]:
                p_ = o[i] if o[i] < bL[i] else bL[i]; d_ = abs(o[i] - bL[i])
                if d_ < best: best = d_; dr = 1; pr = p_
            if (not np.isnan(sL[i])) and h[i] >= sL[i]:
                p_ = o[i] if o[i] > sL[i] else sL[i]; d_ = abs(o[i] - sL[i])
                if d_ < best: best = d_; dr = -1; pr = p_
            if dr == 0:
                if le[i]: dr = 1; pr = c[i]
                elif se[i]: dr = -1; pr = c[i]
            if dr != 0:
                pos = dr; ei = i; pin = pr; ntag += 1
                sl = stL[i] if dr == 1 else stS[i]; tp = tpL[i] if dr == 1 else tpS[i]
                if (dr == 1 and not np.isnan(sl) and sl >= pin) or (dr == -1 and not np.isnan(sl) and sl <= pin): sl = np.nan   # Stop auf falscher Seite -> ohne
                if (dr == 1 and not np.isnan(tp) and tp <= pin) or (dr == -1 and not np.isnan(tp) and tp >= pin): tp = np.nan
    return np.array(EI), np.array(XI), np.array(DD), np.array(PI), np.array(PO)

@numba.njit(cache=True)
def zufallszeit(c, rem, pool, d, hb, kabs, n_sim, seed):
    np.random.seed(seed); out = np.empty(n_sim); m = len(d); P = len(pool)
    for s in range(n_sim):
        tot = 0.0
        for t in range(m):
            for _ in range(200):
                j = pool[np.random.randint(P)]
                if rem[j] >= hb[t]: break
            tot += d[t] * (c[j + hb[t]] / c[j] - 1.0) - kabs / c[j]
        out[s] = tot / m
    return out

def pf(x):
    x = np.asarray(x, float); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else (np.inf if (x > 0).any() else np.nan)

def lauf_markt(markt):
    t0 = time.time(); M = L8.lade(markt); V = M["voll"]
    if PROBE: V = V[V.datum >= "2024-01-01"]
    CTX = {tf: KAT.kontext(V, markt, tf) for tf in ("5", "15")}
    print(f"{markt}: Kontext fertig ({CTX['5'].n} Kerzen 5 Min, {CTX['5'].day.max() + 1} Tage) in {time.time() - t0:.0f} s", flush=True)
    (l0, l1), (p0, p1) = ZEIT[markt]; ka = KOST[markt]; rng = np.random.default_rng(795); rows = []; TR = []
    for X in CTX.values():
        nk = pd.Series(X.k).groupby(X.day).transform("max").values; X.rem = (nk - X.k).astype(np.int64)
    for (sid, name, q, tf, f) in KAT.K:
        X = CTX[tf]
        try:
            sp = f(X); hold = int(sp.pop("hold", 0))
            E, XI, Dd, PI, PO = motor(X.o, X.h, X.l, X.c, X.day.astype(np.int64), X.last, sp["le"], sp["se"], sp["bE"], sp["sE"], sp["bL"], sp["sL"],
                                      sp["lx"], sp["sx"], sp["stL"], sp["stS"], sp["tpL"], sp["tpS"], sp["tx"], int(sp["maxtag"]), hold)
        except Exception as e:
            print(f"FEHLER {markt} {sid}: {type(e).__name__} {e}", flush=True); traceback.print_exc(); continue
        r = dict(id=sid, name=name, quelle=q, tf=tf, markt=markt, frueher=FRUEHER.get(sid, FRUEHER.get(sid[0], "")))
        if len(E) == 0:
            rows.append(r | dict(n_L=0, n_P=0)); continue
        T = pd.DataFrame({"datum": X.datum[E], "ei": E, "xi": XI, "d": Dd, "pin": PI, "pout": PO})
        T["brutto"] = T.d * (T.pout / T.pin - 1); T["kost"] = ka / T.pin; T["netto"] = T.brutto - T.kost
        y = T.datum.dt.year; Lm = (y >= l0) & (y <= l1); Pm = (y >= p0) & (y <= p1)
        Lt, Pt = T[Lm], T[Pm]
        r.update(n_L=len(Lt), pf_L=pf(Lt.netto), n_P=len(Pt), pf_P=pf(Pt.netto), schnitt_P_pkt=(Pt.netto * Pt.pin).mean() if len(Pt) else np.nan,
                 anteil_long=float((T.d > 0).mean()), haltemin=float(((T.xi - T.ei) * int(tf)).mean()), trades_jahr=len(T) / max(1, y.nunique()))
        if len(Lt) >= 30 and len(Pt) >= 30:
            g, k = Pt.brutto.values, Pt.kost.values; ist = Pt.netto.mean(); cnt = 0
            for _ in range(4):
                s = np.where(rng.random((500, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s * g - k).mean(axis=1) >= ist)
            r["p_vz"] = (cnt + 1) / 2001
            yb = X.datum.year; pool = np.nonzero(((yb >= p0) & (yb <= p1)) & (X.rem > 0))[0].astype(np.int64)
            sim = zufallszeit(X.c, X.rem, pool, Pt.d.values.astype(np.float64), (Pt.xi - Pt.ei).values.astype(np.int64), ka, 1000, 795)
            r["p_zeit"] = (np.sum(sim >= ist) + 1) / 1001
            r["p"] = max(r["p_vz"], r["p_zeit"])
        rows.append(r); TR.append(T.assign(id=sid, markt=markt)[["id", "markt", "datum", "d", "pin", "pout", "netto"]])
    print(f"{markt} fertig in {time.time() - t0:.0f} s", flush=True)
    return rows, (pd.concat(TR) if TR else pd.DataFrame())

if __name__ == "__main__":
    with Pool(2) as P: RES = P.map(lauf_markt, ["MNQ", "GOLD"])
    E = pd.DataFrame([r for rr, _ in RES for r in rr]); TRS = pd.concat([t for _, t in RES])
    if PROBE:
        print(E[["id", "markt", "n_L", "n_P", "pf_P"]].describe(include="all").to_string()); print("PROBE fertig - keine Auswertung"); sys.exit(0)
    TRS.to_parquet(SP + "r795_trades.parquet")
    LOG = []
    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    gueltig = E.p.notna() if "p" in E else pd.Series(False, index=E.index)
    pv = E.loc[gueltig, "p"].sort_values(); m = len(pv); grenze = 0.0
    for i, (ix, v) in enumerate(pv.items(), 1):
        if v <= 0.10 * i / m: grenze = v
    E["robust"] = gueltig & (E.pf_L > 1.1) & (E.pf_P > 1.1)
    E["bestanden"] = gueltig & (E.pf_L > 1.2) & (E.pf_P > 1.2) & (E.p <= grenze) & (grenze > 0)
    E.to_csv("r795_ergebnisse.csv", index=False)
    p(f"r795 - 200 neue Intraday-Strategien (flat zum Sitzungsende) x 2 Maerkte. MNQ 09:30-16:00 NY (Kosten 1,0 Pkt), Gold 08:20-16:30 NY (0,25 $/oz).")
    p(f"Gueltige Tests (>= 30 Trades je Zeitraum): {int(gueltig.sum())} von {len(E)} | Benjamini-Hochberg-Grenze (q 0,10): p <= {grenze:.5f}")
    for markt in ("MNQ", "GOLD"):
        e = E[(E.markt == markt) & gueltig]
        p(f"\n=== {markt}: gueltig {len(e)} | PF > 1 im Pruefen {int((e.pf_P > 1).sum())} | robust (PF > 1,1 beide) {int(e.robust.sum())} | BESTANDEN {int(e.bestanden.sum())}")
        for _, r in e.sort_values("pf_P", ascending=False).head(12).iterrows():
            p(f"    {r.id:4s} {r['name'][:66]:66s} L n={r.n_L:5.0f} PF {r.pf_L:.2f} | P n={r.n_P:5.0f} PF {r.pf_P:.2f} p_vz {r.p_vz:.4f} p_zeit {r.p_zeit:.4f}"
              + ("  <- BESTANDEN" if r.bestanden else "") + (f"  [frueher: {r.frueher}]" if r.frueher else ""))
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r795: {len(B_)} von {int(gueltig.sum())} Tests bestanden" + (":" if len(B_) else ""))
    for _, r in B_.iterrows():
        p(f"  {r.markt} {r.id} {r['name']} | Lernen PF {r.pf_L:.2f} (n {r.n_L:.0f}) | Pruefen PF {r.pf_P:.2f} (n {r.n_P:.0f}) p {r.p:.4f} | {r.trades_jahr:.0f} Trades/Jahr, "
          f"{r.haltemin:.0f} Min Haltedauer, {100 * r.anteil_long:.0f} % long" + (f" | Familie frueher: {r.frueher}" if r.frueher else ""))
    open("r795_log.txt", "w").write("\n".join(LOG) + "\n")
