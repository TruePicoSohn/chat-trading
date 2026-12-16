# r978: ORB 15 Min (Ausbruch per 1-Min-Schluss) + Big-Trade-Filter (Aggressor-Order > P99) + Umkehr bei Absorption.
# Vorab nacht/r978_vorab.json (Commit 70929e1). Daten: /home/user/btc (Datenrepo TruePicoSohn/BTC).
# Aufruf: cd backtest && python3 nacht/r978_bigtrade_orb.py
import sys, glob, collections, numpy as np, pandas as pd
from scipy.stats import ttest_ind, ttest_1samp
sys.path.insert(0, "/home/user/btc"); from lesen import lies
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
NS = 10**9

def kerzen(t, p, a, n):
    """1-Min-Kerzen (Eroeffnung/Hoch/Tief/Schluss) fuer n Minuten ab a (ns); fehlende Minuten = NaN."""
    k = (t - a) // (60 * NS); m = (k >= 0) & (k < n); k, p = k[m], p[m]
    O = np.full(n, np.nan); H = O.copy(); L = O.copy(); C = O.copy()
    if len(k) == 0: return O, H, L, C
    s = np.r_[True, k[1:] != k[:-1]]; e = np.r_[s[1:], True]
    O[k[s]] = p[s]; C[k[e]] = p[e]
    H[:] = pd.Series(p).groupby(k).max().reindex(range(n)).to_numpy(); L[:] = pd.Series(p).groupby(k).min().reindex(range(n)).to_numpy()
    return O, H, L, C

def lauf(O, H, L, C, k0, d, e, sl, tp, kend):
    """Ab Kerze k0 (Einstieg zu deren Eroeffnung): je Kerze Eroeffnung (ausser k0), naeheres Extrem, anderes Extrem. Zeitausstieg zur Eroeffnung kend."""
    for k in range(k0, kend):
        if np.isnan(O[k]): continue
        nah, fern = (H[k], L[k]) if H[k] - O[k] < O[k] - L[k] else (L[k], H[k])
        for st, x in ((0, O[k]), (1, nah), (2, fern)):
            if st == 0 and k == k0: continue
            if d * (x - sl) <= 0: return x if st == 0 else sl
            if d * (x - tp) >= 0: return x if st == 0 else tp
    j = kend
    while j < len(O) and np.isnan(O[j]): j += 1
    return O[j] if j < len(O) else C[~np.isnan(C)][-1]

def handel(O, H, L, C, flags, rbis, aus, kost, tick):
    """Alle Varianten fuer einen Tag/Sitzung. flags(kb, d) -> {Filtername: bestaetigt}; Range = Kerzen 0..rbis-1."""
    if np.isnan(H[:rbis]).sum() > rbis // 5: return []
    RH, RL = np.nanmax(H[:rbis]), np.nanmin(L[:rbis])
    if not RH > RL: return []
    out = []
    for kb in range(rbis, aus[0]):
        if np.isnan(C[kb]): continue
        d = 1 if C[kb] > RH else (-1 if C[kb] < RL else 0)
        if d == 0: continue
        k0 = kb + 1
        while k0 < len(O) and np.isnan(O[k0]): k0 += 1
        if k0 >= aus[1]: return out
        big = flags(kb, d)
        e = O[k0]
        for snm, sl in (("S1", RL if d == 1 else RH), ("S2", (RH + RL) / 2)):
            R = d * (e - sl)
            if R < tick / 2: continue                                          # Gleitkomma-Rest (~1e-13 bei Gold) = kein Risiko -> kein Trade
            x = lauf(O, H, L, C, k0, d, e, sl, e + d * 2 * R, aus[1])
            out.append(dict(art=f"ORB {snm}", r=(d * (x - e) - kost) / R, **big))
        # Umkehr: Fehlausbruch (Schluss zurueck in der Range innerhalb von 3 Kerzen nach dem Ausbruch)
        for kr in range(kb + 1, min(kb + 4, aus[1])):
            if np.isnan(C[kr]): continue
            if (d == 1 and C[kr] < RH) or (d == -1 and C[kr] > RL):
                k1 = kr + 1
                while k1 < len(O) and np.isnan(O[k1]): k1 += 1
                if k1 >= aus[1]: break
                ext = np.nanmax(H[kb:kr + 1]) if d == 1 else np.nanmin(L[kb:kr + 1]); sl = ext + d * tick; e = O[k1]; R = d * (sl - e)
                if R >= tick / 2:
                    x = lauf(O, H, L, C, k1, -d, e, sl, e - d * 2 * R, aus[1])
                    out.append(dict(art="Umkehr", r=(-d * (x - e) - kost) / R, **big))
                break
        return out
    return out

