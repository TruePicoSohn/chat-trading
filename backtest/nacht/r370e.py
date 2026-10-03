# Runde 370e: Auswertung r370 – EHRLICH: Auswahl NUR im Lernzeitraum (erste 2/3 der Tage), Test (letztes 1/3) entscheidet.
# 1) Auswirkung Rollfehler Asien  2) Unabhaengige Pruefung jedes Trades gegen die Roh-Ticks  3) Grundregeln robust ueber Steine 20-32 (nur Lernen)
# 4) Filter aus 15 Indikator-Merkmalen (Schwelle = Lern-Quantil), einzeln und zu zweit, Auswahl im Lernen, Ergebnis im Test
# 5) Kontrolle gegen den Trend  6) Paket der Sitzungen, Kennzahlen, Lucid
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split('if __name__')[0])
from metriken import kennzahlen
src9 = open("nacht/r369.py").read(); exec("def lucid" + src9.split("def lucid")[1].split("K = []; LU = []")[0])
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 50)
def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2) if len(v) else np.nan
DAT = {}
for sn in SITZ:
    z = np.load(f"nacht/r370_daten/{sn}.npz"); A = z["A"]; tg = [str(t) for t in z["tage"]]; cfg = [eval(c) for c in z["cfg"]]
    nL = int(len(tg) * 2 / 3); DAT[sn] = dict(A=A, tage=tg, cfg=cfg, nL=nL)
    print(sn, len(tg), "Tage | Lernen bis", tg[nL - 1], "| Test ab", tg[nL], flush=True)
def teil(sn, ci, mask=None):
    D = DAT[sn]; A = D["A"]; m = A[:, 0] == ci
    if mask is not None: m = m & mask
    return A[m]
def stats(R, sn, wo):
    D = DAT[sn]; nL = D["nL"]; nT = len(D["tage"]) - nL
    if wo == "L": R = R[R[:, 1] < nL]; n = nL
    elif wo == "T": R = R[R[:, 1] >= nL]; n = nT
    else: n = len(D["tage"])
    v = (R[:, 2] - 0.5) * 2
    return dict(n=len(v), tpd=len(v) / n, wr=(v > 0).mean() * 100 if len(v) else 0, pf=pf(v), pnl=v.sum() / n)
# ---------- 1) Rollfehler
print("\n=== 1) Rollfehler Asien (r369-Gewinner: Renko 24, Swing 5, 3 Steine unter Hoch, Ziel 4, Stop Swing) ===")
ordner, m0, m1, ab = SITZ["Asien"]
for tg in ("2026-03-18", "2026-06-16", "2026-09-16"):
    ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
    x = pd.read_parquet(f"daten/ticks_MNQ/{ordner}/{tg}.parquet"); x = x[(x.t >= ts0) & (x.t < ts1)]; px = x.price.to_numpy(float); ts = x.t.to_numpy(np.int64)
    a = maschine(px.copy(), ts, 24, 5, 2, 3.0, 4, 0, 1, 1, ts1 - 60000); b = maschine(rollkorrektur(px.copy()), ts, 24, 5, 2, 3.0, 4, 0, 1, 1, ts1 - 60000)
    print(f"{tg}: mit Fehler {len(a)} Trades {((a[:, 0] - 0.5) * 2).sum():+.0f} $ | korrigiert {len(b)} Trades {((b[:, 0] - 0.5) * 2).sum():+.0f} $")
# ---------- 3) Grundregeln
rows = []
for sn, D in DAT.items():
    for ci, c in enumerate(D["cfg"]):
        R = teil(sn, ci); sL = stats(R, sn, "L"); sT = stats(R, sn, "T")
        rows.append(dict(Sitzung=sn, ci=ci, Renko=c[0], Swing=c[1], Einstieg={0: "1 Tick", 2: "3 Steine", 1: f"Retr {c[2][1]}"}[c[2][0]], Ziel=c[3] or "Hoch-Test", BE=c[4],
                         TpT_L=round(sL["tpd"], 1), WR_L=round(sL["wr"], 1), PF_L=sL["pf"], PnL_L=round(sL["pnl"], 1), TpT_T=round(sT["tpd"], 1), WR_T=round(sT["wr"], 1), PF_T=sT["pf"], PnL_T=round(sT["pnl"], 1)))
