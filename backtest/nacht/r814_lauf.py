#!/usr/bin/env python3
# r814: Devisen-Querschnitts-Umkehr mit Tages-Tranchen (jeden Tag ein neuer Korb, H Tage gehalten). Frisch 2003-2012. Vorab r814_vorab.json (Commit 0829c8f).
# Aufruf: cd backtest/nacht && python3 r814_lauf.py
import glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
FX = ["AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADJPY", "CHFJPY", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURJPY", "GBPAUD", "GBPCAD", "GBPCHF",
      "GBPJPY", "GBPUSD", "NZDCAD", "NZDJPY", "NZDUSD", "USDCAD", "USDCHF", "USDJPY"]
KREL, HALT, K, MINP, NSIM = 0.0002, 0.00005, 3, 10, 20000
HS = (1, 3, 5, 10); FRISCH = pd.Timestamp("2013-01-01")

def tage(sym):                                                                  # wie r809 (Devisen): Tag ab 17:00 NY
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1_alt/{sym}_1m/*.parquet")) + sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))
    X = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    med = X.c.rolling(61, center=True, min_periods=11).median()                 # Datenfehler (Nachtrag Vorab): Fehldrucke > 3 % vom 61-Min-Median weg
    X = X[(X[["o", "h", "l", "c"]].sub(med, axis=0).abs().div(med, axis=0) <= 0.03).all(axis=1)]
    lt = pd.to_datetime(X.t.values, unit="s", utc=True).tz_convert("America/New_York") + pd.Timedelta(hours=7)
    G = X.assign(d=lt.tz_localize(None).normalize()).groupby("d")
    D = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "n": G.o.size()})
    D = D[(D.n >= 0.5 * D.n.median()) & (D.index.weekday < 5)].drop(columns="n")
    m11 = D.c.rolling(11, center=True, min_periods=5).median()
    return sym, D[((D.c / m11 - 1).abs() <= 0.10) & ((D.h - D.l) / D.c <= 0.30)]

def signale(D):
    c = D.c; r = c.pct_change(); d = c.diff()
    up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    return {"IBS": (c - D.l) / (D.h - D.l).replace(0, np.nan), "ret1": r / r.rolling(20).std(), "RSI2": 100 - 100 / (1 + up / dn.replace(0, np.nan))}

def koerbe(sc):
    """sc T x M (nan = nicht handelbar) -> Gewichte W (Korb: long 3 niedrigste, short 3 hoechste, je 1/6), ok je Tag."""
    n_ok = (~np.isnan(sc)).sum(-1); o = np.argsort(np.where(np.isnan(sc), np.inf, sc), axis=-1)
    W = np.zeros(sc.shape); ok = n_ok >= MINP
    lo = o[..., :K]; hi = np.take_along_axis(o, np.clip(n_ok[..., None] - 1 - np.arange(K), 0, None), -1)
    np.put_along_axis(W, lo, 1.0 / (2 * K), -1); np.put_along_axis(W, hi, -1.0 / (2 * K), -1)
    return W * ok[..., None], ok

def tranchen(W, ok, R, H):
    """Portfolio = Mittel der H letzten Koerbe; Kosten je Tag (KREL/H + HALT) * Anteil lebender Koerbe."""
    ax = W.ndim - 2
    c1 = np.cumsum(W, axis=ax); c1 = np.concatenate([np.zeros_like(np.take(c1, [0], axis=ax)), c1], axis=ax)
    T = W.shape[ax]; idx = np.arange(1, T + 1); Wp = (np.take(c1, idx, axis=ax) - np.take(c1, np.maximum(idx - H, 0), axis=ax)) / H
    okc = np.r_[0, np.cumsum(ok.astype(float), axis=-1)] if ok.ndim == 1 else np.concatenate([np.zeros(ok.shape[:-1] + (1,)), np.cumsum(ok, -1)], -1)
    live = (okc[..., idx] - okc[..., np.maximum(idx - H, 0)]) / H
    return (Wp * R).sum(-1) - (KREL / H + HALT) * live, live

def pf(x): return x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12)

if __name__ == "__main__":
    with Pool(2) as P: D = dict(P.map(tage, FX))
    LOG = []
    def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    C = pd.DataFrame({m: D[m].c for m in FX}).sort_index(); dat = C.index
    R = (C.shift(-1) / C - 1)                                                    # Rendite naechster Tag (Schluss -> Schluss)
    SG = {m: signale(D[m].reindex(dat)) for m in FX}
    S = {s: pd.DataFrame({m: SG[m][s] for m in FX}).where(R.notna()) for s in ("IBS", "ret1", "RSI2")}
    S["KOMBI"] = sum(S[s].rank(axis=1, pct=True) for s in ("IBS", "ret1", "RSI2")).where(S["IBS"].notna() & S["ret1"].notna() & S["RSI2"].notna())
    Rv = np.nan_to_num(R.values); fr = (dat < FRISCH); bk = (dat >= FRISCH)
    p(f"r814 - Devisen-Umkehr mit Tages-Tranchen | Vorab nacht/r814_vorab.json (Commit 0829c8f)")
    p(f"Tage {dat[0]:%Y-%m-%d}..{dat[-1]:%Y-%m-%d}; Paare mit Daten je Jahr: " + " ".join(f"{y}:{int(v)}" for y, v in C.notna().groupby(dat.year).max().sum(1).items()))
    okb = (~np.isnan(S["IBS"].values)).sum(1) >= MINP; p(f"frischer Zeitraum: {int((okb & fr).sum())} Tage mit >= {MINP} Paaren (ab {dat[okb][0]:%Y-%m-%d})")
    rng = np.random.default_rng(814); NUL = {}
    mask_valid = ~np.isnan(S["IBS"].values)
    out = {H: [] for H in HS}
    for _ in range(NSIM // 200):                                                 # Zufallskoerbe gleicher Struktur (einmal je Stapel, fuer alle H)
        u = rng.random((200,) + mask_valid.shape); u[:, ~mask_valid] = np.nan; W, ok = koerbe(u)
        for H in HS:
            x, live = tranchen(W, ok, Rv, H); out[H].append(x[:, fr & (live[0] > 0)].mean(1))
    for H in HS: NUL[H] = np.concatenate(out[H]); p(f"Zufallskoerbe H={H}: Schnitt frisch {1e4 * NUL[H].mean():+.2f} Bp/Tag")
    rows = []
    for s, Sd in S.items():
        W, ok = koerbe(Sd.values)
        for H in HS:
            x, live = tranchen(W, ok, Rv, H); m = live > 0; xf, xb = x[m & fr], x[m & bk]
            pv = (np.sum(NUL[H] >= xf.mean()) + 1) / (NSIM + 1)
            neu = ok[fr].mean()
            rows.append(dict(id=f"{s}|H{H}", pf_F=pf(xf), bp_F=1e4 * xf.mean(), sh_F=xf.mean() / xf.std() * np.sqrt(252), pf_B=pf(xb), bp_B=1e4 * xb.mean(),
                             sh_B=xb.mean() / xb.std() * np.sqrt(252), neuer_korb=neu, p=pv,
                             jahre_plus=f"{int((pd.Series(x[m]).groupby(dat[m].year).sum() > 0).sum())}/{len(np.unique(dat[m].year))}"))
    E = pd.DataFrame(rows); pvs = np.sort(E.p.values); grenze = 0.0
    for i, v in enumerate(pvs, 1):
        if v <= 0.10 * i / len(pvs): grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0); E["bestanden"] = E.bh & (E.pf_F >= 1.10) & (E.pf_B >= 1.05)
    p(f"\nBH-Grenze p <= {grenze:.5f}\n{'Variante':12s} {'PF frisch':>9s} {'Bp/Tag':>7s} {'Sh':>5s} | {'PF 13-26':>8s} {'Bp/Tag':>7s} {'Sh':>5s} | {'Korb/Tag':>8s} {'Jahre+':>6s} {'p':>8s}")
    for _, r in E.iterrows():
        p(f"{r.id:12s} {r.pf_F:9.2f} {r.bp_F:+7.2f} {r.sh_F:5.2f} | {r.pf_B:8.2f} {r.bp_B:+7.2f} {r.sh_B:5.2f} | {r.neuer_korb:8.0%} {r.jahre_plus:>6s} {r.p:8.5f}{'  <- BESTANDEN' if r.bestanden else ('  (BH)' if r.bh else '')}")
    B_ = E[E.bestanden]; p(f"\n=============== ERGEBNIS r814: {len(B_)} von {len(E)} bestanden" + (": " + ", ".join(B_.id) if len(B_) else ""))
    E.to_csv("r814_ergebnisse.csv", index=False); open("r814_log.txt", "w").write("\n".join(LOG) + "\n")
