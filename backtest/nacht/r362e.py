# Runde 362e: Auswertung Renko-Optimierung. Kennzahlen je Variante (Sitzung): Trades/Tag, Winrate, Brutto-Pkt/Trade, PF netto, PF Lernen/Test, PnL/Tag. Auswahl-Test.
import glob; import numpy as np, pandas as pd
EIN = ["nach >=1 Gegenkerze", "nach >=2 Gegenkerzen", "BOS-Stein", "nur 1. Ruecksetzer nach BOS"]; AUS = ["1. Gegenkerze", "2 Gegenkerzen", "CHoCH", "Trail 2 Steine", "Ziel 2R"]
FN = ["kein Filter", "60m-Trend", "VWAP Sitzung", "EMA50 5m"]; rows = []
for f in sorted(glob.glob("nacht/r362_acc_*.npz")):
    z = np.load(f); A = z["ACC"]; C = z["cfg"]; tg = list(z["tage"]); sn = f.split("_")[-1][:-4]; nt = len(tg); nL = int(nt * 2 / 3)
    for ci, (b, rev, ein, aus, fi) in enumerate(C):
        X = A[ci]; L, T = X[:nL].sum(0), X[nL:].sum(0); G = X.sum(0)
        if G[0] < 30: continue
        tag = X[:, 1]; eq = np.cumsum(tag)
        rows.append(dict(Sitzung=sn, Renko=int(b), Umkehr=int(rev), Einstieg=EIN[ein], Ausstieg=AUS[aus], Filter=FN[fi], Zeitraum=f"{tg[0]} bis {tg[-1]}", Trades_je_Tag=G[0] / nt,
                         Winrate=G[5] / G[0], Brutto_Pkt=G[2] / G[0], PF=G[3] / max(G[4], 1e-9), PF_L=L[3] / max(L[4], 1e-9), PF_T=T[3] / max(T[4], 1e-9), PnL_je_Tag=G[1] / nt,
                         bester_Tag=tag.max(), schlechtester_Tag=tag.min(), max_Rueckgang=(eq - np.maximum.accumulate(eq)).min(), n_L=L[0], n_T=T[0]))
R = pd.DataFrame(rows); R.to_csv("nacht/r362e_alle.csv.gz", index=False)
pd.set_option("display.width", 330); pd.set_option("display.max_rows", 200)
print(f"Varianten {len(R):,} | PF netto > 1: {(R.PF > 1).mean():.1%} | Brutto > 1,74 Pkt: {(R.Brutto_Pkt > 1.74).mean():.1%} | Brutto > 0: {(R.Brutto_Pkt > 0).mean():.1%}")
for col in ("Renko", "Umkehr", "Einstieg", "Ausstieg", "Filter", "Sitzung"):
    print(f"\nMedian je {col}:"); print(R.groupby(col).agg(Trades_Tag=("Trades_je_Tag", "median"), Brutto_Pkt=("Brutto_Pkt", "median"), PF=("PF", "median"), Anteil_PF_ueber_1=("PF", lambda s: (s > 1).mean())).round(3).to_string())
Q = R[(R.n_L >= 50) & (R.n_T >= 20)]
top = Q.sort_values("PF_L", ascending=False).head(25)
print(f"\nTop 25 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f} ({(top.PF_T > 1).mean():.0%} > 1):")
print(top[["Sitzung", "Renko", "Umkehr", "Einstieg", "Ausstieg", "Filter", "Zeitraum", "Trades_je_Tag", "Winrate", "Brutto_Pkt", "PF", "PF_L", "PF_T", "PnL_je_Tag", "schlechtester_Tag", "max_Rueckgang"]].round(2).to_string(index=False))
viel = Q[Q.Trades_je_Tag >= 20].sort_values("PF_L", ascending=False).head(15)
print(f"\nMit >= 20 Trades/Tag: Top 15 nach PF Lernen -> PF Test Median {viel.PF_T.median():.2f}")
print(viel[["Sitzung", "Renko", "Umkehr", "Einstieg", "Ausstieg", "Filter", "Trades_je_Tag", "Winrate", "Brutto_Pkt", "PF", "PF_L", "PF_T", "PnL_je_Tag"]].round(2).to_string(index=False))
