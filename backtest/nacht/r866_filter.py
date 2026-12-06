# r866: Indikator-/HTF-Filter fuer die bestehenden FTMO-Bots (ORB, Gold-Nacht, BTC T1/T2). Vorab r866_vorab.json (Commit 63e19e8).
# Aufruf: cd backtest/nacht && python3 r866_filter.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
def ny_idx(t): return pd.to_datetime(t, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
def parq(m):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(m))]).drop_duplicates("t").sort_values("t"); return K[["t", "o", "h", "l", "c"]].reset_index(drop=True)
def btc():
    T = []
    for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
        if int(f[-11:-7]) < 2018: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    return pd.concat(T).drop_duplicates("t").sort_values("t").reset_index(drop=True)
def wilder(x, n):
    out = np.full(len(x), np.nan); s = np.nan
    for i in range(len(x)):
        if np.isnan(x[i]): continue
        s = x[i] if np.isnan(s) else s + (x[i] - s) / n; out[i] = s
    return out
def merkmale(K, ny, sig, wochenende):
    """sig: DataFrame tag, d, ie (Einstiegs-Index). Gibt je Signal die Filter-Vorzeichen (Richtung) bzw. Bedingungen (Regime)."""
    o, h, l, c = (K[x].to_numpy() for x in "ohlc"); td = (ny + pd.Timedelta(hours=6)).normalize()
    D = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}, index=td).groupby(level=0).agg(O=("o", "first"), H=("h", "max"), L=("l", "min"), C=("c", "last"), n=("c", "size"))
    D = D[D.n > 300] if not wochenende else D[D.n > 600]
    if not wochenende: D = D[D.index.day_of_week < 5]
    C_, H_, L_ = D.C.values, D.H.values, D.L.values
    tr = np.r_[np.nan, np.maximum(H_[1:] - L_[1:], np.maximum(abs(H_[1:] - C_[:-1]), abs(L_[1:] - C_[:-1])))]
    up, dn = np.r_[np.nan, H_[1:] - H_[:-1]], np.r_[np.nan, L_[:-1] - L_[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0); pdm[0] = mdm[0] = np.nan
    atr14 = wilder(tr, 14); pdi = 100 * wilder(pdm, 14) / atr14; mdi = 100 * wilder(mdm, 14) / atr14
    dx = 100 * abs(pdi - mdi) / (pdi + mdi); adx = wilder(dx, 14)
    dC = np.r_[np.nan, np.diff(C_)]; g = wilder(np.where(dC > 0, dC, 0.0) * np.where(np.isnan(dC), np.nan, 1), 14); v = wilder(np.where(dC < 0, -dC, 0.0) * np.where(np.isnan(dC), np.nan, 1), 14)
    rsi = 100 - 100 / (1 + g / v)
    S = pd.Series(C_, index=D.index); ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
    macd = ema(S, 12) - ema(S, 26); hist = macd - ema(macd, 9)
    TRs = pd.Series(tr, index=D.index)
    chop = 100 * np.log10(TRs.rolling(14).sum() / (D.H.rolling(14).max() - D.L.rolling(14).min())) / np.log10(14)
    F = pd.DataFrame(index=D.index)
    F["D1"] = np.sign(S - S.rolling(20).mean()); F["D2"] = np.sign(S - S.rolling(50).mean()); F["D3"] = np.sign(S - S.rolling(200).mean())
    F["D4"] = np.sign(S.rolling(20).mean() - S.rolling(50).mean()); F["D5"] = np.sign(D.C - D.O); F["D6"] = np.sign(rsi - 50)
    F["rsi"] = rsi; F["D8"] = np.sign(S - (D.H.rolling(20).max() + D.L.rolling(20).min()) / 2); F["D9"] = np.sign(hist)
    F["adx"] = adx; F["vr"] = TRs.rolling(14).mean() / TRs.rolling(100).mean(); F["chop"] = chop; F["Cv"] = S
    F = F.shift(1)                                                              # nur bis zum Vortag
    wk = D.index.to_period("W-FRI"); W = D.groupby(wk).agg(O=("O", "first"), C=("C", "last"))
    Wf = pd.DataFrame({"W1": np.sign(W.C - W.C.rolling(10).mean()), "W2": np.sign(W.C - W.O)}, index=W.index).shift(1)   # nur bis zur Vorwoche
    cs = pd.Series(c, index=ny)
    hs = {}
    for nm, fr in (("H1", "1h"), ("H4", "4h")):
        x = cs.resample(fr).last().dropna(); e20 = x.ewm(span=20, adjust=False).mean(); e20.index = e20.index + pd.Timedelta(fr); hs[nm] = e20  # Index = Ende der Kerze
    out = []
    for r in sig.itertuples():
        if r.tag not in F.index: out.append({}); continue
        f = F.loc[r.tag]; te = ny[r.ie]; pe = o[r.ie]; z = {}
        for k in ("D1", "D2", "D3", "D4", "D5", "D6", "D8", "D9"): z[k] = f[k]
        z["D7"] = np.nan if np.isnan(f.rsi) else (-r.d if (r.d == 1 and f.rsi > 70) or (r.d == -1 and f.rsi < 30) else r.d)
        w = r.tag.to_period("W-FRI"); z["W1"], z["W2"] = (Wf.loc[w, "W1"], Wf.loc[w, "W2"]) if w in Wf.index else (np.nan, np.nan)
        for nm, e20 in hs.items():
            j = e20.index.searchsorted(te, side="right") - 1; z[nm] = np.sign(pe - e20.iloc[j]) if j >= 20 else np.nan
        z["G1"] = np.sign(pe - f.Cv)
        z["R1"] = f.adx > 25 if np.isfinite(f.adx) else np.nan; z["R2"] = f.adx < 20 if np.isfinite(f.adx) else np.nan
        z["R3"] = f.vr > 1 if np.isfinite(f.vr) else np.nan; z["R4"] = f.vr < 1 if np.isfinite(f.vr) else np.nan
        z["R5"] = f.chop < 50 if np.isfinite(f.chop) else np.nan; z["R6"] = f.chop > 61.8 if np.isfinite(f.chop) else np.nan
        out.append(z)
    return pd.DataFrame(out, index=sig.index)
RICHT = ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "W1", "W2", "H1", "H4", "G1"]; REG = ["R1", "R2", "R3", "R4", "R5", "R6"]
BOTS = {}
# ---------------- ORB (NQ)
K = parq("/home/user/btc/databento/NQ_1m/*.parquet"); ny = ny_idx(K.t.to_numpy()); mi = (ny.hour * 60 + ny.minute).to_numpy()
Rorb = pd.read_parquet("r860_R.parquet")[0.05].dropna(); o_ = K.o.to_numpy(); c_ = K.c.to_numpy(); dat = ny.normalize()
S = []
for tag in Rorb.index:
    a = ny.searchsorted(tag + pd.Timedelta(hours=9, minutes=30)); b = ny.searchsorted(tag + pd.Timedelta(hours=9, minutes=35))
    if a >= len(ny) or mi[a] != 570 or b >= len(ny) or mi[b] != 575: continue
    body = c_[b - 1] - o_[a]
    if body != 0: S.append(dict(tag=tag, d=int(np.sign(body)), ie=b, R=Rorb[tag]))
