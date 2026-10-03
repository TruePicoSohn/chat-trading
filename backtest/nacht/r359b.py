# Runde 359b: DOPPEL-POC-ABSORPTION MIT DELTA-DIVERGENZ (Nutzer) + Key-Level, 500t, nur MNQ-Ticks, alle Sitzungen. Basis r359.
# Stufen: A Doppel-POC + Delta-Divergenz (gruen & Delta<0 -> Long) | B + Doppel-POC unter/ueber Koerper | C + Docht-Delta >= 5 % | D Divergenz auf beiden Kerzen. Kontrolle: Einzel-POC.
# Signal: Kerze k-1 und k haben den POC auf demselben Preis (Toleranz 0 bzw. 1 Tick). Richtung "mit": Schluss k ueber dem Doppel-POC -> Long, darunter -> Short; "gegen" = umgekehrt.
# Einstieg E2 Stop-Order 1 Tick ueber Hoch/unter Tief k (3 Kerzen gueltig) oder E3 Markt; Stop 3 Ticks hinter dem Doppel-POC oder hinter Tief/Hoch k; Ziel CRV 1/2/3.
# Key-Level (levels.py) am Doppel-POC: <=1,5 / <=4 Pkt. Kontrolle: gleiche Regeln mit dem POC JEDER Kerze (Einzel-POC). MNQ 1,24 Pkt + Schlupf. Kennzahlen aus metriken.py.
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r349.py").read(); exec(src.split("from footprint import kerzen_ci")[0])
from footprint import kerzen_t
from metriken import kennzahlen
LV = pd.read_parquet("nacht/levels_mnq.parquet").set_index("t"); LVN = ["VAH", "VAL", "POC", "PDH", "PDL", "pwVAH", "pwVAL", "pwPOC", "VWAP Sitzung", "VWAP Woche"]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
CFG = [(sig, st, tol, art, sm, rr) for sig in ("Doppel-POC", "Einzel-POC (Kontrolle)") for st in ("A Div", "B Div+POC Koerper", "C Div+POC+Docht", "D Div beide") for tol in (0, 1) for art in (1, 2) for sm in ("hinter POC", "hinter Kerze") for rr in (1.0, 2.0, 3.0)
       if not (sig.startswith("Einzel") and (tol == 1 or st == "D Div beide"))]
