# Runde 42: Volumenprofil als AUSSTIEG - Ziel = naechste Profil-Marke (POC/VAH/VAL/Hoch/Tief von Tag/Woche/Monat/Jahr) in Trade-Richtung
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt, scalp
src = open("nacht/r41.py").read(); src = src[:src.index("SETS = {")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
B38 = pd.read_pickle("nacht/r38_tr.pkl")
ibx = B38[(B38.m == "MNQ") & (B38.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")]
g = gold(3, "ruhig")
SETS = {"Gold ruhig (Paket)": ("MGC", g.assign(t=g.t_ein, typ=0, px=0.0, bis=0, ziel=np.where(g.ses == "crabel", 2, 3) * g.stop)),
        "MES T>=3": None, "MNQ-IB T>=3": ("MNQ", ibx[ibx.trend >= 3]), "MNQ-IB alle": ("MNQ", ibx)}
mes = orb_tr("ES", 570, 5, (3, 0, 0, 0, 0, 0), lambda F: F["trend"] >= 3)
SETS["MES T>=3"] = ("ES", mes.assign(t=mes.t_ein, typ=0, px=0.0, bis=0, ziel=3 * mes.stop))
rows = []
for snm, (m, x) in SETS.items():
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); L = pd.read_pickle(f"nacht/r40_levels_{m}.pkl")
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    x = x.reset_index(drop=True)[["t", "dir", "typ", "px", "stop", "ziel", "bis"]].copy()
    j = np.searchsorted(d.t.to_numpy(), x.t.to_numpy(np.int64)) - 1
    ref = np.where(x.typ == 1, x.px, d.c.to_numpy()[j]); dr = x.dir.to_numpy(); st = x.stop.to_numpy(); base = x.ziel.to_numpy()
    lv = {}
    for blk, Z in L.items():
        z = Z.to_numpy()[j]
        for i, nm in enumerate(["POC", "VAH", "VAL", "H", "L"]): lv[(blk, nm)] = z[:, i]
    def naechste(keys, minR):
        M = np.vstack([lv[k] for k in keys]).T; ab = (M - ref[:, None]) * dr[:, None]
        ab = np.where(ab >= minR * st[:, None], ab, np.inf); return ab.min(1)
    ALLE = list(lv); V = {"Basis (festes Ziel)": base}
    for minR in (0.5, 1.0, 1.5, 2.0):
        n_ = naechste(ALLE, minR); V[f"naechste Marke >= {minR}R"] = np.where(np.isfinite(n_), n_, base)
        V[f"naechste Marke >= {minR}R, hoechstens Basis"] = np.where(np.isfinite(n_), np.minimum(n_, base), base)
    for nm, keys in (("nur Tages-Marken", [k for k in ALLE if k[0] == "Tag"]), ("nur Wochen-Marken", [k for k in ALLE if k[0] == "Woche"]),
                     ("nur POCs", [k for k in ALLE if k[1] == "POC"]), ("nur VAH/VAL", [k for k in ALLE if k[1] in ("VAH", "VAL")]),
                     ("nur Hoch/Tief", [k for k in ALLE if k[1] in ("H", "L")])):
        n_ = naechste(keys, 1.0); V[f"{nm} >= 1R"] = np.where(np.isfinite(n_), n_, base)
    n_ = naechste(ALLE, 1.0); V["naechste Marke >= 1R, 10 % davor"] = np.where(np.isfinite(n_), 0.9 * n_, base)
    V["Marke ab 1R, sonst KEIN Trade"] = np.where(np.isfinite(n_), n_, np.nan)
    for vn, zi in V.items():
        a = x.assign(ziel=zi); a = a[np.isfinite(a.ziel)]
        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); tr = tr[tr.ok == 1]; R = tr.R.to_numpy(); y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy()
        rows.append(dict(set=snm, ausstieg=vn, n=len(R), wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_24_26=scalp.pf(R[y >= 2024]), pf_21_23=scalp.pf(R[y <= 2023]),
                         jahre_plus=sum(R[y == q].sum() > 0 for q in range(2022, 2027))))
    print(snm, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r42.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
for s in SETS: print(f"\n== {s}"); print(e[e.set == s].drop(columns="set").to_string(index=False, float_format=lambda v: f"{v:.2f}"))