G = pd.DataFrame(rows); G.to_csv("nacht/r370e_grund.csv", index=False)
print(f"\n=== 3) Grundregeln: {len(G)} Varianten | PF_L > 1: {(G.PF_L > 1).mean():.1%} | PF_T > 1: {(G.PF_T > 1).mean():.1%} | beide: {((G.PF_L > 1) & (G.PF_T > 1)).mean():.1%}")
print("Median PF Lernen / Test je Einstieg:"); print(G.groupby("Einstieg")[["PF_L", "PF_T"]].median().round(2).to_string())
print("Median PF Lernen / Test je Ziel:"); print(G.groupby("Ziel")[["PF_L", "PF_T"]].median().round(2).to_string())
print("Median PF Lernen / Test je Break-even:"); print(G.groupby("BE")[["PF_L", "PF_T"]].median().round(2).to_string())
F_ = G[G.Renko.isin(["20", "24", "28", "32"])]
N = F_.groupby(["Sitzung", "Swing", "Einstieg", "Ziel", "BE"]).agg(PF_L_med=("PF_L", "median"), PF_L_min=("PF_L", "min"), WR_L=("WR_L", "median"), TpT_L=("TpT_L", "median"),
                                                                  PF_T_med=("PF_T", "median"), PF_T_min=("PF_T", "min"), WR_T=("WR_T", "median"), PnL_T=("PnL_T", "median")).reset_index()
wahl0 = N[(N.PF_L_min > 1) & (N.WR_L >= 55) & (N.TpT_L >= 8)]
print(f"Streng robust im Lernen (alle Steine 20-32 PF>1, WR>=55, >=8/Tag): {len(wahl0)} Regeln")
wahl = N[N.TpT_L >= 5].sort_values("PF_L_med", ascending=False)   # gelockert: beste Lern-Regeln je Sitzung (Median ueber Steine 20-32), >= 5 Trades/Tag
print(f"\nGelockert: Top-Regeln nach Median-PF Lernen (>=5/Tag); Top 40 -> im TEST Median-PF > 1: {(wahl.head(40).PF_T_med > 1).mean():.0%}")
print(wahl.head(25).to_string(index=False))
# ---------- 2) Unabhaengige Pruefung gegen Roh-Ticks
def pruefe(sn, c, ntage=25):
    b, zz, (em, rr), z, be = c; fehler = {}; n = 0
    for k, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        if k >= ntage: break
        bx = box_von(b, vor); box = bx * TK; o = maschine(px, ts, bx, zz, em, rr, z, be, 1, 1, te); letzt = -1
        for r in o:
            g, i_in, i_out, ia, e, ex, pos, art = r[:8]; i_in = int(i_in); i_out = int(i_out); n += 1
            def f_(k_): fehler[k_] = fehler.get(k_, 0) + 1
            if abs(e / TK - round(e / TK)) > 1e-6: f_("Einstieg nicht auf Tick")
            if (pos == 1 and px[i_in] > e - TK) or (pos == -1 and px[i_in] < e + TK): f_("Einstieg ohne Durchlauf")
            if i_in <= letzt: f_("Ueberlappung")
            if abs((ex - e) * pos - g) > 1e-6: f_("PnL falsch")
            if ts[i_in] > te: f_("Einstieg nach Ende")
            if z > 0:
                tgt = e + pos * z * box; zw = px[i_in + 1:i_out]
                if len(zw) and ((pos == 1 and zw.max() >= tgt + TK) or (pos == -1 and zw.min() <= tgt - TK)): f_("Ziel frueher erreicht, nicht genommen")
                if art == 1 and ((pos == 1 and px[i_out] < tgt + TK) or (pos == -1 and px[i_out] > tgt - TK)): f_("Ziel ohne Durchlauf")
            if art == 2 and ((pos == 1 and ex > px[i_out] - TK + 1e-9) or (pos == -1 and ex < px[i_out] + TK - 1e-9)): f_("Stop-Fuellung zu gut")
            if ia >= i_in: f_("Order nach Fuellung gelegt")
            letzt = i_out
    return n, fehler
# ---------- 4) Filter
Q = (0.2, 0.33, 0.5, 0.67, 0.8)
def filtersuche(sn, ci, basis):
    A = teil(sn, ci); nL = DAT[sn]["nL"]; L = A[A[:, 1] < nL]; out = []
    for fi, name in enumerate(MERK):
        col = 6 + fi; xs = L[:, col]; xs = xs[np.isfinite(xs)]
        if len(xs) < 50: continue
        for q in Q:
            th = np.quantile(xs, q)
            for rich in (">=", "<="):
                m = (A[:, col] >= th) if rich == ">=" else (A[:, col] <= th)
                R = A[m]; sL = stats(R, sn, "L"); sT = stats(R, sn, "T")
                out.append(dict(Filter=f"{name} {rich} {th:.2f}", fi=fi, col=col, th=th, rich=rich, TpT_L=round(sL["tpd"], 1), WR_L=round(sL["wr"], 1), PF_L=sL["pf"], PnL_L=round(sL["pnl"], 1),
                                TpT_T=round(sT["tpd"], 1), WR_T=round(sT["wr"], 1), PF_T=sT["pf"], PnL_T=round(sT["pnl"], 1)))
    return pd.DataFrame(out)
