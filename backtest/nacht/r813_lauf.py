#!/usr/bin/env python3
# r813: taegliche Rotation (Devisen, Indizes) und Paar-Trades - jeden Handelstag ein Trade - fuer FTMO 200K Swing. Vorab r813_vorab.json (Commit 5c3ba9c).
# Aufruf: cd backtest/nacht && python3 r813_lauf.py
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
import r809_lauf as R9
R9.IDX["ETXEUR"] = ("Europe/Berlin", 540, 1050)
IDX = ["SPXUSD", "NSXUSD", "GRXEUR", "FRXEUR", "UKXGBP", "ETXEUR", "JPXJPY", "HKXHKD", "AUXAUD"]
FX = [f for f in R9.FX if f != "UDXUSD"]
K_I, K_F = 0.0003 + 0.0002, 0.0002 + 0.00005                                    # je Position und Tag: Runde + Swap
L0, L1, P0, P1 = 2013, 2019, 2020, 2026; NSIM = 20000
PAARE = [("SPXUSD", "NSXUSD"), ("GRXEUR", "FRXEUR"), ("UKXGBP", "GRXEUR"), ("AUDUSD", "NZDUSD"), ("AUDJPY", "NZDJPY")]

def lade(sym):
    B = R9.tageskerzen(sym); return sym, pd.DataFrame({"o": B.o, "h": B.h, "l": B.l, "c": B.c}, index=B.datum)

def signale(df):
    c = df.c; r = c.pct_change(); sd = r.rolling(20).std(); d = c.diff()
    up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
    return {"ret1": r / sd, "ret5": c.pct_change(5) / (sd * np.sqrt(5)), "ret20": c.pct_change(20) / (sd * np.sqrt(20)),
            "IBS": (c - df.l) / (df.h - df.l).replace(0, np.nan), "RSI2": 100 - 100 / (1 + up / dn.replace(0, np.nan))}

def picks(sc, k, ls):
    """sc: T x M (nan = nicht handelbar). -> Indizes long (T x k), short (T x k oder None), gueltige Tage."""
    n_ok = (~np.isnan(sc)).sum(1); order = np.argsort(np.where(np.isnan(sc), np.inf, sc), axis=1)
    lo = order[:, :k]; sh = None
    if ls: sh = np.take_along_axis(order, np.clip(n_ok[:, None] - 1 - np.arange(k), 0, None), 1)
    return lo, sh, n_ok >= max(5, 2 * k if ls else k)

def ertrag(F, lo, sh, kost):
    r = np.take_along_axis(F, lo, 1)
    if sh is not None: r = np.c_[r, -np.take_along_axis(F, sh, 1)]
    return r.mean(1) - kost

def pf(x): x = x[np.isfinite(x)]; return x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12)

