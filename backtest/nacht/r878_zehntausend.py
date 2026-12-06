# r878: 10.000 neue Varianten - 32 Indikator-Regeln x H1/H4/D1 x mit/ohne HTF-Trend x 40 FTMO-Maerkte + 61 Kerzenmuster (D1). Vorab r878_vorab.json (Commit ad168af).
# Aufruf: cd backtest/nacht && python3 r878_zehntausend.py [MARKT ...]   (ohne Argument: alle)
import os, sys, numpy as np, pandas as pd, numba, talib
from math import erf, sqrt
s67 = open("r867_htf.py").read(); exec(s67[:s67.index("ALLE = list(FX)")].replace("@numba.njit(cache=True)", "@numba.njit")); LOG.clear()        # FX, PROZ, fin, lade, bars, wild, atr, rsi, supertrend, engine, tagestrend, auf_bars
HALT = dict(zip(("H1", "H4", "D1"), map(int, os.environ.get("R878_HALT", "8,6,5").split(","))))   # r878b: R878_HALT=24,18,20 R878_TAG=b
TAG = os.environ.get("R878_TAG", "")
@numba.njit(cache=True)
def psar(h, l, af0=0.02, afm=0.2):
    n = len(h); d = np.zeros(n); up = True; sar = l[0]; ep = h[0]; af = af0
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afm)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afm)
        d[i] = 1 if up else -1
    return d
@numba.njit(cache=True)
def mad(x, n):
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        m = 0.0
        for j in range(i - n + 1, i + 1): m += x[j]
        m /= n; s = 0.0
        for j in range(i - n + 1, i + 1): s += abs(x[j] - m)
        out[i] = s / n
    return out
def x_up(a, b):
    b = np.broadcast_to(b, a.shape); return (a > b) & np.r_[False, a[:-1] <= b[:-1]]
def x_dn(a, b):
    b = np.broadcast_to(b, a.shape); return (a < b) & np.r_[False, a[:-1] >= b[:-1]]
