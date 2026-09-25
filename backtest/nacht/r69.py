# Runde 69: neue Ideen aus dem Internet
#  SB  ICT Silver Bullet (03-04 / 10-11 / 14-15 NY): Sweep des 2-Stunden-Extrems, dann erste FVG in Gegenrichtung, Limit an der FVG-Kante,
#      Stop hinter dem Sweep, Ziel 1-3R, raus spaetestens 2 h nach Fensterende.
#  SMT ES/MNQ: im Fenster macht der eine Markt ein neues 60-min-Tief (Hoch), der andere nicht -> Umkehr handeln (auf MNQ oder MES).
#  IM  Intraday-Momentum (Gao/Han/Li/Zhou, JFE 2018): Richtung Vortagesschluss -> 10:00 bestimmt Einstieg 15:00/15:30, raus 16:00.
#  PO3 Midnight-/True-Open (00:00 / 06:00): Preis war unter der Eroeffnung (Manipulation) und schliesst wieder darueber -> Long (gespiegelt Short).
#  EIA Oel mittwochs: Ausbruch 10:30-10:35. NEWS 08:30-Ausbruch (alle Tage / nur 1. Freitag im Monat).
#  FIX Gold London-PM-Fix 10:00: starke Bewegung 08:20->10:00 wird ab 10:00 ausgeblendet (auch MES/MNQ).
#  FPFVG erste FVG nach 09:30 (09:31-10:00), Limit beim Ruecklauf in die Luecke, Stop Kerze 1, gueltig bis 11:00.
import sys, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, lib
from trend5 import trend_minute
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp()
rows = []; SPEICHER = {}
def lauf(m, SA, tick, pv, a, flat=970):
    if len(a) < 25: return None
    tr = lib.backtest(SA, a.sort_values("t").reset_index(drop=True), flat=flat, tick=tick, pv=pv, fee=1.24)
    return tr if len(tr) >= 25 else None
def speichern(m, name, tr):
    R = tr.R.to_numpy(); y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy()
    jpf = [scalp.pf(R[y == j]) for j in (2022, 2023, 2024, 2025)]
    rows.append(dict(m=m, strategie=name, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_min_jahr=np.nanmin(jpf),
                     pf_21_24=scalp.pf(R[y <= 2024]), pf_25_26=scalp.pf(R[y >= 2025])))
    SPEICHER[(m, name)] = tr[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)
D = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60; D[m] = d
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = D[m]
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(); tcl = d.t_close.to_numpy(); tag = d.tag.to_numpy()
    tt = trend_minute(m).reindex(tcl).fillna(0).to_numpy(); minst = 3 * (2 * tick * pv + 1.24) / pv
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); atrd = d.tag.map((tg.H - tg.L).rolling(14).mean().shift()).to_numpy()
    wt = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); wday = wt.dt.dayofweek.to_numpy(); mday = wt.dt.day.to_numpy()
    tagstart = np.r_[True, tag[1:] != tag[:-1]]; starts = np.flatnonzero(tagstart); ends = np.r_[starts[1:], len(t)]
    def auftr(idx, dr, st, crv, typ=0, px=None, bis=None, tv_min=-9):
        idx = np.asarray(idx, int); dr = np.asarray(dr, int); st = np.asarray(st, float)
        mk = (st >= minst) & (dr * tt[idx] >= tv_min)
        return pd.DataFrame({"t": (t[idx] + 60 if typ == 0 else t[idx] + 60)[mk].astype(np.int64), "dir": dr[mk], "typ": typ, "px": (np.zeros(len(idx)) if px is None else np.asarray(px))[mk],
                             "stop": st[mk], "ziel": crv * st[mk], "bis": (np.zeros(len(idx)) if bis is None else np.asarray(bis))[mk].astype(np.int64)})
    # ---------- Silver Bullet
    hh = pd.Series(h).rolling(120).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(120).min().shift(1).to_numpy()
    for w0 in (180, 600, 840):
        E = []
        for s0, s1 in zip(starts, ends):
            w = np.flatnonzero((nm[s0:s1] >= w0) & (nm[s0:s1] < w0 + 60)) + s0
            if len(w) < 30: continue
            sw = None
            for k in w:
                if h[k] > hh[k] and c[k] < hh[k]: sw = (k, -1, h[k]); break
                if l[k] < ll[k] and c[k] > ll[k]: sw = (k, 1, l[k]); break
            if sw is None: continue
            k0, dr, ext = sw
            for k in w[w > k0 + 1]:
                if dr == -1 and h[k] < l[k - 2] and c[k - 1] < o[k - 1]:
                    E.append((k, -1, h[k], ext + tick - h[k], c[k], ext + tick - c[k], t[w[-1]] + 60)); break
                if dr == 1 and l[k] > h[k - 2] and c[k - 1] > o[k - 1]:
                    E.append((k, 1, l[k], l[k] - (ext - tick), c[k], c[k] - (ext - tick), t[w[-1]] + 60)); break
        if not E: continue
        E = np.array(E); k = E[:, 0].astype(int); dr = E[:, 1].astype(int)
        for (tn, tv), crv, art in itertools.product((("-", -9), ("T>=2", 2)), (1.0, 2.0, 3.0), ("Limit an FVG", "Markt bei FVG")):
            a = auftr(k, dr, E[:, 3] if art.startswith("Limit") else E[:, 5], crv, typ=1 if art.startswith("Limit") else 0,
                      px=E[:, 2] if art.startswith("Limit") else None, bis=E[:, 6] if art.startswith("Limit") else None, tv_min=tv)
            tr = lauf(m, SA, tick, pv, a, flat=min(970, w0 + 180))
            if tr is not None: speichern(m, f"Silver Bullet {w0 // 60:02d}-{w0 // 60 + 1:02d} | {art} | {tn} | {crv:g}R", tr)
    # ---------- Midnight Open / True Open (PO3)
    for on, omin in (("Midnight Open 00:00", 0), ("True Open 06:00", 360)):
        E = []
        for s0, s1 in zip(starts, ends):
            seg = np.arange(s0, s1); z = seg[nm[seg] == omin]
            if len(z) == 0: continue
            mo = o[z[0]]; win = seg[(nm[seg] >= 510) & (nm[seg] < 660)]
            if len(win) == 0: continue
            lo_ = l[z[0]:win[0]].min() if win[0] > z[0] else mo; hi_ = h[z[0]:win[0]].max() if win[0] > z[0] else mo
            for k in win:
                lo_ = min(lo_, l[k]); hi_ = max(hi_, h[k])
                if lo_ < mo - 2 * tick and c[k] > mo and c[k - 1] <= mo: E.append((k, 1, c[k] - lo_ + tick)); break
                if hi_ > mo + 2 * tick and c[k] < mo and c[k - 1] >= mo: E.append((k, -1, hi_ - c[k] + tick)); break
        if not E: continue
        E = np.array(E)
        for (tn, tv), crv in itertools.product((("-", -9), ("T>=2", 2)), (1.0, 2.0, 3.0, 0.0)):
            tr = lauf(m, SA, tick, pv, auftr(E[:, 0].astype(int), E[:, 1].astype(int), E[:, 2], crv, tv_min=tv))
            if tr is not None: speichern(m, f"PO3 {on} | 08:30-11:00 | {tn} | {'bis Schluss' if crv == 0 else f'{crv:g}R'}", tr)
    # ---------- Intraday-Momentum
    if m in ("ES", "MNQ", "MGC", "MCL"):
        vs = pd.Series(c[nm == 959], index=tag[nm == 959]); vs = vs[~vs.index.duplicated()].shift(1)
        for ein in (900, 930):
            E = []
            for s0, s1 in zip(starts, ends):
                seg = np.arange(s0, s1); z10 = seg[nm[seg] == 599]; ze = seg[nm[seg] == ein - 1]
                if len(z10) == 0 or len(ze) == 0 or tag[s0] not in vs.index or np.isnan(vs[tag[s0]]) or np.isnan(atrd[s0]): continue
                r1 = c[z10[0]] - vs[tag[s0]]
                if abs(r1) < 0.1 * atrd[s0]: continue
                E.append((ze[0], int(np.sign(r1)), 0.25 * atrd[s0]))
            if not E: continue
            E = np.array(E)
            for tn, tv in (("-", -9), ("T>=2", 2)):
                tr = lauf(m, SA, tick, pv, auftr(E[:, 0].astype(int), E[:, 1].astype(int), E[:, 2], 0.0, tv_min=tv), flat=960)
                if tr is not None: speichern(m, f"Intraday-Momentum ein {ein // 60}:{ein % 60:02d} raus 16:00 | {tn}", tr)
    # ---------- News 08:30 / EIA 10:30 (Oel mittwochs)
    for nn, (s0_, n_), tagfilt in (("News 08:30 alle Tage", (510, 5), None), ("News 08:30 nur 1. Freitag", (510, 5), "nfp"),
                                    ("EIA 10:30 mittwochs", (630, 5), "mi"), ("10:30-Ausbruch alle Tage", (630, 5), None)):
        if nn.startswith("EIA") and m != "MCL": continue
        a0 = scalp.orb(d, tick, s0_, n_, 1, fenster=60); j = np.searchsorted(tcl, a0.t.to_numpy()); ok = j < len(t)
        j = j[ok]; dr = a0.dir.to_numpy()[ok].astype(int); st = a0.stop.to_numpy()[ok]
        if tagfilt == "nfp": sel = (wday[j] == 4) & (mday[j] <= 7)
        elif tagfilt == "mi": sel = wday[j] == 2
        else: sel = np.ones(len(j), bool)
        for (tn, tv), crv in itertools.product((("-", -9), ("T>=2", 2)), (1.0, 2.0, 3.0)):
            tr = lauf(m, SA, tick, pv, auftr(j[sel], dr[sel], st[sel], crv, tv_min=tv))
            if tr is not None: speichern(m, f"{nn} | {tn} | {crv:g}R", tr)
    # ---------- London-Fix 10:00 ausblenden
    op820 = 500
    E = []
    for s0, s1 in zip(starts, ends):
        seg = np.arange(s0, s1); a_ = seg[nm[seg] == op820]; b_ = seg[nm[seg] == 599]
        if len(a_) == 0 or len(b_) == 0 or np.isnan(atrd[s0]): continue
        mv = c[b_[0]] - o[a_[0]]
        if abs(mv) < 0.3 * atrd[s0]: continue
        dr = -int(np.sign(mv)); ext = h[a_[0]:b_[0] + 1].max() if dr == -1 else l[a_[0]:b_[0] + 1].min()
        E.append((b_[0], dr, abs(ext - c[b_[0]]) + 2 * tick))
    if E:
        E = np.array(E)
        for crv, fl in ((1.0, 970), (2.0, 970), (0.0, 720)):
            tr = lauf(m, SA, tick, pv, auftr(E[:, 0].astype(int), E[:, 1].astype(int), E[:, 2], crv), flat=fl)
            if tr is not None: speichern(m, f"Fix 10:00 ausblenden | {'bis 12:00' if crv == 0 else f'{crv:g}R'}", tr)
    # ---------- First Presented FVG 09:30
    E = []
    for s0, s1 in zip(starts, ends):
        seg = np.arange(s0, s1); w = seg[(nm[seg] >= 571) & (nm[seg] < 600)]
        for k in w:
            if l[k] > h[k - 2]: E.append((k, 1, l[k], l[k] - l[k - 2] + tick)); break
            if h[k] < l[k - 2]: E.append((k, -1, h[k], h[k - 2] - h[k] + tick)); break
    if E:
        E = np.array(E); k = E[:, 0].astype(int); bis = np.array([t[i] + 60 + (660 - nm[i]) * 60 for i in k])
        for (tn, tv), crv in itertools.product((("-", -9), ("T>=2", 2)), (1.0, 2.0, 3.0)):
            tr = lauf(m, SA, tick, pv, auftr(k, E[:, 1].astype(int), E[:, 3], crv, typ=1, px=E[:, 2], bis=bis, tv_min=tv))
            if tr is not None: speichern(m, f"First Presented FVG 09:30 | Limit | {tn} | {crv:g}R", tr)
    print(m, len(rows), flush=True)