def auswerten(name, Z):
    Z = pd.DataFrame(Z); Z["haelfte"] = np.where(Z.nr < Z.nr.median(), 1, 2); H = []
    pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
    q(f"\n{name}: {Z.nr.nunique()} Tage mit Ausbruch")
    for art in ("ORB S1", "ORB S2"):
        X = Z[Z.art == art]; q(f"  {art} ohne Filter: n {len(X)}, PF {pf(X.r.values):.2f}, {X.r.mean():+.3f} R je Trade")
    for fl in ("P99", "P999", "C2"):
        for art in ("ORB S1", "ORB S2"):
            X = Z[Z.art == art]; bb = X[fl].astype(bool); b, n = X[bb].r, X[~bb].r
            p = ttest_ind(b, n, equal_var=False, alternative="greater").pvalue if len(b) > 2 and len(n) > 2 else 1.0
            hl = [X[(X.haelfte == h) & bb].r.mean() - X[(X.haelfte == h) & ~bb].r.mean() for h in (1, 2)]
            q(f"  {fl:4s} {art}: mit Big n {len(b)} ({len(b) / max(len(X), 1):.0%}), PF {pf(b.values):.2f}, {b.mean():+.3f} R | ohne Big n {len(n)}, PF {pf(n.values):.2f}, {n.mean():+.3f} R | p {p:.3f} | Haelften Diff {hl[0]:+.3f}/{hl[1]:+.3f}")
            H.append(dict(k=f"{name} {fl} {art}", p=p, ok=bool(p < 0.05 and min(hl) > 0 and pf(b.values) > 1.1)))
        X = Z[Z.art == "Umkehr"]; bb = X[fl].astype(bool); b, n = X[bb].r, X[~bb].r
        p = ttest_1samp(b, 0, alternative="greater").pvalue if len(b) > 2 else 1.0
        hl = [X[(X.haelfte == h) & bb].r.mean() for h in (1, 2)]
        q(f"  {fl:4s} Umkehr bei Absorption: n {len(b)}, PF {pf(b.values):.2f}, {b.mean():+.3f} R, p {p:.3f}, Haelften {hl[0]:+.3f}/{hl[1]:+.3f} | Fehlausbruch ohne Big: n {len(n)}, PF {pf(n.values):.2f}, {n.mean():+.3f} R")
        H.append(dict(k=f"{name} {fl} Umkehr", p=p, ok=bool(p < 0.05 and min(hl) > 0 and pf(b.values) > 1.1)))
    return H

def filter_fn(ords, a, n, hist):
    """Filter P99/P999 (Einzel-Order) und C2 (Netto-Aggressor 2 Min) mit Schwellen aus den letzten 20 Tagen (hist)."""
    k = (ords[0] - a) // (60 * NS); m = (k >= 0) & (k < n)
    dm = np.bincount(k[m].astype(int), weights=(ords[1] * ords[2])[m], minlength=n); s2 = dm + np.r_[0.0, dm[:-1]]
    ok = len(hist) == 20
    if ok:
        gr = np.concatenate([h[0] for h in hist]); p99, p999 = np.percentile(gr, [99, 99.9]); c2 = np.percentile(np.concatenate([h[1] for h in hist]), 99)
    def fl(kb, d):
        w = (ords[0] >= a + (kb - 1) * 60 * NS) & (ords[0] < a + (kb + 1) * 60 * NS) & (ords[1] == d)
        return dict(P99=bool((ords[2][w] > p99).any()), P999=bool((ords[2][w] > p999).any()), C2=bool(d * s2[kb] > c2))
    return ok, fl, (ords[2], np.abs(s2[1:]))

NUR_GOLD = 'gold' in sys.argv[1:]
# ---------------- MNQ: echte CME-Trades, Range 09:30-09:44, Ausbruch 09:45-11:59, raus 15:55
Z = []; hist = collections.deque(maxlen=20); nr = 0
for f in ([] if NUR_GOLD else sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet"))):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    a = (tag + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC").value; b = a + 390 * 60 * NS
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d; d = d[(d.t >= a) & (d.t < b)]
    if len(d) < 10000: continue
    d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()].sort_values("t", kind="stable")
    O, H, L, C = kerzen(d.t.to_numpy(), d.price.to_numpy().astype(float), a, 390)
    d = d[d.side.isin(["B", "A"])]; g = d.groupby(["t", "side"], sort=False)["size"].sum().reset_index()
    ords = (g.t.to_numpy(), np.where(g.side.to_numpy() == "B", 1, -1), g["size"].to_numpy().astype(float))
    ok, fl, h = filter_fn(ords, a, 390, hist)
    if ok:
        for x in handel(O, H, L, C, fl, 15, (150, 385), 1.75, 0.25): Z.append(dict(nr=nr, **x))
        nr += 1
    hist.append(h)
