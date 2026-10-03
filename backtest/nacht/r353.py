# Runde 353: INDIKATOR-SCALPS AUF TICK-/RANGE-/RENKO-CHARTS, ALLE HANDELSZEITEN (Nutzer: alle Indikatoren auf allen Charts und Zeiten). Echte MNQ-Ticks 01-09/2026.
# Indikatoren werden AUF DEN KERZEN des jeweiligen Charts berechnet (je Sitzung neu): EMA20-Ruecksetzer, VWAP-Band 2s/3s Fade/Ausbruch, VWAP-Kreuz, RSI2, Bollinger Fade/Ausbruch,
# Innenstab, Momentum-Kerze mit/Fade, 3 Kerzen mit/Fade, Runde 100er Fade, 15-Kerzen-Sweep, Donchian 20 mit/Fade, Engulfing, EMA9/20-Kreuz. Filter: ohne / 60m-Trend / 15m-EMA20 (aus 1m).
# Einstieg erster Tick nach Kerzenschluss, Ziel/Stop tick-genau (5 Klammern), 1 Position je Regel, MNQ 1,24 Pkt + Schlupf; Muenze je Regel. Lernen 2/3 der Tage, Test 1/3.
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, bib
from footprint import kerzen_ci, kerzen_t
TK = 0.25
src = open("nacht/r349.py").read(); exec("@numba.njit\ndef ci_range(" + src.split("@numba.njit\ndef ci_range(")[1].split("def kerzen_ci(")[0])
exec("@numba.njit\ndef tick_tag(" + open("nacht/r344b.py").read().split("@numba.njit\ndef tick_tag(")[1].split("tsec = d.t.to_numpy()")[0])
T, KOM = 0.25, 1.24; TK = 0.25
d1 = markt.lade("MNQ"); TT = pd.Series(bib.trend_minute("MNQ").reindex(d1.t + 60).fillna(0).to_numpy(), index=(d1.t + 60).to_numpy()); TT = TT[~TT.index.duplicated()]
k15 = (d1.t.to_numpy() + 60) % 900 == 0; c15 = pd.Series(np.where(k15, d1.c.to_numpy(), np.nan))
e15 = c15.dropna().ewm(span=20, adjust=False).mean().reindex(c15.index).ffill().to_numpy(); S15 = pd.Series(np.sign(c15.ffill().to_numpy() - e15), index=(d1.t + 60).to_numpy()); S15 = S15[~S15.index.duplicated()]
def signale(K):
    O, H, L, C, V = K["O"], K["H"], K["L"], K["C"], np.maximum(K["V"], 1); s = pd.Series(C); ema = lambda n: s.ewm(span=n, adjust=False).mean().to_numpy()
    e9, e20, e50 = ema(9), ema(20), ema(50); tp = (H + L + C) / 3; vw = np.cumsum(tp * V) / np.cumsum(V); vsd = np.sqrt(np.maximum(np.cumsum(tp ** 2 * V) / np.cumsum(V) - vw ** 2, 0))
    rng = H - L; arng = pd.Series(rng).rolling(20).mean().to_numpy(); dl = s.diff(); up = dl.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-dl.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    rsi2 = (100 - 100 / (1 + up / dn.replace(0, 1e-9))).to_numpy(); bm = s.rolling(20).mean().to_numpy(); bs = s.rolling(20).std().to_numpy()
    hh20 = pd.Series(H).rolling(20).max().shift(1).to_numpy(); ll20 = pd.Series(L).rolling(20).min().shift(1).to_numpy(); hh15 = pd.Series(H).rolling(15).max().shift(1).to_numpy(); ll15 = pd.Series(L).rolling(15).min().shift(1).to_numpy()
    sh = lambda a: np.r_[np.nan, a[:-1]]; Hs, Ls, Cs, Os = sh(H), sh(L), sh(C), sh(O); H2, L2, Os2, Cs2 = sh(Hs), sh(Ls), sh(Os), sh(Cs); vws = sh(vw); e9s, e20s = sh(e9), sh(e20)
    g = lambda a, b: np.where(a, 1, np.where(b, -1, 0)).astype(np.int8); rund = np.floor(C / 100) != np.floor(Cs / 100)
    return {"EMA20-Ruecksetzer": g((e20 > e50) & (L <= e20) & (C > e20), (e20 < e50) & (H >= e20) & (C < e20)), "VWAP-Band 2s Fade": g(C < vw - 2 * vsd, C > vw + 2 * vsd),
            "VWAP-Band 3s Fade": g(C < vw - 3 * vsd, C > vw + 3 * vsd), "VWAP-Band 2s Ausbruch": g(C > vw + 2 * vsd, C < vw - 2 * vsd), "VWAP-Kreuz": g((C > vw) & (Cs <= vws), (C < vw) & (Cs >= vws)),
            "RSI2 Fade": g(rsi2 < 5, rsi2 > 95), "Bollinger Fade": g(C < bm - 2 * bs, C > bm + 2 * bs), "Bollinger Ausbruch": g(C > bm + 2 * bs, C < bm - 2 * bs),
            "Innenstab-Ausbruch": g((Hs < H2) & (Ls > L2) & (C > Hs), (Hs < H2) & (Ls > L2) & (C < Ls)), "Momentum-Kerze mit": g((rng > 3 * arng) & (C - L > 0.8 * rng), (rng > 3 * arng) & (H - C > 0.8 * rng)),
            "Momentum-Kerze Fade": g((rng > 3 * arng) & (H - C > 0.8 * rng), (rng > 3 * arng) & (C - L > 0.8 * rng)), "3 Kerzen mit": g((C > O) & (Cs > Os) & (Cs2 > Os2), (C < O) & (Cs < Os) & (Cs2 < Os2)),
            "3 Kerzen Fade": g((C < O) & (Cs < Os) & (Cs2 < Os2), (C > O) & (Cs > Os) & (Cs2 > Os2)), "Runde 100er Fade": g(rund & (C < Cs), rund & (C > Cs)),
            "15-Kerzen-Sweep zurueck": g((L < ll15) & (C > ll15), (H > hh15) & (C < hh15)), "Donchian 20 mit": g(C > hh20, C < ll20), "Donchian 20 Fade": g(C < ll20, C > hh20),
            "Engulfing mit": g((C > O) & (Cs < Os) & (C > Os) & (O < Cs), (C < O) & (Cs > Os) & (C < Os) & (O > Cs)), "EMA9/20-Kreuz": g((e9 > e20) & (e9s <= e20s), (e9 < e20) & (e9s >= e20s))}