# ---------- SMT ES / MNQ
x = D["ES"][["t", "h", "l", "c", "nymin", "tag"]].merge(D["MNQ"][["t", "h", "l", "c"]], on="t", suffixes=("_es", "_nq"))
for win, (w0, w1) in (("08:00-11:00", (480, 660)), ("09:30-11:30", (570, 690))):
    for L_ in (30, 60):
        le = x.l_es.rolling(L_).min().shift(1); ln = x.l_nq.rolling(L_).min().shift(1); he = x.h_es.rolling(L_).max().shift(1); hn = x.h_nq.rolling(L_).max().shift(1)
        zeit = (x.nymin >= w0) & (x.nymin < w1)
        sig = pd.Series(0, index=x.index)
        sig[zeit & (((x.l_es < le) & (x.l_nq >= ln)) | ((x.l_nq < ln) & (x.l_es >= le)))] = 1
        sig[zeit & (((x.h_es > he) & (x.h_nq <= hn)) | ((x.h_nq > hn) & (x.h_es <= he)))] = -1
        y = x[sig != 0].assign(dr=sig[sig != 0]).groupby("tag").head(1)
        for ziel_m in ("MNQ", "ES"):
            tick, pv = markt.SPEC[ziel_m]; d = D[ziel_m]; minst = 3 * (2 * tick * pv + 1.24) / pv
            SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
            suf = "_nq" if ziel_m == "MNQ" else "_es"; lo_ = (ln if ziel_m == "MNQ" else le)[y.index]; hi_ = (hn if ziel_m == "MNQ" else he)[y.index]
            ext = np.where(y.dr == 1, np.minimum(y["l" + suf], lo_), np.maximum(y["h" + suf], hi_))
            st = np.abs(y["c" + suf].to_numpy() - ext) + tick
            for crv in (1.0, 2.0, 3.0):
                mk = st >= minst
                a = pd.DataFrame({"t": y.t.to_numpy()[mk] + 60, "dir": y.dr.to_numpy()[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": crv * st[mk], "bis": 0})
                tr = lauf(ziel_m, SA, tick, pv, a)
                if tr is not None: speichern(ziel_m, f"SMT ES/MNQ {win} | {L_} min | {crv:g}R", tr)
print("SMT", len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r69.pkl"); pickle.dump(SPEICHER, open("nacht/r69_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 80); pd.set_option("display.max_rows", 300); F = lambda v: f"{v:.2f}"
e["idee"] = e.strategie.str.split(" \\|").str[0]
print(f"\n{len(e)} Kombis\n== je Idee und Markt: Median-PF, bester PF, bester 'jedes Jahr >= 1'-Kandidat")
print(e.groupby(["idee", "m"]).agg(n=("n", "median"), pf_median=("pf", "median"), pf_max=("pf", "max"), robust=("pf_min_jahr", lambda s: (s >= 1.0).sum())).to_string(float_format=F))
r = e[(e.pf >= 1.3) & (e.pf_min_jahr >= 1.0) & (e.n >= 50)].sort_values("avgR", ascending=False)
print(f"\n== robust (PF >= 1,3, jedes Jahr 2022-25 PF >= 1,0, >= 50 Trades): {len(r)}"); print(r.head(40).to_string(index=False, float_format=F))
