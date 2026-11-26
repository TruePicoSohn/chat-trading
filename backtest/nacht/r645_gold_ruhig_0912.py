# r645: Gold - "Trendfolge nur in ruhigen Phasen" auf NIE gesehenen Ticks 2009-2012 (Vorab: nacht/r645_vorab.json). NUR TICKS.
# Eigenstaendig (nur Jahre 2009-2012 im Speicher); Motor/Signale/Ausstiege identisch zu r643/r644 (sim4, intraday, Bid/Ask, flat 16:55).
import sys, os, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from concurrent.futures import ProcessPoolExecutor
import r633_gold_raster as R633
CACHE = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/gold5s_0912.npz"

def baue():
    fs = sorted(f for f in glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet") if "2009" <= f.split("/")[-2] <= "2012")
    with ProcessPoolExecutor(4) as ex: teile = list(ex.map(R633.tag5, fs, chunksize=8))
    X = np.concatenate(teile); X = X[np.argsort(X[:, 0], kind="stable")]
    np.savez(CACHE, t=X[:, 0].astype(np.int64), q=X[:, 1:9].astype(np.float32))

if __name__ == "__main__":
    if not os.path.exists(CACHE): baue()
    Z = np.load(CACHE); t = Z["t"]; q = Z["q"]; BO, BH, BL, BC, AO, AH, AL, AC = (q[:, k].astype(np.float64) for k in range(8))
    MO, MH, ML, MC = (BO + AO) / 2, (BH + AH) / 2, (BL + AL) / 2, (BC + AC) / 2
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
    TSR = ((sod - 18 * 3600) % 86400).astype(np.int64)
    DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); d0 = DAYR.min(); DAYR -= d0; nd = DAYR.max() + 1
    JAHR_TAG = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01").year.to_numpy(); FLAT = np.full(nd, -1, np.int64)
    ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]
    for a_, b_ in zip(ds, de): k_ = a_ + np.searchsorted(TSR[a_:b_], 82500); FLAT[DAYR[a_]] = k_ if k_ < b_ else b_ - 1
    print(f"5-s-Zeilen {len(t):,}: {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}, Jahre {sorted(set(JAHR_TAG[DAYR]))}", flush=True)
    src = open("nacht/r641_gold_bibliothek.py").read()                                                  # Hilfsfunktionen unveraendert aus r641/r643 (Textausschnitte)
    ns = {"np": np, "pd": pd}; exec("ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()", ns)
    exec(src[src.index("def rma(x, n):"):src.index("def rsi(c, n):")], ns); exec(src[src.index("def kreuz(a, b):"):src.index("def zustand(d):")], ns)
    exec(src[src.index("def ereignisse(sig, mask_l, mask_s, a):"):src.index("def bewerte(rows, pnl):")], ns)
    src3 = open("nacht/r643_gold_landschaft.py").read(); ns2 = {"np": np, "numba": numba}
    exec(src3[src3.index("@numba.njit"):src3.index("def kz(rows, side, pnl):")], ns2); sim4 = ns2["sim4"]
    exec(src3[src3.index("AUS = ["):src3.rindex('if __name__ == "__main__":')], ns2); AUS, TFS, FILT = ns2["AUS"], ns2["TFS"], ns2["FILT"]
    ema, atr, kreuz, ereignisse = ns["ema"], ns["atr"], ns["kreuz"], ns["ereignisse"]; OZ = 10.0; EIN = 80700
    def kerzen(m):
        k = t // (m * 60); st = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en = np.r_[st[1:], len(k)]
        return dict(first=st, o=MO[st], h=np.maximum.reduceat(MH, st), l=np.minimum.reduceat(ML, st), c=MC[en - 1])
    def kz(rows, side, pnl):
        jahr = JAHR_TAG[DAYR[rows]]; usd = pnl * OZ; mk = (jahr >= 2009) & (jahr <= 2012); x = usd[mk]
        return dict(N=int(mk.sum()), PF=round(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9), 3) if mk.sum() > 4 else np.nan, usd=round(x.sum()),
                    Jahre={int(j): round(usd[jahr == j].sum()) for j in range(2009, 2013)})
    z = []; rng = np.random.default_rng(645)
    for tfn, m in TFS:
        K = kerzen(m); o, h, l, c = K["o"], K["h"], K["l"], K["c"]; nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12)
        e = {n_: ema(c, n_) for n_ in (10, 30, 20, 50, 90, 100, 200, 400)}; mb = pd.Series(c).rolling(20).mean().to_numpy(); sd = pd.Series(c).rolling(20).std().to_numpy(); macd = ema(c, 12) - ema(c, 26)
        SIG = {"EMA 10/30": kreuz(e[10], e[30]), "EMA 20/50": kreuz(e[20], e[50]), "EMA 30/90": kreuz(e[30], e[90]),
               "Bollinger-Ausbruch": np.where(kreuz(c, np.nan_to_num(mb + 2 * sd)) == 1, 1, np.where(kreuz(c, np.nan_to_num(mb - 2 * sd)) == -1, -1, 0)), "MACD": kreuz(macd, ema(macd, 9))}
        for fl in FILT:
            tl, ts = c > e[fl], c < e[fl]
            for vn, vm in (("ruhig", vr <= 1), ("unruhig", vr > 1)):
                for snm, sig in SIG.items():
                    eb, ed, ea, opp = ereignisse(sig, tl & vm, ts & vm, a)
                    for xn, mod, kk in AUS:
                        r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN)
                        z.append(dict(Teil="A", TF=tfn, Signal=snm, Filter=fl, Vol=vn, Ausstieg=xn, **kz(r_, s_, p_)))
            for sd_ in range(20):
                ev = (rng.random(nb) < 0.02) & (vr <= 1); sig = np.where(ev, np.where(tl, 1, np.where(ts, -1, 0)), 0)
                eb, ed, ea, opp = ereignisse(sig, np.ones(nb, bool), np.ones(nb, bool), a)
                for xn, mod, kk in AUS:
                    r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN)
                    z.append(dict(Teil="Muenze+Trend+ruhig", TF=tfn, Signal=f"Muenze {sd_}", Filter=fl, Vol="ruhig", Ausstieg=xn, **kz(r_, s_, p_)))
        print(f"{tfn} fertig", flush=True)
    E = pd.DataFrame(z); E.drop(columns=["Jahre"]).to_csv("nacht/r645_ruhig_0912.csv", index=False)
    A = E[E.Teil == "A"]; ru, un, mz = A[A.Vol == "ruhig"], A[A.Vol == "unruhig"], E[E.Teil != "A"]
    ant = lambda X: 100 * ((X.PF >= 1.1) & (X.N >= 50)).mean()
    print(f"\n2009-2012: ruhig {len(ru)} Varianten: Median-PF {ru.PF.median():.3f}, Anteil PF >= 1,1: {ant(ru):.1f} %")
    print(f"           unruhig {len(un)}: Median-PF {un.PF.median():.3f}, Anteil {ant(un):.1f} %")
    print(f"           Muenze+Trend+ruhig {len(mz)}: Median-PF {mz.PF.median():.3f}, Anteil {ant(mz):.1f} %")
    for dim in ("TF", "Signal", "Ausstieg"):
        print(f"\nje {dim} Median-PF (ruhig / unruhig):\n{A.groupby([dim, 'Vol']).PF.median().unstack().round(3).to_string()}")
    ok = ru.PF.median() > 1.0 and ru.PF.median() - un.PF.median() >= 0.10 and ant(ru) - ant(mz) >= 5
    print(f"\nURTEIL: {'BESTAETIGT' if ok else 'VERWORFEN'}")
    V = pd.read_csv("nacht/r644_aussertest.csv.gz"); V = V[(V.Teil == "A") & (V.O_PF >= 1.1) & (V.E_PF >= 1.1) & (V.T_PF >= 1.1) & (V.O_N >= 100)]
    M = V.merge(A, on=["TF", "Signal", "Filter", "Vol", "Ausstieg"], how="left")
    print(f"\nDie {len(V)} Varianten aus r644 (PF >= 1,1 in 2013-20, 2021-23, 2024-26) auf 2009-2012: PF >= 1,1 bei {(M.PF >= 1.1).sum()}, Median-PF {M.PF.median():.3f}")
    print(M[["TF", "Signal", "Filter", "Vol", "Ausstieg", "O_PF", "E_PF", "T_PF", "N", "PF"]].to_string(index=False))
