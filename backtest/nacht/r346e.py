# Runde 346e: Auswertung des Kreuztests r346d (Tick/Range/Renko x 32 Bedingungs-Sets x Einstieg x Stop x CRV x Richtung x Fenster x Trend x VWAP).
import sys, itertools; import numpy as np, pandas as pd
z = np.load(sys.argv[1] if len(sys.argv) > 1 else "nacht/r346d_acc.npz"); ACC = z["ACC"]; CH = list(z["charts"]); SETS = list(z["sets"]); ntage = int(z["ntage"]); NL = int(z["NL"])
nTL, nTT = NL, ntage - NL
import os; MIN_L, MIN_T = (1, 0) if os.environ.get("TEST") else (30, 10)
STOP = (3, 8, 16); CRV = (1, 2, 3, 4); ART = ("E2 Stop ueber Hoch", "E3 Markt")
RICHT = {"beide": [0, 1], "nur Long": [0], "nur Short": [1]}; FEN = {"09:30-10:30": [0], "Kill Zone 09:30-11:00": [0, 1], "09:30-12:00": [0, 1, 2]}
TREND = {"egal": [0, 1, 2], "mit 60m-Trend": [2], "nicht gegen Trend": [1, 2]}; VWAP = {"egal": [0, 1, 2], "mit VWAP-Seite": [2]}
rows = []
for (rn, ri), (fn, fi), (tn, tix), (vn, vix) in itertools.product(RICHT.items(), FEN.items(), TREND.items(), VWAP.items()):
    S = ACC[:, :, :, :, :, ri][:, :, :, :, :, :, fi][:, :, :, :, :, :, :, tix][:, :, :, :, :, :, :, :, vix].sum(axis=(5, 6, 7, 8))   # -> chart,set,art,stop,crv,period,stat
    for c, s, a, st, cr in itertools.product(range(len(CH)), range(len(SETS)), range(2), range(3), range(4)):
        L, T = S[c, s, a, st, cr, 0], S[c, s, a, st, cr, 1]
        if L[0] < MIN_L or T[0] < MIN_T: continue
        rows.append((CH[c], SETS[s], ART[a], STOP[st], CRV[cr], rn, fn, tn, vn, L[0], T[0], L[2] / max(L[3], 1e-9), T[2] / max(T[3], 1e-9), L[4] / max(L[5], 1e-9), T[4] / max(T[5], 1e-9),
                     (L[6] + T[6]) / (L[0] + T[0]), ((L[1] + T[1]) - 0.25 * (L[0] + T[0])) * 20 / ntage, ((T[1]) - 0.25 * T[0]) * 20 / nTT, ((L[1] + T[1]) - 1.24 * (L[0] + T[0])) * 2 / ntage, (L[0] + T[0]) / ntage))
R = pd.DataFrame(rows, columns=["Chart", "weggelassen", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Fenster", "Trend", "VWAP", "n_L", "n_T", "PF_L", "PF_T", "PF_L_MNQ", "PF_T_MNQ", "Treffer", "PnL_je_Tag_NQ", "PnL_Test_je_Tag_NQ", "PnL_je_Tag_MNQ", "Trades_je_Tag"])
R["Zeitraum"] = "09/2025-09/2026"; R["voll"] = R.weggelassen == ""; R["basis"] = R.weggelassen.str.count(r"\|") == 4
R.to_parquet("nacht/r346e_alle.parquet")
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 50)
ok = (R.PF_L > 1.1) & (R.PF_T > 1.1)
print(f"Konfigurationen: {len(R):,} | PF Lernen>1,1 UND Test>1,1: {ok.mean():.1%} | nur Basis (jede Kerze, keine Bedingung): {ok[R.basis].mean():.1%} | volles Setup: {ok[R.voll].mean():.1%}")
print("\nJe Chart: Anteil bestanden (volles Setup / Basis), Median PF volles Setup (Lernen/Test):")
for c in CH:
    a, b = R[(R.Chart == c) & R.voll], R[(R.Chart == c) & R.basis]
    print(f"  {c:12s} voll {((a.PF_L > 1.1) & (a.PF_T > 1.1)).mean():5.1%} ({len(a):5d}) | Basis {((b.PF_L > 1.1) & (b.PF_T > 1.1)).mean():5.1%} | PF voll {a.PF_L.median():.2f}/{a.PF_T.median():.2f} | Basis {b.PF_L.median():.2f}/{b.PF_T.median():.2f}")
print("\nWirkung jeder Bedingung (Median PF mit - ohne, gleiche sonstige Einstellung):")
for b_ in ("Farbe", "Delta-Divergenz", "POC", "Docht-Delta", "Bestaetigung"):
    R["_k"] = R.weggelassen.apply(lambda w: "|".join(x for x in w.split("|") if x and x != b_)); R["_mit"] = ~R.weggelassen.str.contains(b_)
    key = ["Chart", "_k", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Fenster", "Trend", "VWAP"]
    m = R[R._mit].merge(R[~R._mit], on=key, suffixes=("", "_o"))
    print(f"  {b_:16s} PF Lernen {(m.PF_L - m.PF_L_o).median():+.3f} | PF Test {(m.PF_T - m.PF_T_o).median():+.3f} | verbessert Test in {(m.PF_T > m.PF_T_o).mean():.0%}")
print("\nWirkung der Filter auf das volle Setup (Median PF Test):")
for col in ("Richtung", "Fenster", "Trend", "VWAP", "Einstieg", "Stop_Ticks", "CRV"):
    print(f"  {col}: " + " | ".join(f"{k} {v:.2f}" for k, v in R[R.voll].groupby(col).PF_T.median().items()))
Q = R[(R.n_L >= 60)]
top = Q.sort_values("PF_L", ascending=False).head(30)
print("\nTop 30 nach PF Lernen (n_L>=60) -> Test:"); print(top[["Chart", "weggelassen", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Fenster", "Trend", "VWAP", "Zeitraum", "Trades_je_Tag", "Treffer", "PF_L", "PF_T", "PF_T_MNQ", "PnL_je_Tag_NQ", "PnL_Test_je_Tag_NQ", "PnL_je_Tag_MNQ"]].to_string(index=False))
tb = Q[Q.basis].sort_values("PF_L", ascending=False).head(30)
print(f"Auswahl-Test: Top 30 PF Test Median {top.PF_T.median():.2f} (Anteil >1: {(top.PF_T > 1).mean():.0%}) | gleiche Auswahl nur aus Basis-Konfigurationen: {tb.PF_T.median():.2f}")
print("\nDein Setup (alle Bedingungen, Kill Zone, beide Richtungen, Trend/VWAP egal, CRV 1:3, Stop 3 Ticks) je Chart:")
print(R[R.voll & (R.Fenster.str.startswith("Kill")) & (R.Richtung == "beide") & (R.Trend == "egal") & (R.VWAP == "egal") & (R.CRV == 3) & (R.Stop_Ticks == 3)][["Chart", "Einstieg", "Zeitraum", "Trades_je_Tag", "Treffer", "PF_L", "PF_T", "PnL_je_Tag_NQ", "PnL_je_Tag_MNQ"]].to_string(index=False))
