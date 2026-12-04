#!/usr/bin/env python3
# r809: 118 Tagesregeln aus r788_katalog auf 31 FTMO-CFD-Maerkten (+ NSXUSD als Kontrolle). Vorab r809_vorab.json (Commit a821f73).
# Aufruf: cd backtest/nacht && python3 r809_lauf.py
import glob, time, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r788_lib as L8
import r788_katalog as KAT
IDX = {"SPXUSD": ("America/New_York", 570, 960), "GRXEUR": ("Europe/Berlin", 540, 1050), "FRXEUR": ("Europe/Paris", 540, 1050), "UKXGBP": ("Europe/London", 480, 990),
       "JPXJPY": ("Asia/Tokyo", 540, 900), "HKXHKD": ("Asia/Hong_Kong", 570, 960), "AUXAUD": ("Australia/Sydney", 600, 960), "NSXUSD": ("America/New_York", 570, 960)}
FX = ["AUDCAD", "AUDCHF", "AUDJPY", "AUDNZD", "AUDUSD", "CADJPY", "CHFJPY", "EURAUD", "EURCAD", "EURCHF", "EURGBP", "EURJPY", "GBPAUD", "GBPCAD", "GBPCHF",
      "GBPJPY", "GBPUSD", "NZDCAD", "NZDJPY", "NZDUSD", "USDCAD", "USDCHF", "USDJPY", "UDXUSD"]
REGELN = [k for k in KAT.K if k[3] == "D"]
L0, L1, P0, P1 = 2013, 2019, 2020, 2026

