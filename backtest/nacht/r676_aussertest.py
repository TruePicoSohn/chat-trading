# r676 Teil 1-3: Vorab nacht/r676_vorab.json (Commit 2a5ba9e). Vorwochen-Ausbruch (W-A, Code unveraendert aus r675) auf nie gesehenen Daten:
# Teil 1 NQ-Minuten 2010-06..2020-12, Teil 2 DAX/Nikkei/FTSE Tageskerzen (ohne Stop, Info), Teil 3 MNQ-Ticks (5 s) gegen 1-Min (Info).
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0]; exec(src)
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
BL_NQ = [("2010-12", 2010, 2012), ("2013-15", 2013, 2015), ("2016-18", 2016, 2018), ("2019-20", 2019, 2020)]


def kerzen(t, O, H, L, C, bar):
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
    DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64); d0 = int(DAYR.min())
    return dict(MO=O.astype(np.float64), MH=H.astype(np.float64), ML=L.astype(np.float64), MC=C.astype(np.float64), TSR=((sod - 64800) % 86400).astype(np.int64),
                DAYR=DAYR - d0, d0=d0, bar=bar, tick=0.25)


def w_ereignisse(D, start):
    S, lev = sitzungen(D, "x"); up, dn, runH, runL = lev["W"]
    basis = ((S.wt < 5) & (S.jahr >= start) & np.isfinite(S.ATR) & (S.kX < S.b) & (S.kE > S.a) & (S.kX > S.kE)).to_numpy()
    tU = np.full(len(S), D["tick"]); upok = basis & np.isfinite(up) & (runH < up + tU); dnok = basis & np.isfinite(dn) & (runL > dn - tU); sel = np.flatnonzero(upok | dnok)
    Z = []
    for setup, st, R in itertools.product(SETUPS, STOPS, ZIELE):
        s_, side, d, j0, p, gL, gS = ereignisse(D["MO"], D["MH"], D["ML"], D["MC"], D["TSR"], sel.astype(np.int64), S.a.values[sel].astype(np.int64),
                                                S.kE.values[sel].astype(np.int64), S.kX.values[sel].astype(np.int64), S.b.values[sel].astype(np.int64),
                                                np.nan_to_num(up[sel]), np.nan_to_num(dn[sel]), upok[sel], dnok[sel], tU[sel], tU[sel], S.ATR.values[sel] * st, setup == "A", R, D["bar"])
        Z.append(pd.DataFrame(dict(setup=setup, stop=st, ziel=R, datum=S.datum.values[s_], jahr=S.jahr.values[s_], seite=side, d=d, gL=gL, gS=gS)))
    return pd.concat(Z, ignore_index=True)


