# Runde 355e: Auswertung KEY-LEVEL-FILTER. Je Sitzung x Chart x Regelgruppe: alle Trades vs. nur an einem Level (<=1,5 / <=4 Pkt) vs. ohne Level, und je Level-Typ.
# Kennzahlen: Zeitraum, Trades/Tag, Winrate, Profitfaktor (Lernen/Test), PnL/Tag (1 MNQ). Bestanden = PF > 1,1 in Lernen UND Test.
import glob; import numpy as np, pandas as pd
pd.set_option("display.width", 330); pd.set_option("display.max_rows", 400); rows = []
for f in sorted(glob.glob("nacht/r355_acc_*.npz")):
    z = np.load(f); A = z["ACC"]; NAM = list(z["namen"]); CH = list(z["charts"]); LVN = list(z["lv"]); nt = int(z["ntage"]); tg = list(z["tage"]); sn = f.split("_")[-1][:-4]
    FIL = {"alle Trades": list(range(21)), "an Level <=1,5 Pkt": list(range(0, 20, 2)), "an Level <=4 Pkt": list(range(20)), "kein Level": [20]}
    for j, l in enumerate(LVN): FIL[f"nur {l} (<=4)"] = [2 * j, 2 * j + 1]
    for c in range(len(CH)):
        for r, nm in enumerate(NAM):
            grp = nm.split(" | ")[0] if nm.startswith("Absorption") else "Indikator"
            for c_ in (0, 1):
                if c_ == 1 and grp != "Indikator": continue
                X = A[c, r, c_].sum(axis=(0, 1))            # Level-Kategorie x Periode x Stat
                for fn, cats in FIL.items():
                    S = X[cats].sum(0); L, T = S[0], S[1]
                    if L[0] < 20 or T[0] < 8: continue
                    rows.append(dict(Sitzung=sn, Chart=CH[c], Gruppe=grp if c_ == 0 else "Muenze", Regel=nm, Filter=fn, Zeitraum=f"{tg[0]} bis {tg[-1]}", Trades_je_Tag=(L[0] + T[0]) / nt,
                                     Winrate=(L[4] + T[4]) / (L[0] + T[0]), PF_L=L[2] / max(L[3], 1e-9), PF_T=T[2] / max(T[3], 1e-9), PnL_je_Tag=(L[1] + T[1]) * 2 / nt, PF=(L[2] + T[2]) / max(L[3] + T[3], 1e-9)))
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1.1) & (R.PF_T > 1.1); R.to_csv("nacht/r355e_alle.csv.gz", index=False)
print(f"Felder {len(R):,}")
print("\nGESAMT je Filter und Gruppe: Anteil bestanden | Median PF | Median Winrate | Median PnL/Tag (1 MNQ) | Median Trades/Tag")
t = R.groupby(["Filter", "Gruppe"]).agg(bestanden=("besteht", "mean"), PF=("PF", "median"), Winrate=("Winrate", "median"), PnL_Tag=("PnL_je_Tag", "median"), Trades_Tag=("Trades_je_Tag", "median"), n=("besteht", "size"))
print(t.assign(bestanden=lambda q: (q.bestanden * 100).round(1), Winrate=lambda q: (q.Winrate * 100).round(0)).round(2).to_string())
print("\nJe Sitzung (Absorption voll / Indikator / Muenze): bestanden alle Trades -> an Level <=4 -> an Level <=1,5")
for s_, g in R.groupby("Sitzung"):
    zz = []
    for gr in ("Absorption voll", "Absorption jede Kerze", "Indikator", "Muenze"):
        h = g[g.Gruppe == gr]; zz.append(f"{gr}: " + " -> ".join(f"{h[h.Filter == fl].besteht.mean() * 100:.1f}%" for fl in ("alle Trades", "an Level <=4 Pkt", "an Level <=1,5 Pkt")))
    print(f"  {s_:7s} " + " | ".join(zz))
for s_, g in R[(R.Filter != "alle Trades") & (R.Gruppe != "Muenze") & (R.Trades_je_Tag >= 0.15)].groupby("Sitzung"):
    top = g.sort_values("PF_L", ascending=False).head(12); m = R[(R.Sitzung == s_) & (R.Gruppe == "Muenze") & (R.Filter != "alle Trades") & (R.Trades_je_Tag >= 0.15)].sort_values("PF_L", ascending=False).head(12)
    print(f"\n=== {s_}: Top 12 (mit Level-Filter) nach PF Lernen -> PF Test Median {top.PF_T.median():.2f} | gleiche Auswahl Muenze {m.PF_T.median():.2f}")
    print(top[["Chart", "Regel", "Filter", "Zeitraum", "Trades_je_Tag", "Winrate", "PF_L", "PF_T", "PnL_je_Tag"]].round(2).to_string(index=False))