def null_rotation(F, ok, k, ls, kost, seed):
    rng = np.random.default_rng(seed); out = []; Fv = F[ok]; nanm = np.isnan(Fv)
    for _ in range(NSIM // 250):
        u = rng.random((250,) + Fv.shape); u[:, nanm] = np.nan
        tot = []
        for b in range(250):
            lo, sh, _ = picks(u[b], k, ls); tot.append(ertrag(Fv, lo, sh, kost).mean())
        out += tot
    return np.array(out)

def bewerte(name, pnl, datum, null=None, gl=None):
    y = datum.year; L = (y >= L0) & (y <= L1); P = (y >= P0) & (y <= P1); x = pnl
    wt = pd.bdate_range(f"{P0}-01-01", datum[P].max()); abd = P.sum() / len(wt)
    r = dict(id=name, pf_L=pf(x[L]), pf_P=pf(x[P]), bp_P=1e4 * np.nanmean(x[P]), sh_P=np.nanmean(x[P]) / np.nanstd(x[P]) * np.sqrt(252),
             sh_L=np.nanmean(x[L]) / np.nanstd(x[L]) * np.sqrt(252), tage_P=int(P.sum()), abdeckung=abd)
    ist = np.nanmean(x[P])
    if null is not None: r["p"] = (np.sum(null >= ist) + 1) / (len(null) + 1)
    else:                                                                           # Paar: zufaellige Richtung je Tag
        rng = np.random.default_rng(813); g = gl[P]; cnt = 0
        for _ in range(NSIM // 1000): cnt += np.sum((np.where(rng.random((1000, len(g))) < 0.5, 1, -1) * g).mean(1) - KP[name] >= ist)
        r["p"] = (cnt + 1) / (NSIM + 1)
    return r
KP = {}

if __name__ == "__main__":
    with Pool(2) as P_: D = dict(P_.map(lade, IDX + FX))
    LOG = []
    def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    SG = {m: signale(D[m]) for m in D}; rows = []; REIHEN = {}
    for grp, ms, kost, fwd, struk in (("A", FX, K_F, lambda d: d.c.shift(-1) / d.c - 1, (("LS1", 1, True), ("LS3", 3, True))),
                                     ("B", IDX, K_I, lambda d: d.o.shift(-2) / d.o.shift(-1) - 1, (("L1", 1, False), ("LS1", 1, True)))):
        F = pd.DataFrame({m: fwd(D[m]) for m in ms}).sort_index(); dat = F.index
        for sn, (nm, k, ls) in enumerate(struk):
            any_sig = pd.DataFrame({m: SG[m]["ret1"] for m in ms}).reindex(dat)
            ok_all = picks(np.where(F.notna() & any_sig.notna(), 0.0, np.nan), k, ls)[2]
            pm = (dat.year >= P0) & (dat.year <= P1)
            nul = null_rotation(np.where(any_sig.notna(), F.values, np.nan), ok_all & pm, k, ls, kost, 813 + sn + (10 if grp == "B" else 0))
            p(f"{grp}-{nm}: Zufallsauswahl im Pruefen Schnitt {1e4 * nul.mean():+.2f} Bp/Tag (Kosten {1e4 * kost:.1f} Bp)")
            for s in ("ret1", "ret5", "ret20", "IBS", "RSI2"):
                S_ = pd.DataFrame({m: SG[m][s] for m in ms}).reindex(dat).where(F.notna())
                for modus in ("REV", "MOM"):
                    sc = S_.values if modus == "REV" else -S_.values
                    lo, sh, ok = picks(sc, k, ls); x = np.where(ok, ertrag(np.nan_to_num(F.values), lo, sh, kost), np.nan)
                    m_ = np.isfinite(x); vid = f"{grp}|{nm}|{s}|{modus}"
                    rows.append(bewerte(vid, x[m_], dat[m_], null=nul)); REIHEN[vid] = pd.Series(x[m_], index=dat[m_])
    for a, b in PAARE:
        kost = K_I if a in IDX else K_F
        J = pd.concat([D[a].c.rename("a"), D[b].c.rename("b")], axis=1, join="inner").dropna()
        fa, fb = J.a.shift(-1) / J.a - 1, J.b.shift(-1) / J.b - 1; sd = (J.a.pct_change() - J.b.pct_change()).rolling(20).std()
        for lb in (1, 5):
            sp = (J.a.pct_change(lb) - J.b.pct_change(lb)) / (sd * np.sqrt(lb))
            for modus in ("REV", "MOM"):
                d = -np.sign(sp) if modus == "REV" else np.sign(sp); g = (0.5 * (fa - fb)).values; x = d.values * g - kost
                m_ = np.isfinite(x) & (d.values != 0); vid = f"C|{a}/{b}|L{lb}|{modus}"; KP[vid] = kost
                rows.append(bewerte(vid, x[m_], J.index[m_], gl=g[m_])); REIHEN[vid] = pd.Series(x[m_], index=J.index[m_])
    E = pd.DataFrame(rows); pv = np.sort(E.p.values); mm = len(pv); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / mm: grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0); E["bestanden"] = E.bh & (E.pf_L >= 1.10) & (E.pf_P >= 1.10)
    E.to_csv("r813_ergebnisse.csv", index=False)
    p(f"\nr813 - {len(E)} Varianten, jeden Handelstag ein Trade | Lernen {L0}-{L1} / Pruefen {P0}-{P1} | BH-Grenze p <= {grenze:.5f}")
    p(f"{'Variante':32s} {'PF_L':>5s} {'PF_P':>5s} {'Bp/Tag':>7s} {'Sh_L':>5s} {'Sh_P':>5s} {'Abdeck.':>7s} {'p':>8s}")
    for _, r in E.sort_values("p").iterrows():
        p(f"{r.id:32s} {r.pf_L:5.2f} {r.pf_P:5.2f} {r.bp_P:+7.2f} {r.sh_L:5.2f} {r.sh_P:5.2f} {r.abdeckung:7.0%} {r.p:8.5f}{'  <- BESTANDEN' if r.bestanden else ('  (BH)' if r.bh else '')}")
    p(f"\nPF >= 1,10 in beiden Zeitraeumen: {int(((E.pf_L >= 1.1) & (E.pf_P >= 1.1)).sum())} | BH: {int(E.bh.sum())}")
    B_ = E[E.bestanden]; p(f"=============== ERGEBNIS r813: {len(B_)} von {len(E)} bestanden" + (": " + ", ".join(B_.id) if len(B_) else ""))
    pd.DataFrame(REIHEN).to_parquet("r813_reihen.parquet")
    open("r813_log.txt", "w").write("\n".join(LOG) + "\n")
