# Runde 240: FEHLER-CHECK + EXAKTER NEUTEST MNQ. Alle Bausteine mit echten Ein-/Ausstiegszeiten auf EINEM Konto (Netting: Gegensignal ausgelassen,
# gleiche Richtung aufstocken), echter News-Kalender (kalender.py), Tages-Tief = echter schlechtester Zwischenstand. Vergleich mit der frueheren Naeherung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
src = open("nacht/r229.py").read(); exec(src.split("lern_st = [")[0])          # G, TAGE, pfad, trades, gen_B/M/I, geschaeft, PAR, ADD (Naeherungen)
import kalender
NW = {t for t in TAGE if t in kalender.NEWS}
def pfad_trail(dt, i, dr, dist, ende=970):
    """Trail 1R/1R (Bibliothek): Stop dist; ab +1R Stop 1R hinter dem Bestkurs."""
    mi, o, h, l, c, _ = G[dt]; e = o[i] + dr * T; sl = e - dr * dist; best = e; akt = False; worst = 0.0
    for j in range(i, len(mi)):
        if mi[j] >= ende: x = o[j] - dr * T; return (x - e) * dr * PV - FEE, min(worst, 0), mi[j]
        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): x = (min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T; return (x - e) * dr * PV - FEE, min(worst, (x - e) * dr * PV - FEE), mi[j]
        ex = h[j] if dr == 1 else l[j]; worst = min(worst, ((l[j] if dr == 1 else h[j]) - e) * dr * PV - FEE)
        if not akt and (ex - e) * dr >= dist: akt = True
        if akt:
            best = max(best, ex) if dr == 1 else min(best, ex); ns = best - dr * dist
            if (ns - sl) * dr > 0: sl = ns
    return (c[-1] - dr * T - e) * dr * PV - FEE, worst, mi[-1]
# Bibliotheks-Bausteine W, N3, R mit echten Zeiten (erstes Signal je Tag/Sitzung)
S147, F147, B147 = pd.read_pickle("nacht/r147_MNQ.pkl")
T7 = pd.read_parquet("nacht/r207_trades.parquet", columns=["einstieg", "j", "dr", "stop", "sitzung", "tag", "B:Volatil (ATR>Median)", "B:ruhiger Vortag", "R:15m-EMA20"])
def lib(name, ein, sitz, filt, art, richtung):
    X = T7[(T7.einstieg == ein) & (T7.sitzung == sitz)]; X = X[X[filt].astype(bool)].sort_values("j").groupby("tag").head(1); out = []
    ny = pd.to_datetime(B147["t"][X.j.to_numpy()] + 60, unit="s", utc=True).tz_convert("America/New_York")
    for (r, m, dt) in zip(X.itertuples(), (ny.hour * 60 + ny.minute).to_numpy(), ny.strftime("%Y-%m-%d")):
        if dt not in G: continue
        mi = G[dt][0]; w = np.flatnonzero(mi >= m)
        if not len(w): continue
        dr = int(r.dr) * (1 if richtung == "mit" else -1)
        if art == "trail": u, wst, ax = pfad_trail(dt, int(w[0]), dr, float(r.stop))
        else: u, wst, ax = pfad(dt, int(w[0]), dr, float(r.stop), 1, 0, 0, ziel_R=0.0, ende=970); wst = -(-wst) if False else wst
        out.append((name, dt, int(mi[w[0]]), int(ax), dr, u, -min(wst, 0)))
    return out
EXA = {"W": lib("W", "Kerze Three White Soldiers / Black Crows 1m", "Vorboerse", "R:15m-EMA20", "zeit", "gegen"),
       "N3": lib("N3", "Kerze Three White Soldiers / Black Crows 3m", "NY-Nachmittag", "B:ruhiger Vortag", "trail", "mit"),
       "R": lib("R", "ROC 10 mit EMA50-Trend 15m", "London", "B:Volatil (ATR>Median)", "trail", "mit")}
for k, v in EXA.items():
    a = np.array([x[5] for x in v]); print(f"{k}: exakt nachgerechnet N {len(a)} PF {a[a > 0].sum() / -a[a < 0].sum():.2f} Summe {a.sum():+,.0f} $", flush=True)
def konto_ex(rows):
    TR = pd.DataFrame(rows, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"])
    p = dict.fromkeys(TAGE, 0.0); t = dict.fromkeys(TAGE, 0.0); skip = 0
    for dt, g in TR.groupby("dt"):
        if dt not in p: continue
        offen = []
        for r in g.itertuples():
            offen = [o_ for o_ in offen if o_[1] > r.ein]
            if any(o_[0] != r.dr for o_ in offen): skip += 1; continue
            offen.append((r.dr, r.aus)); p[dt] += r.usd; t[dt] -= r.mae
    return np.array([p[x] for x in TAGE]), np.array([t[x] for x in TAGE]), skip
def baue(plan, news_cb=True):
    rows = []
    for s, q in plan.items():
        if s in ("P", "L"): rr = trades(s, SP if s == "P" else SL, q[0], q[1], q[2], s)
        elif s == "C": rr = trades("C", SC, q, 0, 0, "C")
        elif s == "B": rr = gen_B(q)
        elif s == "I": rr = gen_I(q)
        elif s == "M": rr = gen_M(q)
        else: rr = [(a, b, c_, d_, e_, f * q, g_ * q) for (a, b, c_, d_, e_, f, g_) in EXA[s]]
        if news_cb and s in ("B", "C"): rr = [x for x in rr if x[1] not in NW]
        rows += rr
    return konto_ex(rows)
TA = np.array(TAGE); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2))
lern_st = [i for i in range(0, len(TAGE), 3) if TAGE[i] <= "2024-09-30"]; test_st = [i for i in range(0, len(TAGE), 3) if "2024-10-01" <= TAGE[i] <= "2026-03-31"]
def bew(p, t, st, P_):
    X = np.array([geschaeft(p, t, p, t, s, 250, P_) for s in st]); tt = X[:, 1]; return X[:, 0].mean(), np.median(tt), (tt <= 60).mean()
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
PL = {"Kombi L2 P2 C1": dict(L=(2, 0, 0), P=(2, 0, 0), C=1),
      "Kombi + B1": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1),
      "Kombi + I1": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, I=1),
      "Sitzungsplan EXAKT (L2 P2 C1 B1 R1 W1 N3 1)": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, R=1, W=1, N3=1),
      "Sitzungsplan ohne R": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1),
      "Sitzungsplan ohne R + I1": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1)}
P_ = PAR["50K"]; print()
for nm, pl in PL.items():
    for nc in (False, True):
        p, t, skip = baue(pl, nc); nl, ml, pl_ = bew(p, t, lern_st, P_); nt, mt, pt = bew(p, t, test_st, P_)
        eq = np.cumsum(p)
        print(f"{nm:44s} News-Regel {'an ' if nc else 'aus'} | PF {pf(p[p != 0]):.2f} 5J {p.sum():+8,.0f} $ MaxDD {(eq - np.maximum.accumulate(eq)).min():7,.0f} | Jahre PF " +
              " ".join(f"{y}:{pf(p[(TA >= y) & (TA < str(int(y) + 1))][p[(TA >= y) & (TA < str(int(y) + 1))] != 0]):.2f}" for y in ("2022", "2023", "2024", "2025", "2026")) +
              f" | ausgelassen {skip} | Lernen: {ml:.0f} T / <=60T {pl_:.0%} / {nl:,.0f} $ | TEST: {mt:.0f} T / <=60T {pt:.0%} / {nt:,.0f} $", flush=True)
