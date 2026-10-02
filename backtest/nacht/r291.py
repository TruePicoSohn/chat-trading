# Runde 291: ORDERFLOW (wie ATAS: Delta, CVD, Absorption, Imbalance) auf MNQ-Ticks 09/2025-09/2026 (277 Tage; 09:14-12:00, ab 01/2026 bis 16:15).
# Ausstieg immer auf den vollstaendigen 1m-Kerzen (markt.lade). Kosten 2,48 $ + 1 Tick je Seite. Haelften: H1 09/2025-02/2026 | H2 03-09/2026.
# A) Baustein P (ORB 09:15-09:30, erster 5m-Schluss ausserhalb, 2 Kt., Stop 30, flat 16:00) mit Orderflow-Filtern:
#    Delta der Ausbruchs-5m-Kerze mit/gegen Richtung | CVD seit 09:30 mit/gegen | Absorption (Volumen >= 2x Median, Delta gegen Richtung).
# B) Delta-Extrem-Kerze 1m (|Delta|/Vol >= 0,4/0,6, Vol >= 2/3x Schnitt 20) -> naechste Minute mit/gegen, Stop 20 Pkt, Ziel 2R, max 30 Min. 09:35-11:55.
# C) CVD-Divergenz: neues 30-Min-Hoch (Tief), CVD am neuen Extrem unter (ueber) dem CVD am alten Extrem -> Fade; Kontrolle mit. Stop 20, Ziel 2R, 30 Min.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
TICK, PV, K = 0.25, 2.0, 2.48
F = pd.read_parquet("daten/mnq_1m_delta.parquet").sort_values("t").reset_index(drop=True)
F["d"] = F.buy - F.sell; ny = pd.to_datetime(F.t, unit="s", utc=True).dt.tz_convert("America/New_York"); F["nm"] = ny.dt.hour * 60 + ny.dt.minute
d = markt.lade("MNQ").reset_index(drop=True); T = d.t.to_numpy(); O, H, L, C = (d[x].to_numpy() for x in "ohlc"); TAG = d.tag.to_numpy()
nyd = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (nyd.hour * 60 + nyd.minute).to_numpy(); POS = {t: i for i, t in enumerate(T)}
rng = np.random.default_rng(1)
def sim(i, dd, stop, ziel, maxmin, q=1):
    px = O[i] + dd * TICK; st = px - dd * stop; tp = px + dd * ziel if ziel else np.nan; k = i
    while True:
        if (dd == 1 and L[k] <= st) or (dd == -1 and H[k] >= st): aus = (st if k == i else (min(O[k], st) if dd == 1 else max(O[k], st))) - dd * TICK; break
        if tp == tp and k > i and ((dd == 1 and H[k] >= tp + TICK) or (dd == -1 and L[k] <= tp - TICK)): aus = tp; break
        if k + 1 >= len(C) or TAG[k + 1] != TAG[i] or NM[k + 1] >= 960 or (maxmin and k - i + 1 >= maxmin): aus = C[k] - dd * TICK; break
        k += 1
    return q * (dd * (aus - px) * PV - K)
pf = lambda v: np.sum(v[v > 0]) / max(-np.sum(v[v < 0]), 1e-9)
def zeile(name, X):
    X = pd.DataFrame(X, columns=["dt", "usd"]); h1 = X.dt < "2026-03"; v = X.usd.to_numpy()
    return f"  {name:38s} N {len(X):4d} | PF H1 {pf(v[h1.to_numpy()]):5.2f} | PF H2 {pf(v[~h1.to_numpy()]):5.2f} | Summe {v.sum():+8,.0f} $"