def bewerte(g, kost, bl, rng):
    L, S_ = g.gL.values - kost, g.gS.values - kost; d = g.d.values; j = g.jahr.values; net = np.where(d > 0, L, S_)
    b = [float(net[(j >= a) & (j <= e)].sum()) for _, a, e in bl]
    p95 = float(np.quantile([pf_(np.where(rng.random(len(net)) < 0.5, L, S_)) for _ in range(200)], 0.95))
    return dict(N=len(net), PF=round(pf_(net), 3), Bl_pos=sum(x > 0 for x in b), Bl=[round(x) for x in b], P95=round(p95, 3),
                Long_PF=round(pf_(net[d > 0]), 2), Short_PF=round(pf_(net[d < 0]), 2), Summe_Pkt=round(net.sum()))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); rng = np.random.default_rng(676)
    # ---------------- Teil 1: NQ 2010-06..2020-12
    K = pd.read_parquet("daten/nq_1m_db.parquet", columns=["t", "o_adj", "h_adj", "l_adj", "c_adj"])
    K = K[K.t < pd.Timestamp("2021-01-01", tz="UTC").timestamp()].sort_values("t").drop_duplicates("t")
    D = kerzen(K.t.to_numpy(np.int64), K.o_adj.to_numpy(), K.h_adj.to_numpy(), K.l_adj.to_numpy(), K.c_adj.to_numpy(), 60); del K
    E = w_ereignisse(D, 2010); E.to_parquet("nacht/r676_ev_NQ_2010_2020.parquet", index=False)
    print(f"TEIL 1 - NQ 2010-06..2020-12: Sitzungen mit Ereignis {E.datum.nunique()}", flush=True)
    rows = []
    for (su, st, R), g in E.groupby(["setup", "stop", "ziel"], sort=False):
        for kost in (0.70, 1.74, 0.0):
            rows.append(dict(Setup=su, Stop=st, Ziel="2R" if R else "Zeit", Kosten=kost, **bewerte(g, kost, BL_NQ, rng)))
    T1 = pd.DataFrame(rows); T1.to_csv("nacht/r676_teil1_nq.csv", index=False); print(T1.to_string(index=False))
    H = T1[(T1.Setup == "A") & (T1.Kosten == 0.70)]; h = H[(H.Stop == 0.5) & (H.Ziel == "2R")].iloc[0]
    ok = h.PF >= 1.10 and h.Bl_pos >= 3 and h.PF > h.P95 and int((H.PF > 1).sum()) >= 3
    print(f"\nHauptvariante 0,5/2R (0,70 Pkt): PF {h.PF}, Bloecke {h.Bl_pos}/4 {h.Bl}, P95 {h.P95}; W-A-Varianten mit PF > 1: {int((H.PF > 1).sum())}/4")
    print("URTEIL TEIL 1:", "BESTANDEN" if ok else "NICHT BESTANDEN", flush=True)
    for (su, st, R), g in E[(E.setup == "A") & (E.stop == 0.5) & (E.ziel == 2.0)].groupby(["setup", "stop", "ziel"]):
        net = np.where(g.d > 0, g.gL, g.gS) - 0.70; js = pd.Series(net).groupby(g.jahr.values).sum()
        print("  Jahre (Pkt, 0,70 Kosten):", " ".join(f"{j}:{v:+.0f}" for j, v in js.items()), f"| plus {(js > 0).sum()}/{len(js)}")
    # ---------------- Teil 2: Indizes (Tageskerzen, ohne Stop)
    print("\nTEIL 2 - Indizes, W-A ohne Stop bis Tagesschluss (Info):")
    z2 = []
    for sym, nm in (("grxeur", "DAX"), ("jpxjpy", "Nikkei"), ("ukxgbp", "FTSE")):
        X = pd.read_csv(f"daten/index_tage_{sym}.csv"); X["d"] = pd.to_datetime(X.d); X = X.sort_values("d").reset_index(drop=True)
        X["woche"] = X.d - pd.to_timedelta(X.d.dt.weekday, unit="D"); G = X.groupby("woche").agg(H=("h", "max"), L=("l", "min")); vor = G.shift(1)
        vor.loc[~(G.index.to_series().diff() == pd.Timedelta(days=7)).to_numpy()] = np.nan
        up = X.woche.map(vor.H).to_numpy(); dn = X.woche.map(vor.L).to_numpy()
        rH = X.groupby("woche").h.transform(lambda x: x.cummax().shift(1)).fillna(-np.inf).to_numpy(); rL = X.groupby("woche").l.transform(lambda x: x.cummin().shift(1)).fillna(np.inf).to_numpy()
        tu, td = up * 1e-4, dn * 1e-4
        hi = np.isfinite(up) & (rH < up + tu) & (X.h.values >= up + tu); lo = np.isfinite(dn) & (rL > dn - td) & (X.l.values <= dn - td); beide = hi & lo
        hi &= ~beide; lo &= ~beide
        eL = np.maximum(up + tu, X.o.values); eS = np.minimum(dn - td, X.o.values)
        rl = (X.c.values - eL) / eL - 0.0002; rs = (eS - X.c.values) / eS - 0.0002; ol = (eL - X.c.values) / eL - 0.0002; os_ = (X.c.values - eS) / eS - 0.0002
        net = np.r_[rl[hi], rs[lo]]; gegen = np.r_[ol[hi], os_[lo]]; jahr = np.r_[X.d.dt.year.values[hi], X.d.dt.year.values[lo]]
        p95 = float(np.quantile([pf_(np.where(rng.random(len(net)) < 0.5, net, gegen)) for _ in range(200)], 0.95)); js = pd.Series(net).groupby(jahr).sum()
        z2.append(dict(Index=nm, N=len(net), je_Jahr=round(len(net) / 9.8, 1), PF=round(pf_(net), 3), P95=round(p95, 3), Long_PF=round(pf_(rl[hi]), 2), Short_PF=round(pf_(rs[lo]), 2),
                       Jahre_plus=f"{(js > 0).sum()}/{len(js)}", Summe_pct=round(100 * net.sum(), 1)))
    T2 = pd.DataFrame(z2); T2.to_csv("nacht/r676_teil2_indizes.csv", index=False); print(T2.to_string(index=False))
    print("URTEIL TEIL 2 (Info):", f"PF > 1 auf {int((T2.PF > 1).sum())}/3 Indizes ->", "Mechanismus bestaetigt" if (T2.PF > 1).sum() >= 2 else "nicht bestaetigt", flush=True)
    # ---------------- Teil 3: MNQ-Ticks (5 s) gegen 1-Min
    z = np.load(SP + "mnq5s.npz"); D5 = kerzen(z["t"].astype(np.int64), z["O"], z["H"], z["L"], z["C"], 5); del z
    E5 = w_ereignisse(D5, 2024); E5 = E5[E5.datum >= pd.Timestamp("2025-03-01")]
    E1 = pd.read_parquet("nacht/r675_ev_MNQ.parquet"); E1 = E1[(E1.niveau == "W") & (E1.datum >= pd.Timestamp("2025-03-01")) & (E1.datum <= E5.datum.max())]
    print(f"\nTEIL 3 - MNQ W-A ab 2025-03: Ticks (5 s) gegen 1-Min (Kosten 1,74 Pkt):")
    for (su, st, R), g5 in E5[E5.setup == "A"].groupby(["setup", "stop", "ziel"]):
        g1 = E1[(E1.setup == su) & (E1.stop == st) & (E1.ziel == R)]; n5 = np.where(g5.d > 0, g5.gL, g5.gS) - 1.74; n1 = np.where(g1.d > 0, g1.L, g1.S)
        k5 = set(zip(g5.datum, g5.seite)); k1 = set(zip(g1.datum, g1.seite))
        print(f"  Stop {st} {'2R' if R else 'Zeit'}: Ticks N {len(n5)}, PF {pf_(n5):.2f}, Summe {n5.sum():+.0f} Pkt | 1-Min N {len(n1)}, PF {pf_(n1):.2f}, Summe {n1.sum():+.0f} Pkt"
              f" | gleiche Ereignisse {len(k5 & k1)} (nur Ticks {len(k5 - k1)}, nur 1-Min {len(k1 - k5)})")