sig = pd.DataFrame(S); BOTS["ORB"] = (pd.concat([sig, merkmale(K, ny, sig, False)], axis=1), 2017)
q(f"r866 - ORB: {len(sig)} Trades (von {len(Rorb)})")
# ---------------- Gold-Nacht
K = parq("/home/user/btc/histdata/XAUUSD_1m/*.parquet"); ny = ny_idx(K.t.to_numpy()); Rg = pd.read_parquet("r849_gold.parquet")["GNF|Basis"]
o_ = K.o.to_numpy(); c_ = K.c.to_numpy(); S = []
for tag, R in Rg.items():
    i20 = ny.searchsorted(tag - pd.Timedelta(hours=4)); ie = ny.searchsorted(tag + pd.Timedelta(hours=8, minutes=20))
    if ie >= len(ny) or (ny[ie] - (tag + pd.Timedelta(hours=8, minutes=20))) > pd.Timedelta(minutes=5): continue
    S.append(dict(tag=tag, d=int(np.sign(c_[ie - 1] - o_[i20])), ie=ie, R=R))
sig = pd.DataFrame(S); BOTS["GOLD"] = (pd.concat([sig, merkmale(K, ny, sig, False)], axis=1), 2017)
q(f"  GOLD: {len(sig)} Trades")
# ---------------- BTC T1/T2
K = btc(); ny = ny_idx(K.t.to_numpy()); Rb = pd.read_parquet("r855_R.parquet"); o_ = K.o.to_numpy(); c_ = K.c.to_numpy()
S1, S2 = [], []
for tag, row in Rb.iterrows():
    i830 = ny.searchsorted(tag + pd.Timedelta(hours=8, minutes=30)); ie = ny.searchsorted(tag + pd.Timedelta(hours=11))
    if ie >= len(ny) or (ny[ie] - (tag + pd.Timedelta(hours=11))) > pd.Timedelta(minutes=5): continue
    d = int(np.sign(c_[ie - 1] - o_[i830]))
    if np.isfinite(row["T1|L20"]): S1.append(dict(tag=tag, d=d, ie=ie, R=row["T1|L20"]))
    if np.isfinite(row["T2|Basis"]): S2.append(dict(tag=tag, d=d, ie=ie, R=row["T2|Basis"]))