def sg(lg, sh): return np.where(lg, 1, np.where(sh, -1, 0)).astype(np.int64)
def regeln(o, h, l, c):
    S = pd.Series(c); a = np.nan_to_num(atr(pd.DataFrame({"h": h, "l": l, "c": c})), nan=np.nan); R = {}
    ema = lambda n: S.ewm(span=n, adjust=False).mean().values; sma = lambda n: S.rolling(n).mean().values
    r14, r2 = rsi(c, 14), rsi(c, 2)
    R["RSI14_30_70"] = sg(x_up(r14, 30), x_dn(r14, 70)); R["RSI2_10_90"] = sg(r2 < 10, r2 > 90); R["RSI14_50"] = sg(x_up(r14, 50), x_dn(r14, 50))
    lo14, hi14 = pd.Series(l).rolling(14).min().values, pd.Series(h).rolling(14).max().values; K = 100 * (c - lo14) / np.where(hi14 > lo14, hi14 - lo14, np.nan)
    D = pd.Series(K).rolling(3).mean().values; R["STOCH"] = sg(x_up(K, D) & (K < 20), x_dn(K, D) & (K > 80))
    tp = (h + l + c) / 3; cci = (tp - pd.Series(tp).rolling(20).mean().values) / (0.015 * mad(tp, 20))
    R["CCI_MR"] = sg(x_up(cci, -100), x_dn(cci, 100)); R["CCI_TR"] = sg(x_up(cci, 100), x_dn(cci, -100))
    wr = -100 * (hi14 - c) / np.where(hi14 > lo14, hi14 - lo14, np.nan); R["WILLR"] = sg(x_up(wr, -80), x_dn(wr, -20))
    ml = ema(12) - ema(26); si = pd.Series(ml).ewm(span=9, adjust=False).mean().values; hi_ = ml - si
    R["MACD_X"] = sg(x_up(ml, si), x_dn(ml, si)); R["MACD_H"] = sg(x_up(hi_, 0), x_dn(hi_, 0))
    for nm, f_, s_ in (("EMA9_21", ema(9), ema(21)), ("EMA20_50", ema(20), ema(50)), ("SMA50_200", sma(50), sma(200)), ("PX_SMA20", c, sma(20))): R[nm] = sg(x_up(f_, s_), x_dn(f_, s_))
    m20, s20 = sma(20), S.rolling(20).std().values; ub, lb = m20 + 2 * s20, m20 - 2 * s20
    R["BB_MR"] = sg(x_up(c, lb), x_dn(c, ub)); R["BB_TR"] = sg(x_up(c, ub), x_dn(c, lb))
    e20 = ema(20); R["KELT"] = sg(x_up(c, e20 + 1.5 * a), x_dn(c, e20 - 1.5 * a))
    for n in (20, 55):
        hh = pd.Series(h).rolling(n).max().shift(1).values; ll = pd.Series(l).rolling(n).min().shift(1).values
        R[f"DON{n}"] = sg(x_up(c, hh), x_dn(c, ll))
    R["DON20_FADE"] = -R["DON20"]
    up_, dn_ = np.r_[np.nan, h[1:] - h[:-1]], np.r_[np.nan, l[:-1] - l[1:]]; pdm = np.where((up_ > dn_) & (up_ > 0), up_, 0.0); mdm = np.where((dn_ > up_) & (dn_ > 0), dn_, 0.0)
    at = wild(np.r_[np.nan, np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))], 14)
    pdi, mdi = 100 * wild(pdm, 14) / at, 100 * wild(mdm, 14) / at; adx = wild(100 * abs(pdi - mdi) / (pdi + mdi), 14)
    R["ADX_DI"] = sg(x_up(pdi, mdi) & (adx > 25), x_dn(pdi, mdi) & (adx > 25))
    au = pd.Series(h).rolling(26).apply(np.argmax, raw=True).values; ad = pd.Series(l).rolling(26).apply(np.argmin, raw=True).values
    R["AROON"] = sg(x_up(au, ad), x_dn(au, ad))                                       # argmax spaeter im Fenster = juengeres Hoch
    st = supertrend(h, l, c, a, 3.0); R["SUPERT"] = sg((st == 1) & (np.r_[0, st[:-1]] == -1), (st == -1) & (np.r_[0, st[:-1]] == 1))
    ps = psar(h, l); R["PSAR"] = sg((ps == 1) & (np.r_[0, ps[:-1]] == -1), (ps == -1) & (np.r_[0, ps[:-1]] == 1))
    mid = lambda n: (pd.Series(h).rolling(n).max() + pd.Series(l).rolling(n).min()).values / 2
    tk, kj = mid(9), mid(26); spa, spb = pd.Series((tk + kj) / 2).shift(26).values, pd.Series(mid(52)).shift(26).values
    R["ICHI"] = sg(x_up(tk, kj) & (c > np.fmax(spa, spb)), x_dn(tk, kj) & (c < np.fmin(spa, spb)))
    hc = (o + h + l + c) / 4; ho = np.empty(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    col = np.sign(hc - ho); R["HEIKIN"] = sg((col == 1) & (np.r_[0, col[:-1]] == -1), (col == -1) & (np.r_[0, col[:-1]] == 1))
    ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]; ins = np.r_[False, (h[1:] < h[:-1]) & (l[1:] > l[:-1])]; pins = np.r_[False, ins[:-1]]
    R["INSIDE"] = sg(pins & (c > ph), pins & (c < pl))
    rg = h - l; nr7 = rg <= pd.Series(rg).rolling(7).min().values; pnr = np.r_[False, nr7[:-1]]; R["NR7"] = sg(pnr & (c > ph), pnr & (c < pl))
    roc = np.sign(c - np.r_[np.full(10, np.nan), c[:-10]]); R["ROC10"] = sg((roc == 1) & (np.r_[0, roc[:-1]] == -1), (roc == -1) & (np.r_[0, roc[:-1]] == 1))
    z = (c - m20) / s20; R["ZSCORE"] = sg(z < -2, z > 2)
    dc = np.sign(np.r_[np.nan, np.diff(c)]); d1, d2 = np.r_[np.nan, dc[:-1]], np.r_[np.nan, np.nan, dc[:-2]]
    R["DREI"] = sg((dc == -1) & (d1 == -1) & (d2 == -1), (dc == 1) & (d1 == 1) & (d2 == 1))
    pc = np.r_[np.nan, c[:-1]]; gap = o - pc; R["GAP_FADE"] = sg(gap < -0.5 * a, gap > 0.5 * a)
    outb = np.r_[False, (h[1:] > h[:-1]) & (l[1:] < l[:-1])]; R["OUTSIDE"] = sg(outb & (c > o), outb & (c < o))
    assert len(R) == 32, len(R)
    return R, a
def d1bars(K):
    ny = pd.to_datetime(K.t.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); td = (ny + pd.Timedelta(hours=7)).normalize()
    B = pd.DataFrame({"o": K.o.values, "h": K.h.values, "l": K.l.values, "c": K.c.values}, index=td).groupby(level=0).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    return B[(B.n >= 300) & (B.index.day_of_week < 5) | (B.n >= 1000)]
def auswerten(m, tf, nm, filt, B, res, nights, gr):
    E_, X_, P_, D_ = res
    if len(E_) < 30: return None
    e = B.o.values[E_]; ti = B.index[E_] if tf == "D1" else pd.to_datetime(B.index.values[E_], unit="s")
    kost = (FX[m] * (0.01 if m.endswith("JPY") else 0.0001) / e) if m in FX else PROZ[m] / 100
    r = P_ / e - kost - fin(m) * nights(E_, X_)
    j = np.asarray(ti.year); L = (j <= gr) & (j >= (2019 if m in ("BTC", "ETH") else 2013)); P = j > gr
    if L.sum() < 50 or P.sum() < 30: return None
    xl, xp = r[L], r[P]; t = xl.mean() / xl.std() * np.sqrt(len(xl)) if xl.std() > 0 else 0.0
    pfk = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12); jahre = max((ti.max() - ti.min()).days / 365.25, 0.5)
    return dict(m=m, tf=tf, r=nm, f=filt, nL=int(L.sum()), nP=int(P.sum()), pfL=pfk(xl), pfP=pfk(xp), mL=xl.mean() * 100, mP=xp.mean() * 100,
                p2=pfk(xp - (kost[P] if np.ndim(kost) else kost)), p=0.5 * (1 - erf(t / sqrt(2))), proWoche=len(r) / jahre / 52)
