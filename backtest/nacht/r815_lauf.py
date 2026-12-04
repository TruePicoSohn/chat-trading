#!/usr/bin/env python3
# r815: ORB + Momentum-Filter aus Papers (Reel QuantORB) auf MNQ (Lucid) und NSXUSD (FTMO). Vorab r815_vorab.json (Commit 69093db).
# Aufruf: cd backtest/nacht && python3 r815_lauf.py
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from multiprocessing import Pool
import r795_katalog as K5
from r811_lauf import kontexte, KOST
from r801_lauf import pf
ZEIT = {"MNQ": ((2010, 2017), (2018, 2026)), "NSXUSD": ((2013, 2019), (2020, 2026))}; NSIM = 20000

@numba.njit
def ergebnis(ei, d, stop, ziel_r, o, h, l, c, last, k, rmin):
    """R je Ereignis: Einstieg Schluss ei, Stop fest, Ziel ziel_r*R (nan = keins), raus spaetestens letzte Tageskerze (Stop zuerst wie r801-Motor)."""
    out = np.full(len(ei), np.nan)
    for j in range(len(ei)):
        i = ei[j]
        if last[i]: continue
        e = c[i]; risk = d[j] * (e - stop[j])
        if risk <= 0: continue
        tp = e + d[j] * ziel_r * risk; px = np.nan; m = i
        while True:
            m += 1
            if d[j] > 0:
                if l[m] <= stop[j]: px = min(o[m], stop[j])
                elif ziel_r == ziel_r and h[m] >= tp: px = max(o[m], tp)
            else:
                if h[m] >= stop[j]: px = max(o[m], stop[j])
                elif ziel_r == ziel_r and l[m] <= tp: px = min(o[m], tp)
            if px == px: break
            if last[m]: px = c[m]; break
        out[j] = (d[j] * (px - e) - k * e) / max(risk, rmin[i])   # shortcut: Risiko mind. 0,25 Kerzen-ATR, damit Mini-Spannen keine Riesen-R erzeugen
    return out