for nm, S in (("BTC_T1", S1), ("BTC_T2", S2)):
    sig = pd.DataFrame(S); BOTS[nm] = (pd.concat([sig, merkmale(K, ny, sig, True)], axis=1), 2022); q(f"  {nm}: {len(sig)} Trades")
# ---------------- Auswertung
ERG = []
for bot, (X, gr) in BOTS.items():
    L = (X.tag.dt.year <= gr) & ((X.tag.dt.year >= 2019) if bot.startswith("BTC") else True); P = X.tag.dt.year > gr
    for f in RICHT + REG:
        ag = (X[f] == X.d) if f in RICHT else (X[f] == True)
        bek = X[f].notna() & ((X[f] != 0) if f in RICHT else True)
        ag = ag & bek; di = bek & ~ag
        a1, b1 = X.R[L & ag], X.R[L & di]
        if min(len(a1), len(b1)) < 30: continue
        t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1))
        a2, b2 = X.R[P & ag], X.R[P & di]; w = X.R * np.where(ag, 1.5, np.where(di, 0.5, 1.0))
        sh = lambda x: x.mean() / x.std()
        ERG.append(dict(bot=bot, f=f, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=a2.mean(), mD2=b2.mean(), nA2=len(a2), nD2=len(b2),
                        sh0=sh(X.R[P]), shW=sh(w[P]), pf0=pf(X.R[P]), pfH=pf(X.R[P & (ag | ~bek)]), s0=X.R[P].sum(), sH=X.R[P & (ag | ~bek)].sum(), sW=w[P].sum(),
                        pfH_L=pf(X.R[L & (ag | ~bek)]), pf0_L=pf(X.R[L])))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]
E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"\n  {m} Hypothesen (je Gruppe n >= 30 im Lernen). BH-FDR q 0,10: {E.bh.sum()} | davon im Pruefen bestaetigt: {E.ok.sum()}")
q("  bot     filt  Lernen: n zu/gegen  R zu / gegen    p     | Pruefen: R zu / gegen (n)        | Sharpe Basis/Gewicht | PF Basis/hart | Summe Basis/hart/Gewicht | BH ok")
for r in E.head(25).itertuples():
    q(f"  {r.bot:7s} {r.f:4s}  {r.nA:4d}/{r.nD:4d}  {r.mA:+.3f}/{r.mD:+.3f}  {r.p:.4f} | {r.mA2:+.3f}/{r.mD2:+.3f} ({r.nA2}/{r.nD2}) | {r.sh0:.3f}/{r.shW:.3f} | {r.pf0:.2f}/{r.pfH:.2f} | "
      f"{r.s0:+6.1f}/{r.sH:+6.1f}/{r.sW:+6.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
E.to_csv("r866_ergebnis.csv", index=False)
pd.concat([X.assign(bot=b) for b, (X, _) in BOTS.items()]).to_parquet("r866_trades.parquet")
open("r866_log.txt", "w").write("\n".join(LOG) + "\n")
