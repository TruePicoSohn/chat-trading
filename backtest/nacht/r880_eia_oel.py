# r880: ORB-Struktur zu den EIA-Oeldaten (Mittwoch 10:30 ET) auf Brent/WTI. Vorab r880_vorab.json (Commit 864db74). Aufruf: cd backtest/nacht && python3 r880_eia_oel.py
s46 = open("r846_eroeffnungen.py").read(); exec(s46[:s46.index("DATEN = {")])                   # orb(), parq, q, LOG, numpy/pandas
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
ROH = {m: parq(f"/home/user/btc/histdata/{m}_1m/*.parquet") for m in ("BCOUSD", "WTIUSD")}
AUF, AUS, KOST = 630, 865, 0.0005; E, SER = {}, {}
for mk in ROH:
    K = ROH[mk]; lt = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mm = (lt.hour * 60 + lt.minute).to_numpy(); sel = (mm >= AUF) & (mm <= AUS)
    D = K[sel].copy(); D.index = lt[sel]; D["m"] = (mm[sel] - AUF + 570).astype(np.int64); D.loc[D.m >= 570 + (AUS - AUF), "m"] = 955
    for L in (5, 15):
        sp, Z = [], []
        for tag, g in D.groupby(D.index.normalize()):
            if len(g) < 0.6 * (AUS - AUF) or g.m.iloc[0] > 571:
                if len(g) >= 0.6 * (AUS - AUF): sp.append(g.h.max() - g.l.min())
                continue
            if len(sp) >= 14:
                atr = float(np.mean(sp[-14:])); p, e = orb(g.m.values, g.o.values, g.h.values, g.l.values, g.c.values, L, 0.10 * atr, 1, 0.10 * atr, 10.0)
                if np.isfinite(p): Z.append(dict(tag=tag, wt=tag.day_of_week, r1=(p - KOST * e) / (0.1 * atr), r2=(p - 2 * KOST * e) / (0.1 * atr)))
            sp.append(g[g.m < 955].h.max() - g[g.m < 955].l.min())
        R = pd.DataFrame(Z).set_index("tag")
        for teil, sel_ in (("EIA", R.wt == 2), ("Kontrolle", R.wt != 2)):
            x = R[sel_]; nm = f"{mk[:3]}_{teil}{L}"; j = x.index.year; Lm, Pm = j <= 2021, j > 2021; SER[nm] = x.r1
            E[nm] = dict(pfL=pf(x.r1[Lm]), pfP=pf(x.r1[Pm]), nL=int(Lm.sum()), nP=int(Pm.sum()), p2=pf(x.r2[Pm]), p=pw(x.r1.mean() / x.r1.std() * np.sqrt(len(x))), kontr=teil != "EIA")
            e_ = E[nm]; q(f"  {nm:16s} Trades {len(x):4d} | PF Lernen {e_['pfL']:.2f} (n {e_['nL']}) Pruefen {e_['pfP']:.2f} (n {e_['nP']}) | doppelte Kosten {e_['p2']:.2f} | {x.r1.sum():+.0f} R | p {e_['p']:.4f}")
H = {k: v for k, v in E.items() if not v["kontr"]}; ps = sorted(H, key=lambda k: H[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if H[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in H if k in bh and min(H[k]["pfL"], H[k]["pfP"]) > 1.15 and min(H[k]["nL"], H[k]["nP"]) >= 40 and H[k]["p2"] > 1.0]
q(f"=============== ERGEBNIS r880: bestanden {OK or 'keine'}")
pd.DataFrame(SER).to_parquet("r880_R.parquet"); open("r880_log.txt", "w").write("\n".join(LOG) + "\n")
