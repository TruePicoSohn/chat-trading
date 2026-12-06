# r867: hoehere Zeiteinheit als Richtung + Indikator-Ausloeser (1 Std / 4 Std) auf allen FTMO-Maerkten. Vorab r867_vorab.json (Commit fdf569e).
# Aufruf: cd backtest/nacht && python3 r867_htf.py
import glob, zipfile, numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
FX = {"EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8, "USDJPY": 1.3, "EURUSD": 1.1,
      "GBPUSD": 1.3, "AUDUSD": 1.2, "USDCAD": 1.5, "USDCHF": 1.5, "NZDUSD": 1.6, "EURGBP": 1.5, "EURCHF": 1.8, "EURAUD": 2.3, "EURCAD": 2.3,
      "GBPAUD": 2.8, "GBPCAD": 2.8, "GBPCHF": 2.8, "AUDCAD": 2.1, "AUDNZD": 2.3, "AUDCHF": 2.3, "NZDCAD": 2.8}
PROZ = {"NSXUSD": 0.01, "SPXUSD": 0.01, "GRXEUR": 0.008, "FRXEUR": 0.015, "UKXGBP": 0.015, "JPXJPY": 0.03, "AUXAUD": 0.03, "HKXHKD": 0.04, "ETXEUR": 0.015,
        "UDXUSD": 0.03, "XAGUSD": 0.10, "WTIUSD": 0.05, "BCOUSD": 0.05, "XAUUSD": 0.012, "BTC": 0.09, "ETH": 0.09}
def fin(m):
    if m in FX: return 0.00003
    if m == "UDXUSD": return 0.00005
    if m in ("XAUUSD",): return 0.00015
    if m in ("XAGUSD", "WTIUSD", "BCOUSD"): return 0.0002
    if m in ("BTC", "ETH"): return 0.0005
    return 0.0002
