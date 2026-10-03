# Runde 353e: Auswertung Indikator-Scalps auf Tick/Range/Renko je Sitzung, Stunde, Chart, Indikator - gegen Muenze. Spalten Zeitraum, Trades/Tag, PnL/Tag (1 MNQ).
import glob, itertools; import numpy as np, pandas as pd
KL = ("Z8/S8", "Z12/S12", "Z20/S20", "Z12/S20", "Z20/S12"); FN = ("ohne", "60m-Trend", "15m-EMA20"); rows = []
for f in sorted(glob.glob("nacht/r353_acc_*.npz")):
    z = np.load(f); A = z["ACC"]; NM = list(z["namen"]); CH = list(z["charts"]); nt = int(z["ntage"]); m0 = int(z["m0"]); NH = int(z["NH"]); tg = list(z["tage"]); sn = f.split("_")[-1][:-4]
    for c, s, fi, b in itertools.product(range(len(CH)), range(len(NM)), range(3), range(len(KL))):
        for h in list(range(NH)) + ["ganz"]:
            X = A[c, s, fi, b, :, :, :, :].sum(1) if h == "ganz" else A[c, s, fi, b, :, h, :, :]
            L, T = X[0, 0], X[0, 1]
            if L[0] < 30 or T[0] < 10: continue
            rows.append(dict(Sitzung=sn, Chart=CH[c], Indikator=NM[s], Filter=FN[fi], Klammer=KL[b], Stunde=("ganze Sitzung" if h == "ganz" else f"{(m0 + 60 * h) // 60:02d}h"),
                             Zeitraum=f"{tg[0]} bis {tg[-1]}", Trades_je_Tag=round((L[0] + T[0]) / nt, 2), Pkt_je_Trade=round((L[1] + T[1]) / (L[0] + T[0]), 2), PF_L=round(L[2] / max(L[3], 1e-9), 2),
                             PF_T=round(T[2] / max(T[3], 1e-9), 2), PnL_je_Tag_MNQ=round((L[1] + T[1]) * 2 / nt, 1), M_PF_L=round(X[1, 0, 2] / max(X[1, 0, 3], 1e-9), 2), M_PF_T=round(X[1, 1, 2] / max(X[1, 1, 3], 1e-9), 2)))
R = pd.DataFrame(rows); R.to_csv("nacht/r353e_alle.csv.gz", index=False); pd.set_option("display.width", 330); pd.set_option("display.max_rows", 200)
ok = (R.PF_L > 1.1) & (R.PF_T > 1.1); okm = (R.M_PF_L > 1.1) & (R.M_PF_T > 1.1)
print(f"Felder {len(R):,} | bestanden (PF>1,1 Lernen UND Test): Indikatoren {ok.mean():.1%} | Muenze {okm.mean():.1%} | Median Pkt/Trade {R.Pkt_je_Trade.median():+.2f}")
print("\nJe Sitzung x Chart (ganze Sitzung): bestanden Indikator / Muenze | Median PnL/Tag 1 MNQ")
G = R[R.Stunde == "ganze Sitzung"]
for (s_, c_), g in G.groupby(["Sitzung", "Chart"], sort=False):
    print(f"  {s_:7s} {c_:10s} {((g.PF_L > 1.1) & (g.PF_T > 1.1)).mean():5.1%} / {((g.M_PF_L > 1.1) & (g.M_PF_T > 1.1)).mean():5.1%} | {g.PnL_je_Tag_MNQ.median():+7.1f} $ | positiv {(g.PnL_je_Tag_MNQ > 0).mean():.0%}")
print("\nJe Indikator (alle Sitzungen/Charts, ganze Sitzung): bestanden / Muenze | Median PnL/Tag")
for n_, g in G.groupby("Indikator"):
    print(f"  {n_:24s} {((g.PF_L > 1.1) & (g.PF_T > 1.1)).mean():5.1%} / {((g.M_PF_L > 1.1) & (g.M_PF_T > 1.1)).mean():5.1%} | {g.PnL_je_Tag_MNQ.median():+6.1f} $")
for s_, g in R[R.Trades_je_Tag >= 0.3].groupby("Sitzung"):
    top = g.sort_values("PF_L", ascending=False).head(12)
    print(f"\n=== {s_}: Top 12 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f} (Muenze derselben Felder {top.M_PF_T.median():.2f})")
    print(top[["Chart", "Indikator", "Filter", "Klammer", "Stunde", "Zeitraum", "Trades_je_Tag", "Pkt_je_Trade", "PF_L", "PF_T", "PnL_je_Tag_MNQ", "M_PF_L", "M_PF_T"]].to_string(index=False))
