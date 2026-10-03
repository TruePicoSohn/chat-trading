# Runde 349e: Auswertung r349 (Absorption kreuz und quer auf allen Handelszeiten). Je Sitzung x Chart x Set x Einstieg x Stop x CRV x Richtung x Stunde(n) x Trend x VWAP.
import sys, itertools, glob; import numpy as np, pandas as pd
STOP = (3, 8, 16); CRV = (1, 2, 3, 4); ART = ("E2 Stop ueber Hoch", "E3 Markt"); rows = []
for f in sorted(glob.glob("nacht/r349_acc_*.npz")):
    z = np.load(f); ACC = z["ACC"]; CH = list(z["charts"]); SETS = list(z["sets"]); nt = int(z["ntage"]); NL = int(z["NL"]); m0 = int(z["m0"]); NH = int(z["NH"]); sn = f.split("_")[-1][:-4]
    tage = list(z["tage"]); nTT = nt - NL
    STD = {f"{(m0 + 60 * h) // 60:02d}h": [h] for h in range(NH)}; STD["ganze Sitzung"] = list(range(NH))
    for (rn, ri), (hn, hi), (tn, tix), (vn, vix) in itertools.product({"beide": [0, 1], "nur Long": [0], "nur Short": [1]}.items(), STD.items(),
                                                                     {"egal": [0, 1, 2], "mit 60m-Trend": [2]}.items(), {"egal": [0, 1, 2], "mit VWAP-Seite": [2]}.items()):
        S = ACC[:, :, :, :, :, ri][:, :, :, :, :, :, hi][:, :, :, :, :, :, :, tix][:, :, :, :, :, :, :, :, vix].sum(axis=(5, 6, 7, 8))
        n_L, n_T = S[..., 0, 0], S[..., 1, 0]
        for c, s, a, st, cr in zip(*np.nonzero((n_L >= 30) & (n_T >= 10))):
            L, T = S[c, s, a, st, cr, 0], S[c, s, a, st, cr, 1]
            rows.append((sn, CH[c], SETS[s], ART[a], STOP[st], CRV[cr], rn, hn, tn, vn, L[0], T[0], L[4] / max(L[5], 1e-9), T[4] / max(T[5], 1e-9), L[2] / max(L[3], 1e-9), T[2] / max(T[3], 1e-9),
                         (L[6] + T[6]) / (L[0] + T[0]), ((L[1] + T[1]) - 1.24 * (L[0] + T[0])) * 2 / nt, (T[1] - 1.24 * T[0]) * 2 / max(nTT, 1), (L[0] + T[0]) / nt, f"{tage[0]} bis {tage[-1]}"))
R = pd.DataFrame(rows, columns=["Sitzung", "Chart", "weggelassen", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Stunde", "Trend", "VWAP", "n_L", "n_T", "PF_L", "PF_T", "PF_L_NQ", "PF_T_NQ",
                                "Treffer", "PnL_je_Tag_MNQ", "PnL_Test_je_Tag_MNQ", "Trades_je_Tag", "Zeitraum"])
R["voll"] = R.weggelassen == ""; R["basis"] = R.weggelassen.str.count(r"\|") == 4
R.to_parquet("nacht/r349e_alle.parquet")
pd.set_option("display.width", 420); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 48)
ok = (R.PF_L > 1.1) & (R.PF_T > 1.1)
print(f"Konfigurationen {len(R):,} (MNQ-Kosten) | Lernen>1,1 UND Test>1,1: alle {ok.mean():.1%} | volles Setup {ok[R.voll].mean():.1%} | Basis (jede Kerze) {ok[R.basis].mean():.1%}")
print("\nJe Sitzung und Stunde (ganzes Raster, volles Setup vs. Basis): Anteil bestanden | Median PF Test")
for (sn, h), g in R.groupby(["Sitzung", "Stunde"]):
    a, b = g[g.voll], g[g.basis]
    print(f"  {sn:7s} {h:14s} voll {((a.PF_L > 1.1) & (a.PF_T > 1.1)).mean():5.1%} ({len(a):6d}) PF_T {a.PF_T.median():.2f} | Basis {((b.PF_L > 1.1) & (b.PF_T > 1.1)).mean():5.1%} PF_T {b.PF_T.median():.2f}")
print("\nJe Chart (alle Sitzungen, volles Setup): Anteil bestanden | Median PF Test | Median PnL/Tag MNQ")
for c, g in R[R.voll].groupby("Chart", sort=False):
    print(f"  {c:10s} {((g.PF_L > 1.1) & (g.PF_T > 1.1)).mean():5.1%} | {g.PF_T.median():.2f} | {g.PnL_je_Tag_MNQ.median():+.1f} $")
print("\nWirkung jeder Bedingung (Median PF Test mit - ohne):")
for b_ in ("Farbe", "Delta-Divergenz", "POC", "Docht-Delta", "Bestaetigung"):
    R["_k"] = R.weggelassen.apply(lambda w: "|".join(x for x in w.split("|") if x and x != b_)); R["_mit"] = ~R.weggelassen.str.contains(b_)
    key = ["Sitzung", "Chart", "_k", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Stunde", "Trend", "VWAP"]
    m = R[R._mit][key + ["PF_T", "PF_L"]].merge(R[~R._mit][key + ["PF_T", "PF_L"]], on=key, suffixes=("", "_o"))
    print(f"  {b_:16s} Lernen {(m.PF_L - m.PF_L_o).median():+.3f} | Test {(m.PF_T - m.PF_T_o).median():+.3f} | Test besser in {(m.PF_T > m.PF_T_o).mean():.0%}")
Q = R[(R.n_L >= 60)]
for sn, g in Q.groupby("Sitzung"):
    top = g.sort_values("PF_L", ascending=False).head(15); tb = g[g.basis].sort_values("PF_L", ascending=False).head(15)
    print(f"\n=== {sn}: Top 15 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f} (Basis-Auswahl {tb.PF_T.median():.2f})")
    print(top[["Chart", "weggelassen", "Einstieg", "Stop_Ticks", "CRV", "Richtung", "Stunde", "Trend", "VWAP", "Zeitraum", "Trades_je_Tag", "Treffer", "PF_L", "PF_T", "PnL_je_Tag_MNQ", "PnL_Test_je_Tag_MNQ"]].to_string(index=False))
