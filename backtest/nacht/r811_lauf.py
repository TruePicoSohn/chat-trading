#!/usr/bin/env python3
# r811: ICT-Optimierung als Walk-Forward auf MNQ (Lucid) und NSXUSD/US100-CFD (FTMO). Vorab r811_vorab.json (Commit 132c5c1).
# Aufruf: cd backtest/nacht && python3 r811_lauf.py
import glob, time, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r788_lib as L8
import r795_katalog as K5
import r801_katalog as KAT                                                    # setzt die Kerzenfunktion (Spalte off)
from r801_lauf import motor, pf

KOST = {"MNQ": 0.0001, "NSXUSD": 0.00012}
FEN = {"AM": (0, 90), "SB": (30, 90), "PM": (240, 330), "TAG": (0, 385)}
RZ = {"X1": 2.0, "X2": 3.0, "X3": 2.0, "X4": np.nan}
NAN = np.nan

def kontexte(markt):
    if markt == "MNQ":
        V = L8.lade("MNQ")["voll"]
    else:
        K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/ftmo-1/histdata_m1/NSXUSD_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
        K["t"] = K.t // 300 * 300; G = K.groupby("t"); V = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last()}).reset_index()
        lt = pd.to_datetime(V.t.values, unit="s", utc=True).tz_convert("America/New_York")
        V["v"] = 1.0; V["mi"] = lt.hour * 60 + lt.minute; V["datum"] = lt.tz_localize(None).normalize()
        V = V[V.datum.dt.weekday < 5].reset_index(drop=True); K5.SITZ["NSXUSD"] = (570, 960)
    V = V.copy(); V["off"] = 0.0
    C = {tf: K5.kontext(V, markt, tf) for tf in ("5", "15")}
    for X in C.values():
        Dc = pd.Series(X.c).groupby(X.day).last(); s20 = Dc.rolling(20).mean()
        X.up = (Dc > s20).shift(1).fillna(False).astype(bool).values[X.day]; X.dn = (Dc < s20).shift(1).fillna(False).astype(bool).values[X.day]
    return C

