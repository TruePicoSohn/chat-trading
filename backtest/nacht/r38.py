# Runde 38: Strategien aus Studien/Internet auf 1m-Daten (Gold, Oel, MES, MNQ)
#  S1 Intraday-Momentum (Gao et al.): Richtung erste halbe Stunde -> letzte halbe Stunde
#  S2 Initial-Balance-Ausbruch Gold (tradethatswing): IB 9:30-10:30, Limit 25 % zurueck in die IB, Stop 60 % IB, Ziel 50 % IB
#  S3 ORB 15m mit hoher Trefferquote (tradethatswing NQ): 5m-Schluss ausserhalb, Stop Gegenseite, Ziel 50 % der Spanne
#  S4 Crabel "Stretch": Eroeffnung +/- 10-Tage-Schnitt von min(H-O, O-L)
#  S5 Gap-Fill (Aktienindex): Eroeffnungsluecke zum Vortagesschluss ausblenden
#  S6 Sweep der Nachtspanne (ICT "Judas Swing"), S7 Turtle Soup am Vortageshoch/-tief, S8 VWAP-2-Sigma-Umkehr
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt, scalp
from trend5 import trend_minute
RTH = {"MGC": (500, 810), "MCL": (540, 870), "ES": (570, 960), "MNQ": (570, 960)}      # Handelszeit (Beginn, Schluss) in NY-Minuten
def vorbereiten(m):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L
    ru = (((r == r.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)).astype(bool)
    return tick, pv, d, tt, ru, r.rolling(14).mean().shift()
def bar_at(d, minute):      # Kerze, die um 'minute' beginnt, je Tag
    x = d[d.nymin == minute]; return x.drop_duplicates("tag").set_index("tag")
def auftrag(d, tt, ru, idx, dr, stop, ziel, typ=0, px=0.0, bis=0, t=None):
    idx = np.asarray(idx, np.int64); dr = np.asarray(dr, np.int64)
    return pd.DataFrame({"t": d.t_close.to_numpy()[idx] if t is None else t, "dir": dr, "typ": typ, "px": px, "stop": stop, "ziel": ziel, "bis": bis,
                         "trend": dr * tt[idx], "ruhig": d.tag.map(ru).fillna(False).to_numpy()[idx]})
def lauf(SA, a, tick, pv, flat=970):
    a = a[np.isfinite(a.stop) & (a.stop > 0)].reset_index(drop=True)
    if a.empty: return pd.DataFrame()
    tr = lib.backtest(SA, a, flat=flat, tick=tick, pv=pv, fee=1.24); return tr[tr.ok == 1]
def strategien(m):
    tick, pv, d, tt, ru, atr = vorbereiten(m); s0, s1 = RTH[m]
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    ix = pd.Series(np.arange(len(d)), index=d.index); out = {}
    tags = d.tag.unique(); A = atr
    # ---------- S1 Intraday-Momentum
    vs = bar_at(d, s1 - 1).c.shift()                         # Vortagesschluss (Kerze vor Handelsschluss)
    e30 = bar_at(d, s0 + 29); l30 = bar_at(d, s1 - 60); l30e = bar_at(d, s1 - 31); ein = bar_at(d, s1 - 30)
    k = pd.concat([vs.rename("vs"), e30.c.rename("c30"), l30.o.rename("o12"), l30e.c.rename("c12"), ein.index.to_series().rename("x")], axis=1).dropna()
    k["j"] = bar_at(d, s1 - 31).loc[k.index, "t"].map(pd.Series(np.arange(len(d)), index=d.t)).to_numpy()
    r1 = np.sign(k.c30 - k.vs); r12 = np.sign(k.c12 - k.o12); sd = A.reindex(k.index).to_numpy() * 0.5
    for nm, dr, mk in (("S1 Momentum erste 30min", r1, r1 != 0), ("S1 Momentum erste+vorletzte 30min", r1, (r1 != 0) & (r1 == r12))):
        a = auftrag(d, tt, ru, k.j.to_numpy()[mk], dr[mk], sd[mk], 0.0)
        out[nm] = lauf(SA, a, tick, pv, flat=s1)
    # ---------- S2 Initial Balance (9:30-10:30 NY) - fuer alle Maerkte gleich
    ib = d[(d.nymin >= 570) & (d.nymin < 630)].groupby("tag").agg(H=("h", "max"), L=("l", "min"), n=("h", "size"))
    ib = ib[ib.n >= 55]; x = d[(d.nymin >= 630) & (d.nymin < 900)].join(ib, on="tag", how="inner")
    x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1); w = (x.H - x.L).to_numpy(); dr = np.where(x.c > x.H, 1, -1)
    okw = (w / x.c.to_numpy() >= 0.003) & (w / x.c.to_numpy() <= 0.015)
    lim = np.where(dr == 1, x.H - 0.25 * w, x.L + 0.25 * w); j = ix[x.index].to_numpy()
    for nm, zi in (("S2 IB Limit, Ziel 50% IB ab Einstieg", 0.5 * w), ("S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg)", 0.75 * w)):
        for filt in ("mit Groessenfilter", "ohne Groessenfilter"):
            mk = okw if filt.startswith("mit") else np.ones(len(w), bool)
            a = auftrag(d, tt, ru, j[mk], dr[mk], 0.6 * w[mk], zi[mk], typ=1, px=lim[mk], bis=d.t.to_numpy()[j[mk]] + 6 * 3600)
            out[f"{nm} ({filt})"] = lauf(SA, a, tick, pv)
    a = auftrag(d, tt, ru, j[okw], dr[okw], 0.6 * w[okw], 0.5 * w[okw])                     # Markt beim Ausbruch statt Limit
    out["S2 IB Markt beim Ausbruch, Stop 60%, Ziel 50%"] = lauf(SA, a, tick, pv)
    # ---------- S3 ORB 15m, 5m-Schluss ausserhalb, Ziel 50 % der Spanne
    for st0 in sorted({s0, 570}):
        orr = d[(d.nymin >= st0) & (d.nymin < st0 + 15)].groupby("tag").agg(H=("h", "max"), L=("l", "min"), n=("h", "size")); orr = orr[orr.n >= 14]
        x = d[(d.nymin >= st0 + 15) & (d.nymin < s1 - 60) & ((d.nymin - st0) % 5 == 4)].join(orr, on="tag", how="inner")   # 5m-Schluss = letzte Minute jeder 5m-Kerze
        c5 = x.c; x = x[(c5 > x.H) | (c5 < x.L)].groupby("tag").head(1)
        w = (x.H - x.L).to_numpy(); dr = np.where(x.c > x.H, 1, -1); stp = np.where(dr == 1, x.c - x.L, x.H - x.c) + 2 * tick; j = ix[x.index].to_numpy()
        okw = w / x.c.to_numpy() <= 0.008; wt = pd.to_datetime(x.t, unit="s").dt.dayofweek.to_numpy(); okt = ~np.isin(wt, [0, 3])
        for zn, zf in (("Ziel 50% Spanne", 0.5), ("Ziel 100% Spanne", 1.0)):
            a = auftrag(d, tt, ru, j[okw], dr[okw], stp[okw], zf * w[okw]); out[f"S3 ORB15 {st0//60}:{st0%60:02d} 5m-Schluss, {zn}"] = lauf(SA, a, tick, pv)
            mk = okw & okt; a = auftrag(d, tt, ru, j[mk], dr[mk], stp[mk], zf * w[mk]); out[f"S3 ORB15 {st0//60}:{st0%60:02d} 5m-Schluss, {zn}, ohne Mo/Do"] = lauf(SA, a, tick, pv)
    # ---------- S4 Crabel Stretch
    rth = d[(d.nymin >= s0) & (d.nymin < s1)]; g = rth.groupby("tag").agg(O=("o", "first"), H=("h", "max"), L=("l", "min"))
    stretch = np.minimum(g.H - g.O, g.O - g.L).rolling(10).mean().shift()
    x = rth[rth.nymin < s1 - 60].join(pd.DataFrame({"O": g.O, "S": stretch}), on="tag", how="inner")
    x = x[(x.c > x.O + x.S) | (x.c < x.O - x.S)].groupby("tag").head(1); dr = np.where(x.c > x.O, 1, -1); j = ix[x.index].to_numpy()
    stp = np.abs(x.c - x.O).to_numpy() + 2 * tick
    for zn, zk in (("Ziel 1R", 1), ("Ziel 2R", 2), ("bis Schluss", 0)):
        a = auftrag(d, tt, ru, j, dr, stp, zk * stp); out[f"S4 Stretch, Stop Eroeffnung, {zn}"] = lauf(SA, a, tick, pv, flat=s1)
    # ---------- S5 Gap-Fill (Eroeffnung vs. Vortagesschluss)
    op = bar_at(d, s0); k = pd.concat([op.o.rename("O"), vs.rename("VS"), A.rename("A")], axis=1).dropna()
    gap = (k.O - k.VS); rel = (gap.abs() / k.A).to_numpy(); mk = (rel >= 0.1) & (rel <= 0.6)
    jj = op.loc[k.index, "t"].map(pd.Series(np.arange(len(d)), index=d.t)).to_numpy()
    dr = -np.sign(gap.to_numpy()).astype(int); ga = gap.abs().to_numpy()
    for zn, sf in (("Stop 1x Luecke", 1.0), ("Stop 0,5x Luecke", 0.5)):
        a = auftrag(d, tt, ru, jj[mk], dr[mk], sf * ga[mk] + 2 * tick, ga[mk]); out[f"S5 Gap-Fill, Ziel Vortagesschluss, {zn}"] = lauf(SA, a, tick, pv, flat=min(s1, s0 + 150))
    # ---------- S6 Sweep Nachtspanne / S7 Turtle Soup Vortag
    nacht = d[(d.nymin >= 1080) | (d.nymin < s0)].groupby("tag").agg(H=("h", "max"), L=("l", "min"))
    vt = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")).shift()
    for snm, lev, bis in (("S6 Sweep Nachtspanne", nacht, s0 + 90), ("S7 Turtle Soup Vortag", vt, s0 + 150)):
        x = d[(d.nymin >= s0) & (d.nymin < bis)].join(lev, on="tag", how="inner")
        sS = (x.h > x.H) & (x.c < x.H); sL = (x.l < x.L) & (x.c > x.L); x = x[sS | sL].groupby("tag").head(1)
        dr = np.where((x.h > x.H) & (x.c < x.H), -1, 1); stp = np.where(dr == -1, x.h - x.c, x.c - x.l) + 2 * tick; j = ix[x.index].to_numpy()
        mitte = np.abs(x.c - (x.H + x.L) / 2).to_numpy()
        for zn, zi in (("Ziel 2R", 2 * stp), ("Ziel 3R", 3 * stp), ("Ziel Spannenmitte", mitte)):
            a = auftrag(d, tt, ru, j, dr, stp, zi); out[f"{snm}, {zn}"] = lauf(SA, a, tick, pv)
    # ---------- S8 VWAP 2-Sigma-Umkehr (10:00 bis 1h vor Schluss)
    tp = (d.h + d.l + d.c) / 3; vv = d.v.replace(0, np.nan).fillna(0) + 1e-9
    cv = (tp * vv).groupby(d.tag).cumsum() / vv.groupby(d.tag).cumsum(); var = (tp * tp * vv).groupby(d.tag).cumsum() / vv.groupby(d.tag).cumsum() - cv ** 2
    sdv = np.sqrt(var.clip(lower=0)); ob = cv + 2 * sdv; un = cv - 2 * sdv
    zeit = (d.nymin >= max(s0 + 30, 600)) & (d.nymin < s1 - 60)
    sS = zeit & (d.c.shift() > ob.shift()) & (d.c < ob); sL = zeit & (d.c.shift() < un.shift()) & (d.c > un)
    x = d[sS | sL]; dr = np.where(sS[x.index], -1, 1); j = ix[x.index].to_numpy()
    ext = np.where(dr == -1, d.h.rolling(5).max().to_numpy()[j] - x.c.to_numpy(), x.c.to_numpy() - d.l.rolling(5).min().to_numpy()[j]) + 2 * tick
    zi = np.abs(x.c.to_numpy() - cv.to_numpy()[j])
    a = auftrag(d, tt, ru, j, dr, ext, zi); out["S8 VWAP 2 Sigma, Ziel VWAP"] = lauf(SA, a, tick, pv)
    a = auftrag(d, tt, ru, j, dr, ext, 2 * ext); out["S8 VWAP 2 Sigma, Ziel 2R"] = lauf(SA, a, tick, pv)
    return out