def tageskerzen(sym):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    if sym in IDX:
        tz, auf, zu = IDX[sym]; lt = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert(tz); mi = lt.hour * 60 + lt.minute
        m = (mi >= auf) & (mi < zu); key = lt.tz_localize(None).normalize()[m]; X = K[m].assign(d=key)
        G = X.groupby("d"); D = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "n": G.o.size()})
        D = D[(D.n >= 0.6 * (zu - auf)) & (D.index.weekday < 5)]
    else:
        lt = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert("America/New_York") + pd.Timedelta(hours=7)   # 17:00 NY -> neuer Tag
        X = K.assign(d=lt.tz_localize(None).normalize()); G = X.groupby("d")
        D = pd.DataFrame({"o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "n": G.o.size()})
        D = D[(D.n >= 0.5 * D.n.median()) & (D.index.weekday < 5)]
    D = D.drop(columns="n").assign(v=1.0)
    return L8.Bars(D, np.arange(len(D)), np.zeros(len(D), bool), D.index)

def lauf(sym):
    t0 = time.time(); B = tageskerzen(sym); rng = np.random.default_rng(809)
    krel, halt = (0.0003, 0.0002) if (sym in IDX or sym == "UDXUSD") else (0.0002, 0.00005)
    if sym == "UDXUSD": halt = 0.00005
    L8.MARKT[sym] = dict(k_abs=0.0, k_rel=krel, halt=halt)
    c = B.c; dat = B.datum; jahr = dat.year.values; n = len(c); rows = []; dn = ((dat - pd.Timestamp('2000-01-01')) // pd.Timedelta('1D')).values
    pool = np.nonzero((jahr >= P0) & (jahr <= P1))[0]
    for sid, name, q, art, f in REGELN:
        r = dict(id=sid, name=name, markt=sym)
        try:
            pos = np.asarray(f(B), float); E, X, Dd = L8._trades(pos, c)
        except Exception as e:
            r["fehler"] = f"{type(e).__name__}: {e}"; rows.append(r); continue
        if len(E) == 0: rows.append(r | dict(n_L=0, n_P=0)); continue
        br = Dd * (c[X] / c[E] - 1); tg = (dat[X] - dat[E]).days.values.astype(float); k = krel + halt * tg; nt = br - k
        y = jahr[E]; Lm = (y >= L0) & (y <= L1); Pm = (y >= P0) & (y <= P1)
        pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan
        r.update(n_L=int(Lm.sum()), pf_L=pf(nt[Lm]), n_P=int(Pm.sum()), pf_P=pf(nt[Pm]), schnitt_P=float(nt[Pm].mean()) if Pm.any() else np.nan,
                 trades_jahr=len(E) / max(1, len(np.unique(y))), anteil_long=float((Dd > 0).mean()))
        if Lm.sum() >= 30 and Pm.sum() >= 30:
            g, kk = br[Pm], k[Pm]; ist = nt[Pm].mean(); s = np.where(rng.random((2000, len(g))) < 0.5, 1.0, -1.0)
            p_vz = (np.sum((s * g - kk).mean(1) >= ist) + 1) / 2001
            h = (X - E)[Pm]; d = Dd[Pm]                                                          # Zufalls-Einstiegstage, gleiche Haltedauer/Richtung
            j = pool[rng.integers(0, len(pool), size=(1000, len(h)))]; jj = np.minimum(j + h, n - 1)
            rr = d * (c[jj] / c[j] - 1) - (krel + halt * (dn[jj] - dn[j]))
            rr = np.where(j + h < n, rr, 0.0); p_z = (np.sum(rr.mean(1) >= ist) + 1) / 1001
            r.update(p_vz=p_vz, p_zeit=p_z, p=max(p_vz, p_z))
        rows.append(r)
    print(f"{sym}: {n} Tage {dat[0]:%Y-%m-%d}..{dat[-1]:%Y-%m-%d} in {time.time() - t0:.0f} s", flush=True)
    return rows

if __name__ == "__main__":
    with Pool(2) as P: R = P.map(lauf, list(IDX) + FX)
    E = pd.DataFrame([r for rr in R for r in rr]); LOG = []
    def p(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    zaehlt = (E.markt != "NSXUSD") & E.p.notna(); pv = np.sort(E.p[zaehlt].values); m = len(pv); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / m: grenze = v
    E["robust"] = E.p.notna() & (E.pf_L > 1.1) & (E.pf_P > 1.1)
    E["bestanden"] = zaehlt & (E.pf_L > 1.2) & (E.pf_P > 1.2) & (E.p <= grenze) & (grenze > 0)
    E.to_csv("r809_ergebnisse.csv.gz", index=False)
    p(f"r809 - {len(REGELN)} Tagesregeln x {E.markt.nunique()} Maerkte | gueltig (ohne NSX-Kontrolle) {m} | Fehler {int(E.get('fehler', pd.Series()).notna().sum())} | BH-Grenze p <= {grenze:.5f}")
    for grp, ms in (("Indizes", [k for k in IDX if k != "NSXUSD"]), ("Devisen", FX), ("Kontrolle NSXUSD", ["NSXUSD"])):
        e = E[E.markt.isin(ms) & E.p.notna()]
        p(f"\n=== {grp}: gueltig {len(e)} | PF > 1 im Pruefen {int((e.pf_P > 1).sum())} | robust (PF > 1,1 beide) {int(e.robust.sum())} | Pruef-PF Median {e.pf_P.median():.2f} | BESTANDEN {int(e.bestanden.sum())}")
        for _, r in e.sort_values("p").head(10).iterrows():
            p(f"    {r.markt:7s} {r.id:5s} {r['name'][:55]:55s} L n={r.n_L:4.0f} PF {r.pf_L:.2f} | P n={r.n_P:4.0f} PF {r.pf_P:.2f} | p {r.p:.4f}{'  <- BESTANDEN' if r.bestanden else ''}")
    p("\nRegeln, die auf vielen Maerkten robust sind (Anzahl Maerkte mit PF > 1,1 in beiden Zeitraeumen, ohne NSX):")
    rb = E[zaehlt & E.robust].groupby(["id", "name"]).size().sort_values(ascending=False).head(10)
    for (i, nm), v in rb.items(): p(f"    {i:5s} {nm[:60]:60s} {v} Maerkte")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r809: {len(B_)} von {m} Tests bestanden" + (":" if len(B_) else ""))
    for _, r in B_.iterrows():
        p(f"  {r.markt} {r.id} {r['name']} | Lernen PF {r.pf_L:.2f} (n {r.n_L:.0f}) | Pruefen PF {r.pf_P:.2f} (n {r.n_P:.0f}) | p {r.p:.4f} | {r.trades_jahr:.0f}/Jahr, {100 * r.anteil_long:.0f} % long")
    open("r809_log.txt", "w").write("\n".join(LOG) + "\n")