ALLE = sys.argv[1:] or (list(FX) + list(PROZ)); ERG = []
for m in ALLE:
    try: K = lade(m)
    except ValueError: q(f"  {m}: keine Daten"); continue
    gr = 2022 if m in ("BTC", "ETH") else 2019; F = tagestrend(K); n0 = len(ERG)
    for tf in ("H1", "H4", "D1"):
        if tf == "D1":
            B = d1bars(K); X = F.reindex(B.index); trend = X.wt.fillna(0).values.astype(np.int64)
            nights = lambda E_, X_, B=B: np.asarray((B.index[np.minimum(X_, len(B) - 1)] - B.index[E_]).days, float)
        else:
            B = bars(K, 3600 if tf == "H1" else 14400); X = auf_bars(B, F); trend = X.tr.fillna(0).values.astype(np.int64); tdx = X.td.values
            nights = lambda E_, X_, tdx=tdx: ((tdx[np.minimum(X_, len(tdx) - 1)] - tdx[E_]) / np.timedelta64(1, "D")).astype(float)
        o, h, l, c = (B[x].values.astype(float) for x in "ohlc"); n = len(c); nul = np.zeros(n, bool); keine = np.full(n, -1, np.int64)
        Rg, a = regeln(o, h, l, c); sd = np.nan_to_num(3 * a)
        if tf == "D1":
            for cf in talib.get_function_groups()["Pattern Recognition"]: Rg["CDL:" + cf[3:]] = np.sign(getattr(talib, cf)(o, h, l, c)).astype(np.int64)
        for nm, sig in Rg.items():
            for filt in (("ohne",) if nm.startswith("CDL:") else ("ohne", "HTF")):
                s_ = sig if filt == "ohne" else np.where(sig == trend, sig, 0).astype(np.int64)
                if (s_ != 0).sum() < 30: continue
                z = auswerten(m, tf, nm, filt, B, engine(o, h, l, c, s_, sd, 0.0, nul, nul, HALT[tf], keine), nights, gr)
                if z: ERG.append(z)
    q(f"  {m}: {len(ERG) - n0} Varianten ausgewertet (gesamt {len(ERG)})")
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); M = len(E)
E["bh"] = E.p <= 0.05 * (np.arange(M) + 1) / M; E["bh"] = E.bh[::-1].cummax()[::-1]
E["ok"] = E.bh & (E.pfP > 1.10) & (E.mP > 0) & (E.p2 > 1.0) & (E.nP >= 30)
q(f"\nr878{TAG} (Halten {HALT}) - {M} Varianten ausgewertet | p < 0,01 im Lernen: {(E.p < 0.01).sum()} (Zufall erwartet ~{0.01 * M:.0f}) | BH-FDR q 0,05: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  Markt   TF  Regel            Filter | Lernen n  PF    p        | Pruefen n  PF   Mittel%  dopp.K | Tr/Wo | BH ok")
for r in E.head(40).itertuples():
    q(f"  {r.m:7s} {r.tf} {r.r:18s} {r.f:4s} | {r.nL:5d} {r.pfL:5.2f} {r.p:.2e} | {r.nP:5d} {r.pfP:5.2f} {r.mP:+.4f} {r.p2:5.2f} | {r.proWoche:4.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
q("\n  Nur Lernen p < 0,01: davon im Pruefen PF > 1: " + (f"{(E[E.p < 0.01].pfP > 1).mean():.0%}" if (E.p < 0.01).any() else "-") + f" | alle Varianten: {(E.pfP > 1).mean():.0%}")
q("\n  Je Regel/TF (Pruefen, ueber Maerkte, ohne Filter): Anteil PF > 1 | Median PF  - beste 15")
g = E[E.f == "ohne"].groupby(["r", "tf"]).agg(anteil=("pfP", lambda x: (x > 1).mean()), med=("pfP", "median"), n=("pfP", "size")).sort_values("med", ascending=False)
for (rn, tf), r in g.head(15).iterrows(): q(f"    {rn:18s} {tf}: {r.anteil:4.0%} von {r.n:3.0f} Maerkten | Median PF {r.med:.2f}")
E.to_csv(f"r878{TAG}_ergebnis.csv", index=False); open(f"r878{TAG}_log.txt", "w").write("\n".join(LOG) + "\n")
