# Runde 68: ICT-Tagesablauf (Killzones Asien / London / New York) als Strategien und Filter.
#  1) Asien-Range + London-Manipulation (nimmt genau eine Seite der Asien-Spanne) -> NY-Umkehr in die Gegenrichtung, Stop hinter dem London-Extrem.
#  2) Asien-Expansion + London-Konsolidierung -> NY-Fortsetzung in Asien-Richtung: Ausbruch aus der London-Spanne, Stop andere Seite.
#  3) Asien-Range + London-Expansion -> NY-Konsolidierung (Filter: keine NY-Ausbrueche)   4) Search & Destroy (London nimmt beide Seiten) -> Filter.
# Asien = 18:00-02:00 NY, London = 02:00-05:00 (Killzone) oder 02:00-08:00. NY-Einstieg 08:00-11:00 oder 09:30-11:30.
import sys, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, lib
from trend5 import trend_minute
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp()
rows = []; SPEICHER = {}; TAGE = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    nm = d.nymin; tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); atrd = (tg.H - tg.L).rolling(14).mean().shift()
    asia = d[(nm >= 1080) | (nm < 120)].groupby("tag").agg(AO=("o", "first"), AC=("c", "last"), AH=("h", "max"), AL=("l", "min"))
    minst = 3 * (2 * tick * pv + 1.24) / pv
    for le in (300, 480):
        lon = d[(nm >= 120) & (nm < le)].groupby("tag").agg(LH=("h", "max"), LL=("l", "min"), LC=("c", "last"))
        X = asia.join(lon, how="inner").join(atrd.rename("A"), how="inner").dropna()
        ar = X.AH - X.AL; lr = X.LH - X.LL
        oben = X.LH > X.AH; unten = X.LL < X.AL
        klasse = pd.Series("sonst", index=X.index)
        exp_a = (ar >= 0.4 * X.A) & ((X.AC - X.AO).abs() >= 0.6 * ar)
        klasse[exp_a & (lr <= 0.6 * ar)] = "Asien-Expansion + London-Konsolidierung"
        klasse[~exp_a & (oben ^ unten)] = "London-Manipulation"
        klasse[~exp_a & (oben ^ unten) & (np.where(oben, X.LC - X.AH, X.AL - X.LC) >= 0.2 * X.A)] = "London-Expansion"
        klasse[oben & unten] = "Search & Destroy"
        TAGE[(m, le)] = klasse
        for von, bis in ((480, 660), (570, 690)):
            y = d[(nm >= von) & (nm < bis)].join(X, on="tag", how="inner"); y["kl"] = y.tag.map(klasse)
            S = {}
            # 1) Umkehr nach Manipulation: Richtung gegen die genommene Seite
            u = y[y.kl == "London-Manipulation"].copy(); u["dr"] = np.where(u.LL < u.AL, 1, -1)
            ext = np.where(u.dr == 1, u.LL, u.LH)
            for trig in ("Markt zum Fensterstart", "Schluss ueber/unter London-Mitte"):
                if trig.startswith("Markt"): e = u[u.nymin == von]
                else:
                    mid = (u.LH + u.LL) / 2; e = u[((u.dr == 1) & (u.c > mid)) | ((u.dr == -1) & (u.c < mid))].groupby("tag").head(1)
                ex_ = np.where(e.dr == 1, e.LL, e.LH); px = e.o.to_numpy() if trig.startswith("Markt") else e.c.to_numpy()
                t0 = e.t.to_numpy() if trig.startswith("Markt") else e.t_close.to_numpy()
                S[f"Umkehr nach London-Manipulation, {trig}"] = (t0, e.dr.to_numpy(), np.abs(px - ex_) + 2 * tick, np.abs(np.where(e.dr == 1, e.AH, e.AL) - px), e.t_close.to_numpy())
            # 2) Fortsetzung: Asien-Expansion + London-Konsolidierung, Ausbruch aus London-Spanne in Asien-Richtung
            f = y[y.kl == "Asien-Expansion + London-Konsolidierung"].copy(); f["dr"] = np.sign(f.AC - f.AO).astype(int)
            e = f[((f.dr == 1) & (f.c > f.LH)) | ((f.dr == -1) & (f.c < f.LL))].groupby("tag").head(1)
            S["Fortsetzung nach Asien-Expansion"] = (e.t_close.to_numpy(), e.dr.to_numpy(), np.where(e.dr == 1, e.c - e.LL, e.LH - e.c) + 2 * tick, np.zeros(len(e)), e.t_close.to_numpy())
            for sn, (t0, dr, st, zasia, tk) in S.items():
                tv = dr * pd.Series(tt, index=d.t_close.to_numpy()).reindex(tk).fillna(0).to_numpy()
                for (tn, tmin), (zn, z) in itertools.product((("-", -9), ("T>=2", 2), ("T>=3", 3)),
                                                             (("2R", lambda s_, za: 2 * s_), ("3R", lambda s_, za: 3 * s_), ("1R", lambda s_, za: s_),
                                                              ("bis Schluss", lambda s_, za: np.zeros(len(s_))), ("Gegenseite Asien", lambda s_, za: np.where(za > 0.5 * s_, za, 2 * s_)))):
                    mk = (st >= minst) & (tv >= tmin)
                    if mk.sum() < 25: continue
                    a = pd.DataFrame({"t": t0[mk].astype(np.int64), "dir": dr[mk].astype(np.int64), "typ": 0, "px": 0.0, "stop": st[mk], "ziel": z(st[mk], zasia[mk]), "bis": 0})
                    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                    if len(tr) < 25: continue
                    R = tr.R.to_numpy(); ta = tr.t_aus.to_numpy()
                    key = (m, f"{sn} | London bis {le // 60:02d}:00 | NY {von // 60:02d}:{von % 60:02d}-{bis // 60:02d}:{bis % 60:02d} | {tn} | {zn}")
                    rows.append(dict(m=m, strategie=key[1], n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(),
                                     pf_21_24=scalp.pf(R[ta < T25]), pf_25_26=scalp.pf(R[ta >= T25])))
                    SPEICHER[key] = tr[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r68.pkl"); pickle.dump(dict(TR=SPEICHER, TAGE=TAGE), open("nacht/r68_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 110); pd.set_option("display.max_rows", 200); F = lambda v: f"{v:.2f}"
print("\n== Haeufigkeit der Tagesablaeufe (London bis 05:00)")
for m in ("MGC", "MNQ", "ES", "MCL"): print(m, TAGE[(m, 300)].value_counts(normalize=True).round(2).to_dict())
print(f"\n== {len(e)} Kombis; robust (PF 2021-24 >= 1,2 und 2025/26 >= 1,2, >= 40 Trades):")
r = e[(e.pf_21_24 >= 1.2) & (e.pf_25_26 >= 1.2) & (e.n >= 40)].sort_values("avgR", ascending=False)
print(len(r)); print(r.head(40).to_string(index=False, float_format=F))
print("\n== Median-PF je Grundidee"); e["idee"] = e.strategie.str.split(",").str[0].str.split(" \\|").str[0]
print(e.groupby(["m", "idee"])[["pf", "pf_21_24", "pf_25_26"]].median().to_string(float_format=F))
