# Runde 72: Indikatoren aus Optimus-Futures-Artikel, die noch nicht getestet waren:
#  Stochastik-Kreuz (14,3) unter 20 / ueber 80 | RSI-Failure-Swing | RSI-Divergenz | MACD-Divergenz | MFI(14) < 20 / > 80 | Ichimoku-Wolkenausbruch |
#  Fibonacci-61,8-%-Ruecksetzer (Limit) | Bollinger-Squeeze-Ausbruch | Bollinger im Trend (unteres Band kaufen, Ziel Mitte).
# Zeitrahmen 5m / 15m / 60m, Einstieg zum Kerzenschluss (Fibonacci per Limit), Stop 1 ATR(14) bzw. Struktur, Ziele 1R/2R/3R bzw. indikator-eigen,
# Filter: keiner / Trend >= 2 / 60m-EMA20. Handel 03:00-15:00 NY. Robust = PF >= 1,25 und jedes Jahr 2022-25 PF >= 1,0, >= 100 Trades.
import sys, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, lib
from trend5 import trend_minute
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def rsi(c, n=14):
    dd = np.diff(c, prepend=c[0]); u = pd.Series(np.maximum(dd, 0)).ewm(alpha=1 / n, adjust=False).mean(); w = pd.Series(np.maximum(-dd, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + u / w.replace(0, np.nan))).to_numpy()