def setups(X):
    """ICT-Setups: 'M' = Markt-Einstieg (L, S, Stopabstand L, S), 'G' = Limit (Kurs L, Abstand L, Kurs S, Abstand S); F4 je Fenster."""
    o, h, l, c, b, k, te = X.o, X.h, X.l, X.c, X.batr, X.k, X.te
    g = lambda a, n=1: pd.Series(a).groupby(X.day).shift(n).values
    ff = lambda a, lim=None: pd.Series(a).groupby(X.day).ffill(limit=lim).values
    mind = lambda d: np.maximum(d, 0.5 * b)
    h1, h2, l1, l2, c1, o1 = g(h), g(h, 2), g(l), g(l, 2), g(c), g(o)
    psh = (h > h1) & (h > h2) & (h >= g(h, -1)) & (h >= g(h, -2)); psl = (l < l1) & (l < l2) & (l <= g(l, -1)) & (l <= g(l, -2))
    lastSH = ff(g(np.where(psh, h, NAN), 2)); lastSL = ff(g(np.where(psl, l, NAN), 2))    # Pivot 2, erst 2 Kerzen spaeter bekannt
    bullF, bearF = l > h2, h < l2
    S = {}
    for nm, LV, HV in (("F1a", X.pL, X.pH), ("F1b", X.onL, X.onH)):                    # Sweep + MSS
        swL, swH = X.dLr < LV, X.dHr > HV
        kL = pd.Series(np.where(swL, k, NAN)).groupby(X.day).transform("min").values
        kH = pd.Series(np.where(swH, k, NAN)).groupby(X.day).transform("min").values
        L = swL & (k - kL <= 12) & (c > lastSH) & (c1 <= lastSH); Sx = swH & (k - kH <= 12) & (c < lastSL) & (c1 >= lastSL)
        S[nm] = ("M", L, Sx, mind(c - X.dLr), mind(X.dHr - c))
    lo3, hi3 = np.fmin(np.fmin(l, l1), l2), np.fmax(np.fmax(h, h1), h2)
    for nm, gm in (("F2a", 0.0), ("F2b", 0.1)):                                         # IFVG
        bF = bearF & (l2 - h >= gm * b); uF = bullF & (l - h2 >= gm * b)
        top, kt = g(ff(np.where(bF, l2, NAN))), g(ff(np.where(bF, k, NAN)))
        bot, kb = g(ff(np.where(uF, h2, NAN))), g(ff(np.where(uF, k, NAN)))
        S[nm] = ("M", (c > top) & (c1 <= top) & (k - kt <= 24), (c < bot) & (c1 >= bot) & (k - kb <= 24), mind(c - lo3), mind(hi3 - c))
    vorH, vorL = np.where(X.first, o, X.dHp), np.where(X.first, o, X.dLp)
    for nm, LV, HV in (("F3a", X.pL, X.pH), ("F3b", X.onL, X.onH)):                    # Turtle Soup
        S[nm] = ("M", (l < LV) & (c > LV) & (vorL >= LV), (h > HV) & (c < HV) & (vorH <= HV), mind(c - l), mind(h - c))
    for nm, ce in (("F4a", False), ("F4b", True)):                                      # erste FVG im Fenster (Silver-Bullet-Art)
        S[nm] = {}
        for wn, (a0, a1) in FEN.items():
            inw = (te > a0) & (te <= a1); fv = (bullF | bearF) & inw
            first = fv & (pd.Series(fv.astype(int)).groupby(X.day).cumsum().values == 1)
            pL = np.where(first & bullF, (l + h2) / 2 if ce else l, NAN); dL = pL - l2
            pS = np.where(first & bearF, (h + l2) / 2 if ce else h, NAN); dS = h2 - pS
            S[nm][wn] = ("G", ff(g(pL)), mind(ff(g(dL))), ff(g(pS)), mind(ff(g(dS))))
    for nm, dk in (("F5a", 1.0), ("F5b", 1.5)):                                         # Displacement-FVG, Limit an CE, 6 Kerzen
        r1 = h1 - l1; u = bullF & (r1 >= dk * b) & (c1 - o1 >= 0.6 * r1); d = bearF & (r1 >= dk * b) & (o1 - c1 >= 0.6 * r1)
        pL = np.where(u, (l + h2) / 2, NAN); pS = np.where(d, (h + l2) / 2, NAN)
        S[nm] = ("G", ff(g(pL), 5), mind(ff(g(pL - l2), 5)), ff(g(pS), 5), mind(ff(g(h2 - pS), 5)))
    jd = np.sign(K5.wert_bei(X, c, 30) - X.dO)                                          # Judas Swing
    S["F8"] = ("M", (te > 30) & (jd < 0) & (c > X.dO) & (c1 <= X.dO), (te > 30) & (jd > 0) & (c < X.dO) & (c1 >= X.dO), mind(c - X.dLr), mind(X.dHr - c))
    return S

def baue(X, F, wn, modus, ex, bias):
    """-> (spec, Stopabstand long je Kerze, Stopabstand short je Kerze)."""
    a0, a1 = FEN[wn]; inw = (X.te > a0) & (X.te <= a1); c, b, R = X.c, X.batr, RZ[ex]
    okL = {"OHNE": np.ones(X.n, bool), "TREND": X.up, "GEGENTREND": X.dn}[bias]; okS = {"OHNE": np.ones(X.n, bool), "TREND": X.dn, "GEGENTREND": X.up}[bias]
    if F[0] == "M":
        _, L, S, dL, dS = F
        L, S = K5.einmal_tag(X, L & inw), K5.einmal_tag(X, S & inw)
        if modus == "GEGEN": L, S, dL, dS = S, L, dS, dL                               # Stop gleich weit, gespiegelt
        if ex == "X3": dL = dS = b
        L, S = L & okL, S & okS
        return K5.spec(X, le=L, se=S, stL=c - dL, stS=c + dS, tpL=c + R * dL, tpS=c - R * dS), dL, dS
    _, pL, dL, pS, dS = F
    pL, pS = np.where(inw, pL, NAN), np.where(inw, pS, NAN)
    if ex == "X3": dL = dS = b
    if modus == "MIT":
        pL, pS = np.where(okL, pL, NAN), np.where(okS, pS, NAN)
        return K5.spec(X, bL=pL, sL=pS, stL=pL - dL, stS=pS + dS, tpL=pL + R * dL, tpS=pS - R * dS), dL, dS
    lp, sp = np.where(okL, pS, NAN), np.where(okS, pL, NAN)                             # GEGEN: Stop-Order am selben Kurs
    return K5.spec(X, bE=lp, sE=sp, stL=lp - dS, stS=sp + dL, tpL=lp + R * dS, tpS=sp - R * dL), dS, dL