if __name__ == "__main__":
    rows = []; alle = []
    for m in ("MGC", "MCL", "ES", "MNQ"):
        for nm, tr in strategien(m).items():
            if tr is None or len(tr) == 0: continue
            y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy()
            for fn, mk in (("ohne", np.ones(len(tr), bool)), ("Trend>=3 mit", tr.trend.to_numpy() >= 3), ("Trend<=-3 gegen", tr.trend.to_numpy() <= -3),
                           ("ruhig", tr.ruhig.to_numpy().astype(bool)), ("ruhig+Trend>=3", tr.ruhig.to_numpy().astype(bool) & (tr.trend.to_numpy() >= 3))):
                R = tr.R.to_numpy()[mk]; yy = y[mk]
                if len(R) < 25: continue
                rows.append(dict(m=m, strat=nm, filter=fn, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(),
                                 pf_is=scalp.pf(R[yy <= 2023]), pf_oos=scalp.pf(R[yy >= 2024]), jahre_plus=sum(R[yy == a].sum() > 0 for a in range(2022, 2027))))
            alle.append(tr.assign(m=m, strat=nm))
        print(m, "fertig", flush=True)
    e = pd.DataFrame(rows); e.to_pickle("nacht/r38.pkl"); pd.concat(alle).to_pickle("nacht/r38_tr.pkl")
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 55); f = lambda v: f"{v:.2f}"
    print("\n== ohne Filter"); print(e[e["filter"] == "ohne"].sort_values(["m", "pf"], ascending=[True, False]).to_string(index=False, float_format=f))
    g = e[(e.pf_is > 1.2) & (e.pf_oos > 1.2) & (e.jahre_plus >= 4) & (e.n >= 50)].sort_values("pf", ascending=False)
    print("\n== stabil (IS und OOS > 1,2, >= 4 von 5 Jahren plus, >= 50 Trades)"); print(g.to_string(index=False, float_format=f))
