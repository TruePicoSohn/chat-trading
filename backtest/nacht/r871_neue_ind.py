# r871: neue/seltenere Indikatoren (Tag, nur bis Vortag) als Hilfe fuer ORB, GOLD, BTC_T1, BTC_T2. Vorab r871_vorab.json (Commit a76a866).
# Aufruf: cd backtest/nacht && python3 r871_neue_ind.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def tageskerzen(t, o, h, l, c, wochenende):
    ny = pd.to_datetime(t, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); td = (ny + pd.Timedelta(hours=6)).normalize()
    D = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=td).groupby(level=0).agg(O=("o", "first"), H=("h", "max"), L=("l", "min"), C=("c", "last"), n=("c", "size"))
    D = D[D.n > (600 if wochenende else 300)]
    return D if wochenende else D[D.index.day_of_week < 5]
def lade(m):
    if m == "BTC":
        T = []
        for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
            if int(f[-11:-7]) < 2018: continue
            z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
            d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
        K = pd.concat(T)
    else:
        K = pd.concat([pd.read_parquet(f, columns=["t", "o", "h", "l", "c"]) for f in sorted(glob.glob({"NQ": "/home/user/btc/databento/NQ_1m/*.parquet", "GOLD": "/home/user/btc/histdata/XAUUSD_1m/*.parquet"}[m]))])
    K = K.drop_duplicates("t").sort_values("t"); return tageskerzen(K.t.to_numpy(), *(K[x].to_numpy() for x in "ohlc"), m == "BTC")
def hurst(x):
    x = np.asarray(x); r = np.diff(np.log(x)); out = []
    for n in (10, 20, 50):
        k = len(r) // n; rs = []
        for i in range(k):
            s = r[i * n:(i + 1) * n]; z = np.cumsum(s - s.mean()); sd = s.std()
            if sd > 0: rs.append((z.max() - z.min()) / sd)
        out.append((np.log(n), np.log(np.mean(rs))))
    a = np.array(out); return np.polyfit(a[:, 0], a[:, 1], 1)[0]