def bootstrap_p(x, n_sim=20000, blk=10, seed=811):
    rng = np.random.default_rng(seed); x = np.asarray(x, float); D = len(x); z = np.r_[x - x.mean(), (x - x.mean())[:blk]]
    cs = np.r_[0, np.cumsum(z)]; nb = -(-D // blk); cnt = 0
    for _ in range(n_sim // 1000):
        s = rng.integers(0, D, size=(1000, nb)); cnt += np.sum((cs[s + blk] - cs[s]).sum(1) / (nb * blk) >= x.mean())
    return (cnt + 1) / (n_sim + 1)

def lauf(markt):
    t0 = time.time(); C = kontexte(markt); kst = KOST[markt]; V = []; LOG = []
    def p(*a): s = " ".join(str(x) for x in a); LOG.append(s); print(f"[{markt}] {s}", flush=True)
    X5 = C["5"]; tage = pd.DatetimeIndex(pd.Series(X5.datum).groupby(X5.day).first().values); tj = tage.year.values
    for tf, X in C.items():
        SU = setups(X); tagnr = np.searchsorted(tage.values, pd.Series(X.datum).groupby(X.day).first().values)[X.day]   # gemeinsamer Tageskalender (5 Min)
        for nm, FF in SU.items():
            for wn in FEN:
                F = FF[wn] if isinstance(FF, dict) else FF
                for modus in ("MIT", "GEGEN"):
                    for ex in RZ:
                        for bias in ("OHNE", "TREND", "GEGENTREND"):
                            sp, dLs, dSs = baue(X, F, wn, modus, ex, bias)
                            E, XI, Dd, PI, PO = motor(X.o, X.h, X.l, X.c, X.day.astype(np.int64), X.last, sp["le"], sp["se"], sp["bE"], sp["sE"], sp["bL"], sp["sL"],
                                                      sp["lx"], sp["sx"], sp["stL"], sp["stS"], sp["tpL"], sp["tpS"], sp["tx"], 1 if nm.startswith("F4") else 99, 0)
                            vid = f"{nm}|{tf}|{wn}|{modus}|{ex}|{bias}"
                            if len(E) == 0: V.append((vid, np.zeros(0, int), np.zeros(0))); continue
                            dist = np.where(Dd == 1, np.asarray(dLs * np.ones(X.n))[E], np.asarray(dSs * np.ones(X.n))[E])
                            r = (Dd * (PO - PI) - kst * PI) / dist; ok = np.isfinite(r) & (dist > 0)
                            V.append((vid, tagnr[E][ok], r[ok]))
        p(f"tf {tf}: {len(V)} Varianten fertig ({time.time() - t0:.0f} s)")
    jahre = np.arange(tj.min(), tj.max() + 1); J = len(jahre); nv = len(V)
    N, Sm, S2 = np.zeros((nv, J)), np.zeros((nv, J)), np.zeros((nv, J))
    for i, (_, d, r) in enumerate(V):
        jj = tj[d] - jahre[0]; N[i] = np.bincount(jj, minlength=J); Sm[i] = np.bincount(jj, r, J); S2[i] = np.bincount(jj, r * r, J)
    def tw(m):                                                                          # t-Wert ueber Jahresmaske
        n, s, s2 = N[:, m].sum(1), Sm[:, m].sum(1), S2[:, m].sum(1)
        with np.errstate(all="ignore"):
            mu = s / n; sd = np.sqrt(np.maximum(s2 / n - mu * mu, 0) * n / np.maximum(n - 1, 1)); t = mu / sd * np.sqrt(n)
        return np.where((n >= 40) & np.isfinite(t), t, -np.inf), n, mu
    test = jahre[jahre >= (jahre[0] + 1 if tage[0].month > 6 else jahre[0]) + 4]                    # erstes volles Jahr + 4 Lernjahre
    def wf(top, fenster=4):
        tag = np.zeros(len(tage)); trs = []; wahl = []
        for Y in test:
            m = (jahre >= Y - fenster) & (jahre <= Y - 1); t, _, _ = tw(m); pick = np.argsort(-t)[:top]
            for i in pick:
                d, r = V[i][1], V[i][2]; s = tj[d] == Y; np.add.at(tag, d[s], r[s] / top); trs.append(r[s] / top); wahl.append((Y, V[i][0], t[i]))
        tm = np.isin(tj, test); return tag[tm], np.concatenate(trs), wahl, tj[tm]
    def bericht(name, tag, trs, jt):
        js = pd.Series(tag).groupby(jt).sum(); sh = tag.mean() / tag.std() * np.sqrt(252) if tag.std() > 0 else 0
        p(f"{name}: {len(trs)} Trades | PF {pf(trs):.2f} | Schnitt {trs.mean():+.3f} R | Sharpe {sh:.2f} | Summe {tag.sum():+.1f} R | Jahre positiv {int((js > 0).sum())}/{len(js)}")
        p("   je Jahr R: " + " ".join(f"{y}:{v:+.1f}" for y, v in js.items())); return js, sh
    p(f"\n{markt}: {nv} Varianten, Tage {tage[0]:%Y-%m-%d}..{tage[-1]:%Y-%m-%d}, Walk-Forward-Testjahre {test[0]}-{test[-1]}")
    tag5, trs5, wahl5, jt = wf(5); js5, sh5 = bericht("HAUPT  Top-5 Walk-Forward (4 Jahre)", tag5, trs5, jt)
    pb = bootstrap_p(tag5); spaet = js5[js5.index >= 2023].sum()
    p(f"   Block-Bootstrap p = {pb:.4f} | Summe 2023-26 {spaet:+.1f} R")
    ok = (pb <= 0.025) & (pf(trs5) >= 1.10) & ((js5 > 0).mean() >= 0.6) & (spaet > 0)
    tag1, trs1, wahl1, _ = wf(1); bericht("neben  Top-1 Walk-Forward", tag1, trs1, jt)
    tagE, trsE, _, _ = wf(5, 99); bericht("neben  Top-5 mit wachsendem Fenster", tagE, trsE, jt)
    half = jahre[0] + (J // 2); tL, _, _ = tw(jahre < half); tP, nP, muP = tw(jahre >= half); i = int(np.argmax(tL))
    p(f"klassisch Lernen bis {half - 1} -> Pruefen ab {half}: bester {V[i][0]} t_L {tL[i]:.2f} -> Pruefen n {nP[i]:.0f}, Schnitt {muP[i]:+.3f} R, t {tP[i]:.2f}")
    tA, nA, muA = tw(np.ones(J, bool)); i = int(np.argmax(tA)); rA = V[i][2]
    p(f"In-Sample-Bester ueber alles (Selbstbetrug-Messlatte): {V[i][0]} n {nA[i]:.0f} PF {pf(rA):.2f} Schnitt {muA[i]:+.3f} R t {tA[i]:.2f}")
    p(f"Varianten mit t > 3 ueber alles: {int((tA > 3).sum())} von {nv} (unter Zufall erwartet ~{nv * 0.00135:.1f})")
    fam = pd.Series([w[1].split("|")[0] for w in wahl5]).value_counts(); p("gewaehlte Setups (Top-5, alle Jahre): " + ", ".join(f"{a} {b}" for a, b in fam.items()))
    mod = pd.Series([w[1].split("|")[3] for w in wahl5]).value_counts(); p("Modus der Wahl: " + ", ".join(f"{a} {b}" for a, b in mod.items()))
    p(f"=== {markt}: {'BESTANDEN' if ok else 'NICHT BESTANDEN'}")
    return dict(markt=markt, log=LOG, ok=bool(ok), wahl=wahl5, tag=tag5, jt=jt)

if __name__ == "__main__":
    with Pool(2) as P: R = P.map(lauf, ["MNQ", "NSXUSD"])
    LOG = [f"r811 - ICT-Optimierung Walk-Forward | Vorab nacht/r811_vorab.json (Commit 132c5c1)"]
    for r in R: LOG += [""] + r["log"]
    pd.DataFrame([(r["markt"],) + w for r in R for w in r["wahl"]], columns=["markt", "jahr", "variante", "t_lern"]).to_csv("r811_wahl.csv", index=False)
    LOG.append("\nERGEBNIS r811: " + ", ".join(f"{r['markt']} {'BESTANDEN' if r['ok'] else 'nicht bestanden'}" for r in R))
    open("r811_log.txt", "w").write("\n".join(LOG) + "\n"); print(LOG[-1])