def lade(m):
    if m in ("BTC", "ETH"):
        T = []
        for f in sorted(glob.glob(f"/home/user/btc/binance/{m}USDT_1m_klines/{m}USDT-1m-*.zip")):
            if int(f[-11:-7]) < 2019: continue
            z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
            d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
        return pd.concat(T).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{m}_1m/*.parquet"))
    return pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in fs]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
def bars(K, sek):
    g = (K.t.values // sek) * sek
    B = pd.DataFrame({"g": g, "o": K.o.values, "h": K.h.values, "l": K.l.values, "c": K.c.values}).groupby("g").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    return B[B.n >= sek // 60 // 4]
@numba.njit(cache=True)
def wild(x, n):
    out = np.full(len(x), np.nan); s = np.nan
    for i in range(len(x)):
        if np.isnan(x[i]): continue
        s = x[i] if np.isnan(s) else s + (x[i] - s) / n; out[i] = s
    return out
def atr(B, n=14):
    h, l, c = B.h.values, B.l.values, B.c.values; pc = np.r_[np.nan, c[:-1]]
    return wild(np.nanmax(np.c_[h - l, abs(h - pc), abs(l - pc)], axis=1), n)
def rsi(c, n):
    d = np.r_[np.nan, np.diff(c)]; g = wild(np.where(d > 0, d, 0.0) + 0 * d, n); v = wild(np.where(d < 0, -d, 0.0) + 0 * d, n)
    with np.errstate(divide="ignore", invalid="ignore"): return 100 - 100 / (1 + g / v)
@numba.njit(cache=True)
def supertrend(h, l, c, a, k):
    n = len(c); dirn = np.zeros(n); ub = np.full(n, np.nan); lb = np.full(n, np.nan)
    for i in range(1, n):
        if np.isnan(a[i]): continue
        m = (h[i] + l[i]) / 2; u = m + k * a[i]; b = m - k * a[i]
        ub[i] = u if np.isnan(ub[i - 1]) or u < ub[i - 1] or c[i - 1] > ub[i - 1] else ub[i - 1]
        lb[i] = b if np.isnan(lb[i - 1]) or b > lb[i - 1] or c[i - 1] < lb[i - 1] else lb[i - 1]
        if dirn[i - 1] == 0: dirn[i] = 1 if c[i] > ub[i] else (-1 if c[i] < lb[i] else 0)
        elif dirn[i - 1] == 1: dirn[i] = -1 if c[i] < lb[i] else 1
        else: dirn[i] = 1 if c[i] > ub[i] else -1
    return dirn
@numba.njit(cache=True)
def engine(o, h, l, c, sig, sd, tg, exl, exs, maxb, tmax):
    """sig[i] am Schluss i -> Einstieg o[i+1]; sd Stopabstand (0 = kein Stop); tg Ziel in R (0 = keins); exl/exs Ausstieg am Schluss -> o[k+1]; tmax[i] letzter erlaubter Bar-Index (-1 = keiner)."""
    n = len(c); E = np.zeros(n, np.int64); X = np.zeros(n, np.int64); P = np.zeros(n); D = np.zeros(n, np.int64); z = 0; i = 0
    while i < n - 2:
        if sig[i] == 0: i += 1; continue
        d = sig[i]; j = i + 1; e = o[j]; st = e - d * sd[i] if sd[i] > 0 else np.nan; tp = e + d * tg * sd[i] if (tg > 0 and sd[i] > 0) else np.nan
        px = np.nan; k = j
        while k < n:
            a_, b_ = (h[k], l[k]) if h[k] - o[k] < o[k] - l[k] else (l[k], h[k])
            for s in range(3):
                p = o[k] if s == 0 else (a_ if s == 1 else b_)
                if s == 0 and k == j: continue
                if not np.isnan(st) and d * (p - st) <= 0: px = p if s == 0 else st; break
                if not np.isnan(tp) and d * (p - tp) >= 0: px = p if s == 0 else tp; break
            if not np.isnan(px): break
            last = (tmax[i] >= 0 and k >= tmax[i]) or (k - j + 1 >= maxb) or (d == 1 and exl[k]) or (d == -1 and exs[k])
            if last or k + 1 >= n: px = o[k + 1] if k + 1 < n else c[k]; k = k + 1 if k + 1 < n else k; break
            k += 1
        E[z] = j; X[z] = k; P[z] = d * (px - e); D[z] = d; z += 1; i = k
    return E[:z], X[:z], P[:z], D[:z]
def tagestrend(K):
    ny = pd.to_datetime(K.t.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    td = (ny + pd.Timedelta(hours=7)).normalize()
    D = pd.DataFrame({"h": K.h.values, "l": K.l.values, "c": K.c.values}, index=td).groupby(level=0).agg(H=("h", "max"), L=("l", "min"), C=("c", "last"), n=("c", "size"))
    D = D[D.n >= 300]; s20, s50 = D.C.rolling(20).mean(), D.C.rolling(50).mean()
    tr = np.where((D.C > s50) & (s20 > s50), 1, np.where((D.C < s50) & (s20 < s50), -1, 0))
    wk = D.index.to_period("W-FRI"); W = D.groupby(wk).C.last(); wt = np.sign(W - W.rolling(10).mean()).shift(1)
    a14 = pd.Series(wild(np.maximum(D.H - D.L, np.maximum(abs(D.H - D.C.shift()), abs(D.L - D.C.shift()))).values, 14), index=D.index)
    F = pd.DataFrame({"tr": tr, "H": D.H, "L": D.L, "atr": a14}, index=D.index).shift(1)            # nur Vortag
    F["wt"] = wt.reindex(wk).values
    return F
def auf_bars(B, F):
    """Tageswerte (Vortag) je Kerze; Kerzen-Zeit = Beginn (UTC)."""
    ny = pd.to_datetime(B.index.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    td = (ny + pd.Timedelta(hours=7)).normalize(); X = F.reindex(td); X.index = B.index; X["td"] = td; X["ny"] = ny; return X
def regeln(K, m):
    F = tagestrend(K); out = {}
    for fr, sek in (("1h", 3600), ("4h", 14400)):
        B = bars(K, sek); X = auf_bars(B, F); o, h, l, c = (B[x].values for x in "ohlc"); n = len(c); a = atr(B)
        tr = X.tr.fillna(0).values.astype(np.int64); wt = X.wt.fillna(0).values.astype(np.int64); nul = np.zeros(n, bool); keine = np.full(n, -1, np.int64)
        cs = pd.Series(c)
        if fr == "1h":
            r2 = rsi(c, 2); s5 = cs.rolling(5).mean().values
            sig = np.where((tr == 1) & (r2 < 10), 1, np.where((tr == -1) & (r2 > 90), -1, 0))
            out["R1"] = (B, engine(o, h, l, c, sig, np.nan_to_num(3 * a), 0.0, c > s5, c < s5, 24, keine))
            e20 = cs.ewm(span=20, adjust=False).mean().values; pl, ph = np.r_[np.nan, l[:-1]], np.r_[np.nan, h[:-1]]; pe = np.r_[np.nan, e20[:-1]]
            lg = (tr == 1) & (pl <= pe) & (c > ph) & (c > e20); sh = (tr == -1) & (ph >= pe) & (c < pl) & (c < e20)
            sd = np.where(lg, c - np.minimum(pl, l), np.where(sh, np.maximum(ph, h) - c, 0.0))
            out["R2"] = (B, engine(o, h, l, c, np.where(lg & (sd > 0), 1, np.where(sh & (sd > 0), -1, 0)), np.nan_to_num(sd), 2.0, nul, nul, 24, keine))
            ml = cs.ewm(span=12, adjust=False).mean() - cs.ewm(span=26, adjust=False).mean(); sg = ml.ewm(span=9, adjust=False).mean(); ml, sg = ml.values, sg.values
            up = (ml > sg) & (np.r_[False, ml[:-1] <= sg[:-1]]); dn = (ml < sg) & (np.r_[False, ml[:-1] >= sg[:-1]])
            sig = np.where((wt == 1) & up & (ml < 0), 1, np.where((wt == -1) & dn & (ml > 0), -1, 0))
            out["R4"] = (B, engine(o, h, l, c, sig, np.nan_to_num(2 * a), 0.0, dn, up, 48, keine))
            mb = cs.rolling(20).mean().values; s_ = cs.rolling(20).std().values
            sig = np.where((tr == 1) & (c < mb - 2 * s_), 1, np.where((tr == -1) & (c > mb + 2 * s_), -1, 0))
            out["R6"] = (B, engine(o, h, l, c, sig, np.nan_to_num(2 * a), 0.0, c > mb, c < mb, 24, keine))
            # R8: erster Ausbruch ueber Vortageshoch/-tief je Handelstag, raus 17:00 NY (Ende des Handelstags)
            td = X.td.values; brk = np.where((wt == 1) & (c > X.H.values), 1, np.where((wt == -1) & (c < X.L.values), -1, 0))
            erst = np.zeros(n, np.int64); tmax = np.full(n, -1, np.int64); gesehen = set()
            ende = np.r_[np.flatnonzero(td[1:] != td[:-1]), n - 1]; ei = np.searchsorted(ende, np.arange(n))
            for i in np.flatnonzero(brk != 0):
                if td[i] in gesehen: continue
                gesehen.add(td[i]); erst[i] = brk[i]; tmax[i] = ende[ei[i]]
            out["R8"] = (B, engine(o, h, l, c, erst, np.nan_to_num(0.5 * X.atr.values), 3.0, nul, nul, 10 ** 6, tmax))
        else:
            hh = pd.Series(h).rolling(20).max().shift(1).values; ll = pd.Series(l).rolling(20).min().shift(1).values
            l10 = pd.Series(l).rolling(10).min().shift(1).values; h10 = pd.Series(h).rolling(10).max().shift(1).values
            sig = np.where((tr == 1) & (c > hh), 1, np.where((tr == -1) & (c < ll), -1, 0))
            out["R3"] = (B, engine(o, h, l, c, sig, np.nan_to_num(2 * a), 0.0, c < l10, c > h10, 60, keine))
            st = supertrend(h, l, c, np.nan_to_num(a, nan=np.nan), 3.0); fu = (st == 1) & (np.r_[0, st[:-1]] == -1); fd = (st == -1) & (np.r_[0, st[:-1]] == 1)
            out["R5"] = (B, engine(o, h, l, c, np.where((tr == 1) & fu, 1, np.where((tr == -1) & fd, -1, 0)), np.zeros(n), 0.0, fd, fu, 60, keine))
            ins = np.r_[False, (h[1:] < h[:-1]) & (l[1:] > l[:-1])]; pi = np.r_[False, ins[:-1]]; ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
            lg = (tr == 1) & pi & (c > ph); sh = (tr == -1) & pi & (c < pl)
            sd = np.where(lg, c - pl, np.where(sh, ph - c, 0.0))
            out["R7"] = (B, engine(o, h, l, c, np.where(lg & (sd > 0), 1, np.where(sh & (sd > 0), -1, 0)), np.nan_to_num(sd), 2.0, nul, nul, 12, keine))
    return out
ALLE = list(FX) + list(PROZ); ERG = []; SER = {}
for m in ALLE:
    try: K = lade(m)
    except ValueError: q(f"  {m}: keine Daten"); continue
    gr = 2022 if m in ("BTC", "ETH") else 2019
    for rn, (B, (E_, X_, P_, D_)) in regeln(K, m).items():
        if len(E_) < 10: continue
        e = B.o.values[E_]; ti = pd.to_datetime(B.index.values[E_], unit="s"); to = pd.to_datetime(B.index.values[np.minimum(X_, len(B) - 1)], unit="s")
        kost = (FX[m] * (0.01 if m.endswith("JPY") else 0.0001) / e) if m in FX else PROZ[m] / 100
        nyi = (ti.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()
        nyo = (to.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)).normalize()
        naechte = np.asarray((nyo - nyi).days, float)
        r = P_ / e - kost - fin(m) * naechte; r2 = r - kost
        x = pd.Series(r, index=ti); x2 = pd.Series(r2, index=ti); j = ti.year
        L = np.asarray((j <= gr) & (j >= (2019 if m in ("BTC", "ETH") else 2013))); P = np.asarray(j > gr)
        if L.sum() < 30 or P.sum() < 10: continue
        xl = x[L]; t = xl.mean() / xl.std() * np.sqrt(len(xl)); jahre = (ti.max() - ti.min()).days / 365.25
        ERG.append(dict(m=m, r=rn, nL=L.sum(), nP=P.sum(), proWoche=len(x) / max(jahre, 0.5) / 52, pfL=pf(xl), pfP=pf(x[P]), mP=x[P].mean() * 100, p2=pf(x2[P]), p=pw(t),
                        sumP=x[P].sum() * 100))
        SER[f"{m}|{rn}"] = x
    q(f"  {m}: {sum(1 for e in ERG if e['m'] == m)} Regeln ausgewertet")
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); M = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(M) + 1) / M; E["bh"] = E.bh[::-1].cummax()[::-1]
E["ok"] = E.bh & (E.pfP > 1.10) & (E.mP > 0) & (E.p2 > 1.0)
q(f"\nr867 - {M} Regel x Markt. BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  Markt   Regel | Lernen n PF      p     | Pruefen n  PF   Mittel %  dopp.Kosten Summe % | Trades/Woche | BH ok")
for r in E.head(30).itertuples():
    q(f"  {r.m:7s} {r.r:3s}  | {r.nL:5d} {r.pfL:5.2f} {r.p:.5f} | {r.nP:5d} {r.pfP:5.2f} {r.mP:+.4f} {r.p2:5.2f} {r.sumP:+7.1f} | {r.proWoche:4.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
q("\n  Je Regel ueber alle Maerkte (Pruefen): Anteil Maerkte mit PF > 1 | Median PF")
for rn, g in E.groupby("r"): q(f"    {rn}: {(g.pfP > 1).mean():.0%} von {len(g)} | Median PF Lernen {g.pfL.median():.2f} Pruefen {g.pfP.median():.2f}")
E.to_csv("r867_ergebnis.csv", index=False); pd.DataFrame(SER).to_parquet("r867_serien.parquet") if False else None
pd.concat(SER, names=["k", "t"]).rename("r").reset_index().to_parquet("r867_serien.parquet")
open("r867_log.txt", "w").write("\n".join(LOG) + "\n")