rows = []; SPEICHER = {}
def speichern(m, name, tr):
    R = tr.R.to_numpy(); y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy(); jp = [scalp.pf(R[y == j]) for j in (2022, 2023, 2024, 2025)]
    rows.append(dict(m=m, strategie=name, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_min_jahr=np.nanmin(jp)))
    if scalp.pf(R) >= 1.2: SPEICHER[(m, name)] = tr[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); minst = 3 * (2 * tick * pv + 1.24) / pv
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tt1 = trend_minute(m)
    k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e6 = ema(k6.c.to_numpy(), 20)
    for tfm in (5, 15, 60):
        k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), nymin=("nymin", "first")).reset_index(drop=True)
        o, h, l, c, v = (k[x].to_numpy(float) for x in "ohlcv"); n = len(c); tz = (k.t.to_numpy() + 60 * tfm).astype(np.int64); knm = k.nymin.to_numpy()
        pc = np.r_[c[0], c[:-1]]; atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        tv = tt1.reindex(tz).fillna(0).to_numpy(); ix = np.searchsorted(k6.tz.to_numpy(), tz, side="right") - 1; tr60 = np.where(ix >= 0, np.sign(k6.c.to_numpy()[np.maximum(ix, 0)] - e6[np.maximum(ix, 0)]), 0)
        zeit = (knm >= 180) & (knm < 900)
        S = {}
        # Stochastik
        ll14 = pd.Series(l).rolling(14).min().to_numpy(); hh14 = pd.Series(h).rolling(14).max().to_numpy()
        K = pd.Series(100 * (c - ll14) / np.where(hh14 - ll14 > 0, hh14 - ll14, np.nan)).rolling(3).mean().to_numpy(); Dd = pd.Series(K).rolling(3).mean().to_numpy()
        cu = (K > Dd) & (np.r_[np.nan, K[:-1]] <= np.r_[np.nan, Dd[:-1]]); cd_ = (K < Dd) & (np.r_[np.nan, K[:-1]] >= np.r_[np.nan, Dd[:-1]])
        S["Stochastik-Kreuz 20/80"] = (cu & (K < 20), cd_ & (K > 80))
        # RSI Failure Swing: RSI < 30, zurueck > 30, dann ueber das Zwischenhoch des RSI
        r = rsi(c); fsL = np.zeros(n, bool); fsS = np.zeros(n, bool); st_ = 0; zh = 0.0
        for i in range(1, n):
            if r[i] < 30: st_ = 1; zh = 0.0
            elif st_ == 1 and r[i] >= 30: st_ = 2; zh = r[i]
            elif st_ == 2:
                zh = max(zh, r[i - 1]) if r[i - 1] >= 30 else zh
                if r[i] > zh and r[i - 1] <= zh: fsL[i] = True; st_ = 0
        st_ = 0; zt = 100.0
        for i in range(1, n):
            if r[i] > 70: st_ = 1; zt = 100.0
            elif st_ == 1 and r[i] <= 70: st_ = 2; zt = r[i]
            elif st_ == 2:
                zt = min(zt, r[i - 1]) if r[i - 1] <= 70 else zt
                if r[i] < zt and r[i - 1] >= zt: fsS[i] = True; st_ = 0
        S["RSI-Failure-Swing"] = (fsL, fsS)
        # Divergenzen (Pivot-Tiefs/Hochs, Abstand 5-40 Kerzen): RSI und MACD-Histogramm
        mh = ema(c, 12) - ema(c, 26); mh = mh - ema(mh, 9)
        P = 3; piv_l = [i for i in range(P, n - P) if l[i] == l[i - P:i + P + 1].min()]; piv_h = [i for i in range(P, n - P) if h[i] == h[i - P:i + P + 1].max()]
        for nm_, osc in (("RSI-Divergenz", r), ("MACD-Divergenz", mh)):
            dL = np.zeros(n, bool); dS = np.zeros(n, bool)
            for a_, b_ in zip(piv_l[:-1], piv_l[1:]):
                if 5 <= b_ - a_ <= 40 and l[b_] < l[a_] and osc[b_] > osc[a_] and b_ + P < n: dL[b_ + P] = True
            for a_, b_ in zip(piv_h[:-1], piv_h[1:]):
                if 5 <= b_ - a_ <= 40 and h[b_] > h[a_] and osc[b_] < osc[a_] and b_ + P < n: dS[b_ + P] = True
            S[nm_] = (dL, dS)
        # MFI
        tp = (h + l + c) / 3; mf = tp * v; up_ = np.where(tp > np.r_[tp[0], tp[:-1]], mf, 0); dn_ = np.where(tp < np.r_[tp[0], tp[:-1]], mf, 0)
        mfi = 100 - 100 / (1 + pd.Series(up_).rolling(14).sum().to_numpy() / np.where(pd.Series(dn_).rolling(14).sum().to_numpy() > 0, pd.Series(dn_).rolling(14).sum().to_numpy(), np.nan))
        pm = np.r_[np.nan, mfi[:-1]]
        S["MFI 20/80 (Umkehr zurueck)"] = ((pm < 20) & (mfi >= 20), (pm > 80) & (mfi <= 80))
        # Ichimoku (9/26/52), Wolke 26 vorverschoben
        tenkan = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()) / 2; kijun = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()) / 2
        spA = ((tenkan + kijun) / 2).shift(26).to_numpy(); spB = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
        top = np.fmax(spA, spB); bot = np.fmin(spA, spB)
        S["Ichimoku-Wolkenausbruch"] = ((c > top) & (np.r_[np.nan, c[:-1]] <= np.r_[np.nan, top[:-1]]), (c < bot) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, bot[:-1]]))
        # Bollinger
        mid = pd.Series(c).rolling(20).mean().to_numpy(); sd = pd.Series(c).rolling(20).std().to_numpy(); ub = mid + 2 * sd; lb = mid - 2 * sd
        bw = (ub - lb) / mid; sq = bw <= pd.Series(bw).rolling(120).quantile(0.1).to_numpy()
        sqp = np.r_[False, sq[:-1]]
        S["Bollinger-Squeeze-Ausbruch"] = (sqp & (c > ub), sqp & (c < lb))
        e50 = ema(c, 50)
        S["Bollinger im Trend (Band beruehrt, zurueck ins Band)"] = ((c > e50) & (np.r_[np.nan, l[:-1]] <= np.r_[np.nan, lb[:-1]]) & (c > lb) & (c > o),
                                                                      (c < e50) & (np.r_[np.nan, h[:-1]] >= np.r_[np.nan, ub[:-1]]) & (c < ub) & (c < o))
        for sn, (sL, sS) in S.items():
            sL = np.nan_to_num(sL).astype(bool) & zeit; sS = np.nan_to_num(sS).astype(bool) & zeit
            j = np.flatnonzero(sL | sS); dr = np.where(sL[j], 1, -1)
            if len(j) < 100: continue
            bb = sn.startswith("Bollinger im Trend")
            stop = np.where(bb, np.where(dr == 1, c[j] - np.minimum(l[j], np.r_[np.nan, l[:-1]][j]), np.maximum(h[j], np.r_[np.nan, h[:-1]][j]) - c[j]) + 2 * tick, atr[j])
            zmid = np.abs(mid[j] - c[j])
            for (fn, fa), zn in itertools.product((("-", np.ones(len(j), bool)), ("Trend >= 2", dr * tv[j] >= 2), ("60m-EMA20", tr60[j] == dr)),
                                                  ("1R", "2R", "3R") + (("Ziel BB-Mitte",) if bb else ())):
                mk = fa & (stop >= minst) & np.isfinite(stop)
                if mk.sum() < 100: continue
                ziel = zmid[mk] if zn == "Ziel BB-Mitte" else float(zn[0]) * stop[mk]
                a = pd.DataFrame({"t": tz[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": stop[mk], "ziel": ziel, "bis": 0})
                trd = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                if len(trd) >= 100: speichern(m, f"{sn} | {tfm}m | {fn} | {zn}", trd)
        # Fibonacci-61,8-Ruecksetzer: Swing (Pivot-Tief -> Pivot-Hoch, >= 1,5 ATR), Limit bei 61,8 %, Stop unter 100 %, Ziel Swing-Hoch; 30 Kerzen gueltig
        E = []
        pl_set = set(piv_l)
        for b_ in piv_h:
            prev = [a_ for a_ in piv_l if a_ < b_ and b_ - a_ <= 30]
            if not prev: continue
            a_ = prev[-1]; sw = h[b_] - l[a_]
            if sw < 1.5 * atr[b_] or b_ + P >= n: continue
            px = h[b_] - 0.618 * sw; E.append((b_ + P, 1, px, px - l[a_] + tick, h[b_] - px, tz[min(b_ + P + 30, n - 1)]))
        for b_ in piv_l:
            prev = [a_ for a_ in piv_h if a_ < b_ and b_ - a_ <= 30]
            if not prev: continue
            a_ = prev[-1]; sw = h[a_] - l[b_]
            if sw < 1.5 * atr[b_] or b_ + P >= n: continue
            px = l[b_] + 0.618 * sw; E.append((b_ + P, -1, px, h[a_] - px + tick, px - l[b_], tz[min(b_ + P + 30, n - 1)]))
        if E:
            E = np.array(E); jj = E[:, 0].astype(int); dr = E[:, 1].astype(int); zeitF = zeit[jj]
            for fn, fa in (("-", np.ones(len(jj), bool)), ("Trend >= 2", dr * tv[jj] >= 2), ("60m-EMA20", tr60[jj] == dr)):
                mk = fa & zeitF & (E[:, 3] >= minst)
                if mk.sum() < 100: continue
                a = pd.DataFrame({"t": tz[jj][mk], "dir": dr[mk], "typ": 1, "px": E[mk, 2], "stop": E[mk, 3], "ziel": E[mk, 4], "bis": E[mk, 5].astype(np.int64)})
                trd = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                if len(trd) >= 100: speichern(m, f"Fibonacci 61,8 % Ruecksetzer (Limit) | {tfm}m | {fn} | Ziel Swing-Extrem", trd)
        print(m, tfm, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r72.pkl"); pickle.dump(SPEICHER, open("nacht/r72_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 90); pd.set_option("display.max_rows", 200); F = lambda v: f"{v:.2f}"
e["idee"] = e.strategie.str.split(" \\|").str[0]
print(f"\n{len(e)} Kombis\n== je Indikator: Median-PF, bester PF, Anzahl robust")
print(e.groupby("idee").agg(pf_median=("pf", "median"), pf_max=("pf", "max"), robust=("pf_min_jahr", lambda s: ((s >= 1.0) & (e.loc[s.index, "pf"] >= 1.25)).sum())).sort_values("pf_median", ascending=False).to_string(float_format=F))
r = e[(e.pf >= 1.25) & (e.pf_min_jahr >= 1.0)].sort_values("pf", ascending=False)
print(f"\n== robust: {len(r)}"); print(r.head(40).to_string(index=False, float_format=F))