ERG = []; PAKET = {}
for sn in SITZ:
    W = wahl[wahl.Sitzung == sn].head(3)
    if not len(W): print(f"\n{sn}: keine robuste Grundregel im Lernen"); continue
    for r in W.itertuples():
        ci = G[(G.Sitzung == sn) & (G.Renko == "24") & (G.Swing == r.Swing) & (G.Einstieg == r.Einstieg) & (G.Ziel == r.Ziel) & (G.BE == r.BE)].ci.iloc[0]
        c = DAT[sn]["cfg"][ci]; basis = (stats(teil(sn, ci), sn, "L"), stats(teil(sn, ci), sn, "T"))
        FS = filtersuche(sn, ci, basis); ok = FS[(FS.TpT_L >= 4)].sort_values("PF_L", ascending=False)
        print(f"\n=== 4) {sn} | Renko 24 Sw{r.Swing} {r.Einstieg} Ziel {r.Ziel} BE {r.BE} | ohne Filter: Lernen PF {basis[0]['pf']} ({basis[0]['tpd']:.1f}/Tag, {basis[0]['wr']:.0f} %) -> Test PF {basis[1]['pf']} ({basis[1]['tpd']:.1f}/Tag, {basis[1]['wr']:.0f} %, {basis[1]['pnl']:+.0f} $/Tag)")
        print(f"Einzelfilter (Top 10 nach Lernen, >= 4 Trades/Tag) -> Test-PF Median {ok.head(10).PF_T.median():.2f}"); print(ok.head(10).drop(columns=["fi", "col", "th", "rich"]).to_string(index=False))
        A = teil(sn, ci); best2 = None
        top = ok.drop_duplicates("fi").head(6)
        for (_, f1), (_, f2) in itertools.combinations(top.iterrows(), 2):
            m = ((A[:, f1.col] >= f1.th) if f1.rich == ">=" else (A[:, f1.col] <= f1.th)) & ((A[:, f2.col] >= f2.th) if f2.rich == ">=" else (A[:, f2.col] <= f2.th))
            sL = stats(A[m], sn, "L"); sT = stats(A[m], sn, "T")
            if sL["tpd"] >= 4 and (best2 is None or sL["pf"] > best2[2]["pf"]): best2 = (f1.Filter + " & " + f2.Filter, m, sL, sT)
        b1 = ok.iloc[0] if len(ok) else None
        ERG.append(dict(Sitzung=sn, Regel=f"R24 Sw{r.Swing} {r.Einstieg} Z{r.Ziel} BE{r.BE}", ohne_PF_L=basis[0]["pf"], ohne_PF_T=basis[1]["pf"], ohne_TpT_T=round(basis[1]["tpd"], 1), ohne_PnL_T=round(basis[1]["pnl"], 1),
                        Filter1=b1.Filter if b1 is not None else "-", F1_PF_L=b1.PF_L if b1 is not None else np.nan, F1_PF_T=b1.PF_T if b1 is not None else np.nan, F1_TpT_T=b1.TpT_T if b1 is not None else np.nan, F1_PnL_T=b1.PnL_T if b1 is not None else np.nan,
                        Filter2=best2[0] if best2 else "-", F2_PF_L=best2[2]["pf"] if best2 else np.nan, F2_PF_T=best2[3]["pf"] if best2 else np.nan, F2_TpT_T=round(best2[3]["tpd"], 1) if best2 else np.nan, F2_PnL_T=round(best2[3]["pnl"], 1) if best2 else np.nan))
        if sn not in PAKET: PAKET[sn] = (ci, c, None if b1 is None else b1)
E = pd.DataFrame(ERG); E.to_csv("nacht/r370e_filter.csv", index=False)
print("\n=== Zusammenfassung Filter (Auswahl im Lernen, Ergebnis im TEST) ==="); print(E.to_string(index=False))
# ---------- 2) Pruefung + 5) Kontrolle fuer die Paket-Regeln
print("\n=== 2) Unabhaengige Tick-Pruefung (je 25 Tage) ===")
for sn, (ci, c, _) in PAKET.items():
    n, fe = pruefe(sn, c); print(f"{sn} {c}: {n} Trades geprueft, Fehler: {fe if fe else 'keine'}")