TR = []; t0 = time.time()
for sn, (ordner, m0, m1, ab) in SITZ.items():
    FILES = sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab)
    for f in FILES:
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "size", "side", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)].reset_index(drop=True)
        if len(x) < 3000: continue
        tsx, pxx = x.t.to_numpy(np.int64), x.price.to_numpy(float)
        mc = pd.Series(pxx).groupby(tsx // 60000 * 60).last(); off = np.nanmedian(mc.to_numpy() - LV.c.reindex(mc.index.to_numpy()).to_numpy())
        if not np.isfinite(off): continue
        K, ts, px = kerzen_t(x, 500); n = len(K["O"]); poc = K["poc"]; H, L, C, ende, ok = K["H"], K["L"], K["C"], K["ende"], K["ok"]
        O_, D_, V_, du, do = K["O"], K["D"], K["V"], K["du"], K["do"]
        divL = (C > O_) & (D_ < 0); divS = (C < O_) & (D_ > 0)
        for ci, (sig, ri, tol, art, sm, rr) in enumerate(CFG):
            ks = np.arange(1, n - 1)
            ks = ks[ok[ks] & ok[ks - 1] & (ende[ks] < ts1 - 10 * 60000)]
            if sig == "Doppel-POC": ks = ks[np.abs(poc[ks] - poc[ks - 1]) <= tol * TK + 1e-9]
            st = ri; lev = poc[ks]
            lo_ = np.minimum(O_[ks], C[ks]); hi_ = np.maximum(O_[ks], C[ks])
            mL = divL[ks].copy(); mS = divS[ks].copy()
            if st != "A Div" and st != "D Div beide": mL &= lev < lo_; mS &= lev > hi_
            if st == "C Div+POC+Docht": mL &= (du[ks] <= -0.05 * V_[ks]) & (du[ks] < 0); mS &= (do[ks] >= 0.05 * V_[ks]) & (do[ks] > 0)
            if st == "D Div beide": mL &= divL[ks - 1]; mS &= divS[ks - 1]
            d = np.where(mL, 1, np.where(mS, -1, 0)).astype(np.int64); m_ = d != 0; ks, lev, d = ks[m_], lev[m_], d[m_]
            if not len(ks): continue
            t_s = ende[ks]; g = np.array([ende[min(k + 3, n - 1)] - ende[k] + 1 for k in ks], np.int64)
            lvl = np.where(d == 1, H[ks] + TK, L[ks] - TK) if art == 1 else np.full(len(ks), np.nan)
            sl = (lev - d * 3 * TK) if sm == "hinter POC" else np.where(d == 1, L[ks] - 3 * TK, H[ks] + 3 * TK)
            r_, tsig, rix = handel2(ts, px, t_s, d, art, lvl, sl, rr, g, ts1 - 60000)
            if not len(r_): continue
            # Key-Level am Doppel-POC (1m-Preisbasis)
            L_ = LV.reindex((tsig // 60000) * 60)[LVN].to_numpy(); pl = lev[rix] - off
            dist = np.abs(L_ - pl[:, None]); dist = np.where(np.isnan(dist), 1e9, dist); j = dist.argmin(1); dm = dist[np.arange(len(j)), j]
            for v, jj, dd_ in zip(r_, j, dm): TR.append((sn, ci, tg, (v - 1.24) * 2, int(jj), float(dd_)))
    print(sn, f"{time.time() - t0:.0f}s, Trades {len(TR)}", flush=True)
A = pd.DataFrame(TR, columns=["Sitzung", "cfg", "tag", "usd", "lv", "dist"]); A.to_parquet("nacht/r359b_trades.parquet")
TAGE = {s: sorted(A[A.Sitzung == s].tag.unique()) for s in SITZ}
FIL = {"alle": lambda q: q.dist >= 0, "an Key-Level <=1,5": lambda q: q.dist <= 1.5, "an Key-Level <=4": lambda q: q.dist <= 4, "kein Key-Level (>4)": lambda q: q.dist > 4}
for j, l in enumerate(LVN): FIL[f"nur {l} (<=4)"] = (lambda jj: (lambda q: (q.lv == jj) & (q.dist <= 4)))(j)
rows = []
for (sn, ci), g in A.groupby(["Sitzung", "cfg"]):
    tg_all = TAGE[sn]; grenze = tg_all[int(len(tg_all) * 2 / 3)]
    for fn, fl in FIL.items():
        q = g[fl(g)].sort_values("tag")
        if len(q) < 10: continue
        sig, ri, tol, art, sm, rr = CFG[ci]; v = q.usd.to_numpy(); Lm = (q.tag < grenze).to_numpy()
        z = kennzahlen(v, q.tag, tg_all, f"{sn} | {sig} | {ri} | Tol {tol} | {'E2 Stop' if art == 1 else 'E3 Markt'} | Stop {sm} | CRV 1:{rr:.0f} | {fn}")
        z.update(Sitzung=sn, Signal=sig, Stufe=ri, Tol=tol, Einstieg=art, Stop=sm, CRV=rr, Filter=fn,
                 PF_Lernen=round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2), PF_Test=round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2))
        rows.append(z)
R = pd.DataFrame(rows); R.to_csv("nacht/r359b_doppelpoc_div.csv", index=False)
pd.set_option("display.width", 420); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 110)
print("\nMedian Profitfaktor je Sitzung / Signal / Filter (alle Einstiegs-/Stop-/CRV-Varianten):")
print(R[R.Filter.isin(["alle", "an Key-Level <=4", "an Key-Level <=1,5", "kein Key-Level (>4)"])].pivot_table(index=["Sitzung", "Stufe", "Signal"], columns="Filter", values="Profitfaktor", aggfunc="median").round(2).to_string())
R["ok"] = (R.PF_Lernen > 1.1) & (R.PF_Test > 1.1)
print("\nAnteil bestanden (PF > 1,1 Lernen UND Test): Doppel-POC vs Einzel-POC je Filter")
print(R.pivot_table(index="Filter", columns="Signal", values="ok", aggfunc="mean").mul(100).round(1).to_string())
print("\nJe Stufe (alle Sitzungen, Filter alle): Median PF / Anteil bestanden"); print(R[R.Filter == "alle"].groupby(["Stufe", "Signal"]).agg(PF=("Profitfaktor", "median"), bestanden=("ok", "mean"), Trades_Tag=("Trades_je_Tag", "median")).round(3).to_string())
sp = ["Strategie", "Zeitraum", "Trades_je_Tag", "Winrate", "Profitfaktor", "PF_Lernen", "PF_Test", "PnL_je_Tag", "max_Gewinnserie", "max_Verlustserie", "bester_Tag", "schlechtester_Tag", "max_Plus_Tage_Serie", "max_Einkommen_Serie", "max_Rueckgang"]
D = R[(R.Signal == "Doppel-POC") & (R.Trades >= 30)]
print("\nTop 15 Doppel-POC (mind. 30 Trades) nach PF Lernen:"); print(D.sort_values("PF_Lernen", ascending=False).head(15)[sp].to_string(index=False))
print(f"Auswahl-Test: Top 15 -> PF Test Median {D.sort_values('PF_Lernen', ascending=False).head(15).PF_Test.median():.2f}")
print("\nDein Setup im Kern (Doppel-POC, Stufe C, Tol 0, E2, Stop hinter POC, CRV 1:3) je Sitzung und Filter:")
print(R[(R.Signal == "Doppel-POC") & (R.Stufe == "C Div+POC+Docht") & (R.Tol == 0) & (R.Einstieg == 1) & (R.Stop == "hinter POC") & (R.CRV == 3.0)][sp].to_string(index=False))