def lauf(markt):
    X = kontexte(markt)["5"]; g = lambda a, n=1: pd.Series(a).groupby(X.day).shift(n).values; LOG = []; rows = []; ser = {}
    def p(*a): s = " ".join(str(x) for x in a); LOG.append(s); print(f"[{markt}] {s}", flush=True)
    jahr = pd.DatetimeIndex(pd.Series(X.datum).groupby(X.day).first().values).year.values; (l0, l1), (p0, p1) = ZEIT[markt]
    Lm, Pm = (jahr >= l0) & (jahr <= l1), (jahr >= p0) & (jahr <= p1)
    m0 = np.abs(X.c / X.dO - 1); P = pd.DataFrame({"d": X.day, "k": X.k, "m": m0}).pivot_table(index="d", columns="k", values="m")
    sig = P.rolling(14, min_periods=10).mean().shift(1).stack().rename("s"); sigma = pd.DataFrame({"d": X.day, "k": X.k}).join(sig, on=["d", "k"]).s.values
    for N in (15, 30):
        H, L = K5.orw(X, N); upx, dnx = X.c > H, X.c < L
        ev_l = upx & ~(g(upx.astype(float)) > 0) & (X.te <= 300); ev_s = dnx & ~(g(dnx.astype(float)) > 0) & (X.te <= 300)
        ei = np.nonzero(ev_l | ev_s)[0]; d = np.where(ev_l[ei], 1.0, -1.0); stop = np.where(d > 0, L[ei], H[ei]); i_ = ei
        orv = pd.Series(np.where(X.te <= N, X.v, 0.0)).groupby(X.day).sum(); rv = (orv / orv.rolling(14).mean().shift(1)).values[X.day[i_]]
        rng_ = X.h[i_] - X.l[i_]; pos = (X.c[i_] - X.l[i_]) / np.where(rng_ > 0, rng_, np.nan); gap = (X.dO - X.pC)[i_]; at = X.atr[i_]
        FI = {"F0 ohne": np.ones(len(ei), bool), "F1 Rauschband": m0[i_] > sigma[i_],
              "F3 starke Kerze": (rng_ >= X.batr[i_]) & np.where(d > 0, pos >= 0.75, pos <= 0.25),
              "F6 enge Spanne": (H[i_] - L[i_]) <= 0.25 * at, "F7 Trend": np.where(d > 0, X.up[i_], X.dn[i_]),
              "F8 Luecke": np.where(d > 0, gap >= 0.1 * at, gap <= -0.1 * at)}
        if markt == "MNQ": FI["F2a RelVol>=1"] = rv >= 1.0; FI["F2b RelVol>=1,5"] = rv >= 1.5
        tag = X.day[ei]
        for ex, zr in (("EOD", np.nan), ("2R", 2.0)):
            R = ergebnis(ei.astype(np.int64), d, stop, zr, X.o, X.h, X.l, X.c, X.last, KOST[markt], 0.25 * X.batr)
            ok = np.isfinite(R)
            def tagesreihe(maske):
                s = maske & ok; first = pd.Series(np.where(s, np.arange(len(ei)), np.iinfo(np.int64).max)).groupby(tag).min()
                y = np.zeros(len(jahr)); f = first[first < np.iinfo(np.int64).max]; y[f.index.values] = R[f.values]; return y, f.values
            yb, _ = tagesreihe(FI["F0 ohne"]); shb = {z: yb[m].mean() / yb[m].std() * np.sqrt(252) for z, m in (("L", Lm), ("P", Pm))}
            for fn, fm in FI.items():
                y, fi = tagesreihe(fm); tj = jahr[tag[fi]]; rr = R[fi]
                sh = {z: y[m].mean() / y[m].std() * np.sqrt(252) for z, m in (("L", Lm), ("P", Pm))}
                r = dict(markt=markt, id=f"ORB{N}|{ex}|{fn}", filt=fn, n_L=int(((tj >= l0) & (tj <= l1)).sum()), n_P=int(((tj >= p0) & (tj <= p1)).sum()),
                         pf_L=pf(rr[(tj >= l0) & (tj <= l1)]), pf_P=pf(rr[(tj >= p0) & (tj <= p1)]), sh_L=sh["L"], sh_P=sh["P"], shb_L=shb["L"], shb_P=shb["P"],
                         R_jahr_P=y[Pm].sum() / (p1 - p0 + 1))
                if fn != "F0 ohne":                                              # Zufallsfilter gleicher Strenge (Pruefen)
                    pe = Pm[tag] & ok; q = fm[pe].mean(); idx = np.nonzero(pe)[0]; tg = tag[idx]; brk = np.r_[0, np.nonzero(np.diff(tg))[0] + 1]
                    rng = np.random.default_rng(815); cnt = 0; nP = Pm.sum()
                    for _ in range(NSIM // 500):
                        keep = rng.random((500, len(idx))) < q; pos_ = np.where(keep, np.arange(len(idx)), len(idx))
                        fk = np.minimum.reduceat(pos_, brk, axis=1); val = np.where(fk < len(idx), R[idx][np.minimum(fk, len(idx) - 1)], 0.0)
                        mu = val.sum(1) / nP; sd = np.sqrt((val ** 2).sum(1) / nP - mu ** 2); cnt += np.sum(mu / sd * np.sqrt(252) >= sh["P"])
                    r["p"] = (cnt + 1) / (NSIM + 1); r["quote"] = q
                rows.append(r); ser[r["id"]] = pd.Series(y, index=pd.DatetimeIndex(pd.Series(X.datum).groupby(X.day).first().values))
    p(f"fertig: {len(rows)} Laeufe")
    return rows, ser, LOG

if __name__ == "__main__":
    with Pool(2) as P_: RES = P_.map(lauf, ["MNQ", "NSXUSD"])
    E = pd.DataFrame([r for rr, _, _ in RES for r in rr]); LOG = ["r815 - ORB + Momentum-Filter | Vorab nacht/r815_vorab.json (Commit 69093db)"]
    def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    F = E[E.filt != "F0 ohne"].copy(); pv = np.sort(F.p.values); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / len(pv): grenze = v
    F["bh"] = (F.p <= grenze) & (grenze > 0)
    F["bestanden"] = F.bh & (F.sh_L > F.shb_L) & (F.sh_P > F.shb_P) & (F.pf_L >= 1.2) & (F.pf_P >= 1.2)
    E = E.merge(F[["id", "markt", "bh", "bestanden"]], on=["id", "markt"], how="left")
    p(f"BH-Grenze p <= {grenze:.5f} (48 Filter-Varianten)")
    for mk in ("MNQ", "NSXUSD"):
        p(f"\n=== {mk}   {'Variante':28s} {'n_L':>5s} {'PF_L':>5s} {'Sh_L':>5s} | {'n_P':>5s} {'PF_P':>5s} {'Sh_P':>5s} {'R/J_P':>6s} {'Quote':>5s} {'p':>8s}")
        for _, r in E[E.markt == mk].iterrows():
            tag_ = "  <- BESTANDEN" if r.bestanden == True else ("  (BH)" if r.bh == True else "")
            p(f"    {r.id:32s} {r.n_L:5d} {r.pf_L:5.2f} {r.sh_L:5.2f} | {r.n_P:5d} {r.pf_P:5.2f} {r.sh_P:5.2f} {r.R_jahr_P:+6.1f} "
              f"{(f'{r.quote:.0%}' if pd.notna(r.get('quote')) else '  -'):>5s} {(f'{r.p:.5f}' if pd.notna(r.get('p')) else '       -'):>8s}{tag_}")
    B_ = E[E.bestanden == True]
    p(f"\n=============== ERGEBNIS r815: {len(B_)} von {len(F)} Filter-Varianten bestanden" + (": " + ", ".join(B_.markt + " " + B_.id) if len(B_) else ""))
    E.to_csv("r815_ergebnisse.csv", index=False); pd.DataFrame({f"{mk}|{k}": v for (_, s, _), mk in zip(RES, ("MNQ", "NSXUSD")) for k, v in s.items()}).to_parquet("r815_reihen.parquet")
    open("r815_log.txt", "w").write("\n".join(LOG) + "\n")