print("\n=== 5) Kontrolle: gleiche Mechanik GEGEN den Trend ===")
for sn, (ci, c, _) in PAKET.items():
    b, zz, (em, rr), z, be = c; v = []
    for tg, px, ts, sz, sg, ts0, te, vor in tage(sn): o = maschine(px, ts, box_von(b, vor), zz, em, rr, z, be, -1, 1, te); v += list((o[:, 0] - 0.5) * 2)
    v = np.array(v); s0 = stats(teil(sn, ci), sn, "A"); print(f"{sn} {c}: mit Trend PF {s0['pf']} WR {s0['wr']:.0f} % | gegen Trend PF {pf(v)} WR {(v > 0).mean() * 100:.0f} %")
# ---------- 6) Paket
print("\n=== 6) Paket (je Sitzung beste Lern-Regel; mit/ohne bestem Lern-Filter) ===")
K = []; LU = []
for mitf in (False, True):
    S = {}
    for sn, (ci, c, b1) in PAKET.items():
        A = teil(sn, ci)
        if mitf and b1 is not None: A = A[(A[:, int(b1.col)] >= b1.th) if b1.rich == ">=" else (A[:, int(b1.col)] <= b1.th)]
        tg = DAT[sn]["tage"]
        for r in A:
            d = pd.Timestamp(tg[int(r[1])]) + (pd.offsets.BDay(1) if sn == "Asien" else pd.Timedelta(0)); S.setdefault(d, []).append((r[5], (r[2] - 0.5) * 2))
    alle = sorted(set(pd.Timestamp(t) for t in DAT["London"]["tage"]))
    tr = [(d, v) for d in alle for _, v in sorted(S.get(d, []))]; nm = "Paket " + ("mit Filter" if mitf else "ohne Filter")
    K.append(kennzahlen([v for _, v in tr], [d for d, _ in tr], alle, nm))
    grenze = alle[int(len(alle) * 2 / 3)]; K.append(kennzahlen([v for d, v in tr if d >= grenze], [d for d, v in tr if d >= grenze], [d for d in alle if d >= grenze], nm + " | nur TEST"))
    pe = np.array([sum(v for _, v in S.get(d, [])) for d in alle]); te_ = np.array([min(0, np.cumsum([0] + [v for _, v in sorted(S.get(d, []))]).min()) for d in alle])
    for m in (1, 2): z_ = lucid(None, pe * m, te_ * m, m); z_["Strategie"] = nm; LU.append(z_)
print(pd.DataFrame(K).to_string(index=False)); print(); print(pd.DataFrame(LU).to_string(index=False))
# ---------- 7) Psychologie: in welcher Lage funktioniert der Kauf im Ruecksetzer? PF je Fuenftel jedes Merkmals (Lernen | Test), gepoolt ueber die Paket-Regeln
print("\n=== 7) Psychologie-Tabelle: PF je Fuenftel (Q1 = kleinste Werte ... Q5 = groesste), Lernen | Test ===")
DEUT = {"d_rueck": "Delta im Ruecksetzer (+ = Gegenseite absorbiert/erschoepft)", "d_60s": "Delta letzte 60 s in Trendrichtung", "d_5min": "Delta 5 min in Trendrichtung",
        "d_15min": "Delta 15 min in Trendrichtung", "vwap": "Abstand VWAP in Trendrichtung (Steine; - = 'Rabatt')", "ema20": "Abstand EMA20 (Steine)", "ema50": "Abstand EMA50 (Steine)",
        "tempo": "Steine je 5 min (Hektik/FOMO)", "vol_schub": "Volumen 60 s / Schnitt (Panik/Gier)", "minute": "Minute in Sitzung", "alter": "Trendalter (Steine seit Bruch)",
        "nr_rueck": "Wievielter Ruecksetzer im Trend", "bewegung": "Groesse der letzten Bewegung (Steine)", "rsi": "Renko-RSI(14) in Trendrichtung", "effizienz": "Effizienz 30 Steine"}
P = []
for sn, (ci, c, _) in PAKET.items():
    A = teil(sn, ci); A = np.column_stack([A, (A[:, 1] < DAT[sn]["nL"]).astype(float)]); P.append(A)
P = np.concatenate(P); lern = P[:, -1] == 1; v = (P[:, 2] - 0.5) * 2; zeilen = []
for fi, name in enumerate(MERK):
    x = P[:, 6 + fi]; ok = np.isfinite(x); grenzen = np.quantile(x[ok & lern], [0.2, 0.4, 0.6, 0.8]); q = np.digitize(x, grenzen)
    z = {"Merkmal": DEUT[name]}
    for k in range(5):
        mL = ok & lern & (q == k); mT = ok & ~lern & (q == k)
        z[f"Q{k + 1}"] = f"{pf(v[mL]):.2f} | {pf(v[mT]):.2f}"
    z["Grenzen"] = " / ".join(f"{g:.1f}" for g in grenzen); zeilen.append(z)
print(pd.DataFrame(zeilen).to_string(index=False))
