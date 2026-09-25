# Runde 40: Volumenprofile in Bloecken (Tag/Woche/Monat/Jahr): POC, VAH, VAL, Hoch, Tief des VORIGEN Blocks
# -> Reaktion an den Marken testen (Abpraller / Durchbruch), 1m, Gold, Oel, MES, MNQ
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt, scalp
from trend5 import trend_minute
BIN = {"MGC": 1.0, "MCL": 0.05, "ES": 1.0, "MNQ": 5.0}
def profil(d, key, b):
    px = (np.round(((d.h + d.l + d.c) / 3) / b) * b).to_numpy()
    g = pd.DataFrame({"k": key.to_numpy(), "p": px, "v": d.v.to_numpy()}).groupby(["k", "p"]).v.sum()
    out = {}
    for k, s in g.groupby(level=0):
        s = s.droplevel(0).sort_index(); p = s.index.to_numpy(); v = s.to_numpy(); i = int(v.argmax()); lo = hi = i; tot = v.sum(); acc = v[i]
        while acc < 0.7 * tot and (lo > 0 or hi < len(v) - 1):
            a = v[lo - 1] if lo > 0 else -1; bb = v[hi + 1] if hi < len(v) - 1 else -1
            if a >= bb: lo -= 1; acc += a
            else: hi += 1; acc += bb
        out[k] = (p[i], p[hi], p[lo])
    return pd.DataFrame(out, index=["POC", "VAH", "VAL"]).T
def levels(m):
    d = markt.lade(m).reset_index(drop=True); b = BIN[m]
    dt = pd.to_datetime(d.tag, unit="D") if d.tag.max() < 100000 else pd.to_datetime(d.tag)
    blk = {"Tag": d.tag, "Woche": pd.Series(dt.dt.to_period("W-FRI").astype(str)), "Monat": pd.Series(dt.dt.to_period("M").astype(str)), "Jahr": pd.Series(dt.dt.year.astype(str))}
    L = {}
    for nm, key in blk.items():
        pr = profil(d, key, b); hl = d.groupby(key.to_numpy()).agg(H=("h", "max"), L=("l", "min"))
        z = pd.concat([pr, hl], axis=1).sort_index().shift()           # Werte des VORIGEN Blocks
        L[nm] = z.reindex(key.to_numpy()).set_axis(d.index)
    return d, L
if __name__ == "__main__":
    rows = []; ev = []
    for m in ("MGC", "MCL", "ES", "MNQ"):
        tick, pv = markt.SPEC[m]; d, L = levels(m); d["t_close"] = d.t + 60
        tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
        tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); atr = (tg.H - tg.L).rolling(14).mean().shift()
        A = d.tag.map(atr).to_numpy(); SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
        zeit = ((d.nymin >= 180) & (d.nymin < 900)).to_numpy(); c = d.c.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c1 = np.r_[np.nan, c[:-1]]
        tagv = d.tag.to_numpy()
        for blk, Z in L.items():
            for lv in ("POC", "VAH", "VAL", "H", "L"):
                x = Z[lv].to_numpy()
                # Abpraller: kommt von oben (Vorkerze ueber Marke), beruehrt, schliesst wieder darueber -> Long (und spiegelbildlich)
                fL = zeit & (c1 > x) & (l <= x) & (c > x); fS = zeit & (c1 < x) & (h >= x) & (c < x)
                # Durchbruch: Schluss durch die Marke
                bL = zeit & (c1 <= x) & (c > x); bS = zeit & (c1 >= x) & (c < x)
                for art, sL, sS in (("Abpraller", fL, fS), ("Durchbruch", bL, bS)):
                    j = np.flatnonzero(sL | sS); dr = np.where(sL[j], 1, -1)
                    first = ~pd.Series(tagv[j]).duplicated().to_numpy(); j, dr = j[first], dr[first]     # erstes Ereignis je Tag
                    puf = 0.1 * A[j]; st = np.abs(c[j] - x[j]) + puf
                    ok = np.isfinite(st) & (st >= 3 * (2 * tick * pv + 1.24) / pv); j, dr, st = j[ok], dr[ok], st[ok]
                    for k in (1, 2, 3):
                        a = pd.DataFrame({"t": d.t_close.to_numpy()[j], "dir": dr, "typ": 0, "px": 0.0, "stop": st, "ziel": k * st, "bis": 0, "trend": dr * tt[j]})
                        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); tr = tr[tr.ok == 1]
                        y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy()
                        for fn, mk in (("ohne", np.ones(len(tr), bool)), ("Trend>=3 mit", tr.trend.to_numpy() >= 3), ("Trend<=-3 gegen", tr.trend.to_numpy() <= -3)):
                            R = tr.R.to_numpy()[mk]; yy = y[mk]
                            if len(R) < 40: continue
                            rows.append(dict(m=m, block=blk, marke=lv, art=art, ziel=k, filter=fn, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R),
                                             pf_is=scalp.pf(R[yy <= 2023]), pf_oos=scalp.pf(R[yy >= 2024]), jahre_plus=sum(R[yy == q].sum() > 0 for q in range(2022, 2027))))
        pd.to_pickle(L, f"nacht/r40_levels_{m}.pkl"); print(m, flush=True)
    e = pd.DataFrame(rows); e.to_pickle("nacht/r40.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); f = lambda v: f"{v:.2f}"
    print("\n== Median-PF je Block/Marke/Art (alle Maerkte, Ziele, Filter)"); print(e.groupby(["block", "art"]).pf.median().unstack().to_string(float_format=f))
    print(e.groupby(["marke", "art"]).pf.median().unstack().to_string(float_format=f))
    g = e[(e.pf_is > 1.2) & (e.pf_oos > 1.2) & (e.jahre_plus >= 4) & (e.n >= 60)].sort_values("pf", ascending=False)
    print("\n== stabil"); print(g.head(50).to_string(index=False, float_format=f))
    print("\nAnteil Varianten mit PF > 1:", round((e.pf > 1).mean(), 2), "| IS>1 und OOS>1:", round(((e.pf_is > 1) & (e.pf_oos > 1)).mean(), 2))
    g2 = e[(e.pf_oos > 1.3)].copy(); g2["n_2024_26"] = (g2.n * 0).astype(int)
    print("\n== beste nach 2024-2026 (PF 2024-26 > 1,3)"); print(e[e.pf_oos > 1.3].sort_values("pf_oos", ascending=False).head(40).to_string(index=False, float_format=f))