HYP = []
if not NUR_GOLD:
  gr = np.concatenate([h[0] for h in hist])
  q(f"r978/r978b - MNQ-Trades {sorted(glob.glob('/home/user/btc/databento/MNQ_trades/20*/*.parquet'))[0][-18:-8]} ... | Schwellen zuletzt: P99 {np.percentile(gr, 99):.0f}, P99,9 {np.percentile(gr, 99.9):.0f} Kontrakte, C2 {np.percentile(np.concatenate([h[1] for h in hist]), 99):.0f} netto")
  HYP = auswerten("MNQ", Z)

# ---------------- Gold: Binance XAUUSDT-Perp, Range 18:00-18:59 NY, Ausbruch 19:00-23:59, raus 16:25 NY am Folgetag
fs = sorted(glob.glob("/home/user/btc/binance/XAUUSDT_perp_ticks/*.parquet"))
DATEI = {f[-18:-8]: f for f in fs}; CACHE = {}
def tagdaten(ds):
    if ds not in CACHE:
        if len(CACHE) > 3: CACHE.pop(next(iter(CACHE)))
        x = lies(DATEI[ds]) if ds in DATEI else None
        if x is not None: x["t"] = x.t.astype(np.int64) * 10**6
        CACHE[ds] = x
    return CACHE[ds]
q(f"\nGold-Perp (Binance XAUUSDT) {fs[0][-18:-8]} - {fs[-1][-18:-8]}, {len(fs)} Tagesdateien")
Z = []; hist = collections.deque(maxlen=20); nr = 0; n = 22 * 60 + 26                  # 18:00 NY bis 16:25 NY am Folgetag (Ausstieg Eroeffnung Minute n-1 = 16:25)
for tag in pd.date_range(pd.Timestamp(fs[0][-18:-8]) + pd.Timedelta(days=1), pd.Timestamp(fs[-1][-18:-8]) - pd.Timedelta(days=1), freq="D"):
    if tag.day_of_week in (4, 5): continue                                 # Sitzung beginnt So-Do 18:00 NY
    a = (tag + pd.Timedelta(hours=18)).tz_localize("America/New_York").tz_convert("UTC").value
    teile = [tagdaten(x) for x in sorted({pd.Timestamp(a, unit="ns").strftime("%Y-%m-%d"), pd.Timestamp(a + n * 60 * NS, unit="ns").strftime("%Y-%m-%d")})]
    if any(x is None for x in teile): continue
    G = pd.concat(teile, ignore_index=True); G = G[(G.t >= a) & (G.t < a + n * 60 * NS)].sort_values("t", kind="stable")
    if len(G) < 1000: continue
    O, H, L, C = kerzen(G.t.to_numpy(), G.price.to_numpy().astype(float), a, n)
    o = G.assign(sd=np.where(G.side == "B", 1, -1)).groupby(["t", "sd"], sort=False)["size"].sum().reset_index()
    ords = (o.t.to_numpy(), o.sd.to_numpy(), o["size"].to_numpy().astype(float))
    ok, fl, h = filter_fn(ords, a, n, hist)
    if ok:
        for x in handel(O, H, L, C, fl, 60, (360, n - 1), 0.35, 0.01): Z.append(dict(nr=nr, **x))
        nr += 1
    hist.append(h)
HYP += auswerten("Gold-Perp", Z)
H = pd.DataFrame(HYP).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["best"] = H.ok & H.bh
q(f"\n{m} Hypothesen | BESTANDEN: {int(H.best.sum())}")
for r in H.itertuples(): q(f"  {r.k:32s} p {r.p:.4f} | {'Kriterien ok' if r.ok else '-'} {'BH' if r.bh else '-'} -> {'BESTANDEN' if r.best else 'nicht'}")
open("nacht/r978_log_gold_korr.txt" if NUR_GOLD else "nacht/r978_log.txt", "w").write("\n".join(LOG) + "\n")