SITZ = {"asien": ("trades_asien", 18 * 60, 24 * 60), "london": ("trades_london", 0, 9 * 60 + 14), "nyam": ("trades", 9 * 60 + 30, 12 * 60), "nypm": ("trades_nachmittag", 12 * 60, 16 * 60)}
CHARTS = [("Tick", 500), ("Tick", 1000), ("Tick", 2000), ("Range", 8), ("Range", 16), ("Renko", 8), ("Renko", 16)]
KL = ((8, 8), (12, 12), (20, 20), (12, 20), (20, 12)); FN = ("ohne", "60m-Trend", "15m-EMA20")
sn = sys.argv[1]; ordner, m0, m1 = SITZ[sn]
FILES = sorted(glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet")); TG = [os.path.basename(f)[:10] for f in FILES]
sel = [i for i, t in enumerate(TG) if t >= "2026-01-01"]; FILES = [FILES[i] for i in sel]; TG = [TG[i] for i in sel]
if os.environ.get("TEST"): FILES, TG = FILES[40:42], TG[40:42]
NL = int(len(TG) * 2 / 3); NH = int(np.ceil((m1 - m0) / 60)); NAMEN = None; ACC = None; rng = np.random.default_rng(353); t0 = time.time(); ntage = 0
for ti, (tg, f) in enumerate(zip(TG, FILES)):
    ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)].reset_index(drop=True)
    if len(x) < 2000: continue
    ntage += 1; tsx, pxx = x.t.to_numpy(np.int64), x.price.to_numpy(float)
    for ci_i, (typ, n) in enumerate(CHARTS):
        if typ == "Tick": K, _, _ = kerzen_t(x, n)
        else: K, _, _ = kerzen_ci(x, ci_range(pxx, n) if typ == "Range" else ci_renko(pxx, n))
        SG = signale(K)
        if NAMEN is None: NAMEN = list(SG); ACC = np.zeros((len(CHARTS), len(NAMEN), 3, len(KL), 2, NH, 2, 4))
        te = K["ende"]; mins = (te // 60000) * 60; trv = TT.reindex(mins).fillna(0).to_numpy(); tr = (np.sign(trv) * (np.abs(trv) >= 3)).astype(np.int8); s15 = S15.reindex(mins).fillna(0).to_numpy().astype(np.int8)
        okk = K["ok"] & (te < ts1 - 10 * 60000)
        for si, nm in enumerate(NAMEN):
            for fi, fv in enumerate((None, tr, s15)):
                sg = SG[nm] if fv is None else np.where(SG[nm] == fv, SG[nm], 0)
                w = np.flatnonzero((sg != 0) & okk)
                if not len(w): continue
                coin = rng.choice(np.array([-1, 1]), len(w))
                for b, (tp, sl) in enumerate(KL):
                    for c_ in (0, 1):
                        dr = (sg[w] if c_ == 0 else coin).astype(np.int64)
                        tt_, p = tick_tag(tsx, pxx, te[w], dr, float(tp), float(sl), 31 * 60000, T, KOM)
                        if not len(p): continue
                        hi = np.minimum((tt_ - ts0) // 3600000, NH - 1)
                        for col, val in enumerate((np.ones_like(p), p, np.maximum(p, 0), np.maximum(-p, 0))):
                            np.add.at(ACC[ci_i, si, fi, b, c_, :, 0 if ti < NL else 1, col], hi, val)
    if ti % 10 == 0: print(sn, tg, f"{time.time() - t0:.0f}s", flush=True)
np.savez_compressed(f"nacht/r353_acc_{sn}.npz" if not os.environ.get("TEST") else f"/tmp/claude-0/r353_test_{sn}.npz", ACC=ACC, namen=np.array(NAMEN), charts=np.array([f"{a} {b}" for a, b in CHARTS]), ntage=ntage, NL=NL, m0=m0, NH=NH, tage=np.array(TG))
print("fertig", sn, ntage, "Tage", int(ACC[..., 0].sum()), "Trades", flush=True)
