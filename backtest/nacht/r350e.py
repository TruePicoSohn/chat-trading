# Runde 350e: Auswertung Daytrading-Raster r350 je Uhrzeit und Familie (bestanden = PF>1 in Lernen, Pruefen UND Test 2026) gegen Muenze,
# Auswahl-Test, Top-Liste mit Zeitraum / Trades je Tag / PnL je Tag (Futures $ je 1 Kontrakt, BTC Basispunkte bei 1x).
import sys; import numpy as np, pandas as pd
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import matrizen
pd.set_option("display.width", 330); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 58)
for mk in sys.argv[1:]:
    Xm = matrizen(mk); nd = len(Xm["datum"]); zr = f"{Xm['datum'][0]:%Y-%m} bis {Xm['datum'][-1]:%Y-%m}"
    X = pd.read_csv(f"nacht/r350_{mk}_ergebnisse.csv.gz"); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1)
    tok = X.Setup.str.split(" "); X["Uhrzeit"] = tok.str[0] + (" UTC" if mk == "BTC" else ""); X["Familie"] = X.Setup.str.split(" ", n=(2 if mk == "BTC" else 1)).str[-1].str.replace(" mit", " (mit)").str.replace(" gegen", " (gegen)")
    X["Fam"] = X.Familie.str.replace(r" \((mit|gegen)\)", "", regex=True)
    print(f"\n################ {mk} ({zr}, {nd} Tage) | Varianten {len(X):,}")
    g = X.groupby("Kontrolle").besteht.mean(); print(f"  bestanden gesamt: Setups {g.get('mit', 0):.1%} | Muenze {g.get('Muenze', 0):.1%}")
    t = X.pivot_table(index="Uhrzeit", columns="Kontrolle", values="besteht", aggfunc="mean"); t["Vorsprung"] = t["mit"] - t["Muenze"]
    print("\n  Je Uhrzeit (Anteil bestanden, alle Ebenen/Ausstiege): Setups vs Muenze"); print((t * 100).round(1).to_string())
    f = X.pivot_table(index="Fam", columns="Kontrolle", values="besteht", aggfunc="mean"); f["Vorsprung"] = f["mit"] - f["Muenze"]
    print("\n  Je Familie:"); print((f * 100).round(1).sort_values("Vorsprung", ascending=False).to_string())
    for ko in ("mit", "Muenze"):
        Q = X[(X.Kontrolle == ko) & (X.n_T >= 15)].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False)
        top = Q.head(30); print(f"\n  Auswahl-Test ({ko}): Top 30 nach min(PF Lernen, PF Pruefen) -> PF 2026 Median {top.PF_T.median():.2f}, {(top.PF_T > 1).mean():.0%} > 1")
        if ko == "mit":
            top = top.assign(Zeitraum=zr, Trades_je_Tag=(top.N / nd).round(3), PnL_je_Tag=(top.Summe / nd).round(2))
            print(top.head(20)[["Ebene", "Setup", "Filter", "Ausstieg", "Zeitraum", "N", "Trades_je_Tag", "PF_L", "PF_P", "PF_T", "n_T", "Summe", "PnL_je_Tag"]].to_string(index=False))