def merkmale(D):
    C, H, L = D.C, D.H, D.L; F = pd.DataFrame(index=D.index)
    er = (C - C.shift(10)).abs() / C.diff().abs().rolling(10).sum(); F["er"] = er
    F["hu"] = C.rolling(101).apply(hurst, raw=True)
    tr = pd.concat([H - L, (H - C.shift()).abs(), (L - C.shift()).abs()], axis=1).max(axis=1); atr20 = tr.rolling(20).mean()
    m20, s20 = C.rolling(20).mean(), C.rolling(20).std(); F["sq"] = ((m20 + 2 * s20) < (m20 + 1.5 * atr20)) & ((m20 - 2 * s20) > (m20 - 1.5 * atr20))
    F["sq_aus"] = F.sq.shift(1).fillna(False).astype(bool) & ~F.sq
    hh = C.rolling(14).max(); dd = 100 * (C - hh) / hh; ui = np.sqrt((dd ** 2).rolling(14).mean()); F["ul"] = ui > ui.rolling(100).median()
    rv = np.log(C).diff().rolling(20).std(); F["vp"] = rv.rolling(252).rank(pct=True) > 0.8
    up = 25 - (H.rolling(26).apply(lambda x: 25 - np.argmax(x), raw=True)); dn = 25 - (L.rolling(26).apply(lambda x: 25 - np.argmin(x), raw=True))
    F["N7"] = np.sign(up - dn)                                                                       # Aroon-Osz = AroonUp - AroonDown (up/dn = 25 - Tage seit Hoch/Tief)
    vp_, vm_ = (H - L.shift()).abs().rolling(14).sum(), (L - H.shift()).abs().rolling(14).sum(); F["N8"] = np.sign(vp_ - vm_)
    mn, mx = L.rolling(10).min(), H.rolling(10).max(); v = (2 * (((H + L) / 2 - mn) / (mx - mn).replace(0, np.nan)) - 1).clip(-0.999, 0.999)
    F["N9"] = np.sign(np.log((1 + v) / (1 - v)).ewm(alpha=0.5, adjust=False).mean())
    ch = (C - C.shift(10)).abs(); vol = C.diff().abs().rolling(10).sum(); sc = (ch / vol * (2 / 3 - 2 / 31) + 2 / 31) ** 2; kama = np.full(len(C), np.nan); cv = C.values; scv = sc.values
    for i in range(len(C)):
        if np.isnan(scv[i]): continue
        kama[i] = cv[i] if np.isnan(kama[i - 1]) else kama[i - 1] + scv[i] * (cv[i] - kama[i - 1])
    F["N10"] = np.sign(pd.Series(kama, index=C.index).diff())
    d1 = C.diff(); g = d1.clip(lower=0).ewm(alpha=1 / 3, adjust=False).mean(); v_ = (-d1.clip(upper=0)).ewm(alpha=1 / 3, adjust=False).mean(); rsi3 = 100 - 100 / (1 + g / v_)
    st = np.zeros(len(C)); dv = d1.values
    for i in range(1, len(C)): st[i] = (st[i - 1] + 1 if st[i - 1] > 0 else 1) if dv[i] > 0 else ((st[i - 1] - 1 if st[i - 1] < 0 else -1) if dv[i] < 0 else 0)
    S = pd.Series(st, index=C.index); gs = S.diff().clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); vs = (-S.diff().clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    rsis = 100 - 100 / (1 + gs / vs.replace(0, np.nan)); pr = C.pct_change().rolling(100).rank(pct=True) * 100; F["crsi"] = (rsi3 + rsis + pr) / 3
    F["z"] = (C - m20) / s20
    F["N14"] = np.sign(C.rolling(20).apply(lambda x: np.polyfit(np.arange(20), x, 1)[0], raw=True))
    F["pos55"] = (C - L.rolling(55).min()) / (H.rolling(55).max() - L.rolling(55).min())
    return F.shift(1)                                                                                 # nur bis Vortag
X = pd.read_parquet("r866_trades.parquet"); MK = {"ORB": "NQ", "GOLD": "GOLD", "BTC_T1": "BTC", "BTC_T2": "BTC"}; GR = {"ORB": 2017, "GOLD": 2017, "BTC_T1": 2022, "BTC_T2": 2022}
FM = {m: merkmale(lade(m)) for m in ("NQ", "GOLD", "BTC")}; q("r871 - Merkmale berechnet")
ERG = []
for bot, B in X.groupby("bot"):
    B = B.set_index("tag"); F = FM[MK[bot]].reindex(B.index); d = B.d
    Z = {"N1": F.er > 0.3, "N2": F.er < 0.15, "N3": F.hu > 0.55, "N4": F.hu < 0.45, "N5": F.sq == True, "N6": F.sq_aus == True, "N12": F.ul == True, "N16": F.vp == True,
         "N7": F.N7 == d, "N8": F.N8 == d, "N9": F.N9 == d, "N10": F.N10 == d, "N11": ((d == 1) & (F.crsi < 30)) | ((d == -1) & (F.crsi > 70)),
         "N13": F.z * d < -1, "N14": F.N14 == d, "N15": ((d == 1) & (F.pos55 > 0.8)) | ((d == -1) & (F.pos55 < 0.2))}
    Z["NK"] = sum(Z[k].astype(int) for k in ("N7", "N8", "N9", "N10", "N14", "N15")) >= 5
    y = B.index.year; gr = GR[bot]; L = (y <= gr) & ((y >= 2019) if bot.startswith("BTC") else True); P = y > gr
    for f, ag in Z.items():
        ag = ag.fillna(False).astype(bool).values; a1, b1 = B.R[L & ag], B.R[L & ~ag]
        if min(len(a1), len(b1)) < 30: continue
        t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
        ERG.append(dict(bot=bot, f=f, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(), nA2=(P & ag).sum(),
                        sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag]), s0=B.R[P].sum(), sH=B.R[P & ag].sum(), sW=w[P].sum()))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"r871 - {m} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  bot     filt  Lernen n zu/rest  R zu/rest      p      | Pruefen R zu/rest (n zu) | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.head(20).itertuples():
    q(f"  {r.bot:7s} {r.f:4s}  {r.nA:4d}/{r.nD:4d}  {r.mA:+.3f}/{r.mD:+.3f}  {r.p:.5f} | {r.mA2:+.3f}/{r.mD2:+.3f} ({r.nA2}) | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
      f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
E.to_csv("r871_ergebnis.csv", index=False); open("r871_log.txt", "w").write("\n".join(LOG) + "\n")