# ---------------- A
print("A) Baustein P mit Orderflow-Filtern (2 Kontrakte)")
G = []
for dt, g in F.groupby("dt"):
    g = g.set_index("nm"); box = g.loc[555:569]
    if len(box) < 12: continue
    bh, bl = box.h.max(), box.l.min(); vmed = None
    r = g.loc[570:]; r5 = r.assign(k=(r.index - 570) // 5).groupby("k").agg(c=("c", "last"), v=("v", "sum"), d=("d", "sum"), ende=("t", "last"))
    cvd = r.d.cumsum()
    v5 = g.assign(k=g.index // 5).groupby("k").v.sum()
    for k, b in r5.iterrows():
        dd = 1 if b.c > bh else -1 if b.c < bl else 0
        if dd == 0: continue
        i = POS.get(int(b.ende) + 60)
        if i is None: break
        G.append(dict(dt=dt, dd=dd, usd=sim(i, dd, 30, 0, 0, 2), dmit=np.sign(b.d) == dd, cvdmit=np.sign(cvd.loc[:570 + 5 * k + 4].iloc[-1]) == dd,
                      absorb=(b.v >= 2 * v5.median()) and np.sign(b.d) == -dd)); break
G = pd.DataFrame(G)
for nm, m in (("alle P-Trades", G.usd == G.usd), ("Delta der Kerze MIT Richtung", G.dmit), ("Delta der Kerze GEGEN Richtung", ~G.dmit),
              ("CVD seit 09:30 MIT", G.cvdmit), ("CVD seit 09:30 GEGEN", ~G.cvdmit), ("Absorption (gr. Vol., Delta gegen)", G.absorb), ("ohne Absorption", ~G.absorb)):
    print(zeile(nm, G[m][["dt", "usd"]].values))
# ---------------- B
print("\nB) Delta-Extrem-Kerze 1m -> naechste Minute (Stop 20, Ziel 2R, max 30 Min)")
F["vavg"] = F.groupby("dt").v.transform(lambda s: s.shift(1).rolling(20, min_periods=10).mean()); F["imb"] = F.d / F.v.clip(lower=1)
rowsB = []
for thr, vm in itertools.product((0.4, 0.6), (2, 3)):
    sig = F[(F.nm >= 575) & (F.nm < 715) & (F.imb.abs() >= thr) & (F.v >= vm * F.vavg)]
    for mod in ("mit", "gegen", "Muenze"):
        X = []; frei = 0
        for r in sig.itertuples():
            i = POS.get(int(r.t) + 60)
            if i is None or i < frei: continue
            dd = int(np.sign(r.d)) * (1 if mod == "mit" else -1 if mod == "gegen" else rng.choice([-1, 1]))
            X.append((r.dt, sim(i, dd, 20, 40, 30))); frei = i + 30
        print(zeile(f"|D/V|>={thr} Vol>={vm}x {mod}", X))
# ---------------- C
print("\nC) CVD-Divergenz an neuem 30-Min-Extrem (09:45-11:55)")
for mod in ("Fade (Divergenz)", "mit (Ausbruch)", "Muenze"):
    X = []
    for dt, g in F.groupby("dt"):
        g = g[(g.nm >= 570) & (g.nm < 720)].reset_index(drop=True)
        if len(g) < 60: continue
        cvd = g.d.cumsum().to_numpy(); hi = g.h.to_numpy(); lo = g.l.to_numpy(); frei = 0
        for j in range(30, len(g)):
            if g.nm[j] < 585 or j < frei: continue
            w = slice(j - 30, j)
            if hi[j] > hi[w].max():
                jp = j - 30 + int(np.argmax(hi[w]))
                if cvd[j] < cvd[jp]: dd = -1
                else: continue
            elif lo[j] < lo[w].min():
                jp = j - 30 + int(np.argmin(lo[w]))
                if cvd[j] > cvd[jp]: dd = 1
                else: continue
            else: continue
            i = POS.get(int(g.t[j]) + 60)
            if i is None: continue
            f = 1 if mod.startswith("Fade") else -1 if mod.startswith("mit") else rng.choice([-1, 1])
            X.append((dt, sim(i, dd * f, 20, 40, 30))); frei = j + 30
    print(zeile(mod, X))
