# Auswertung r182: Bibliothek auf Tick-Sekunden 2026. Echt vs. Muenzwurf, stabile Kombis, Familien, und Abweichung Kerzen (r147, 2026) vs. Ticks je Ausstieg.
import numpy as np, pandas as pd
E = pd.read_pickle("nacht/r182.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 45); pd.set_option("display.max_rows", 100)
E = E[(E.n_A >= 25) & (E.n_B >= 20)].copy(); E["min"] = E[["pf_A", "pf_B"]].min(axis=1)
E["familie"] = E.einstieg.str.replace(r" \d+m$", "", regex=True).str.replace(r"ORB-Raster \d\d:00", "ORB-Raster", regex=True)
for zuf, g in E.groupby("zufall"):
    print(f"{'MUENZWURF' if zuf else 'ECHT     '}: {len(g)} Kombis | PF>1 Jan-Mai {(g.pf_A > 1).mean():.0%} | Jun-Sep {(g.pf_B > 1).mean():.0%} | beide>1 {((g.pf_A > 1) & (g.pf_B > 1)).mean():.1%} | beide>=1,3: {((g.pf_A >= 1.3) & (g.pf_B >= 1.3)).sum()}"
          f" | Jan-Mai PF>=1,3 -> Jun-Sep Median {g[g.pf_A >= 1.3].pf_B.median():.2f}")
e = E[~E.zufall]; k = ["einstieg", "fenster", "filter", "exit", "n_A", "pf_A", "n_B", "pf_B", "usd_B"]
print("\n== Top 30 stabil (schlechterer PF beider Zeitraeume), echte Ticks:"); print(e.sort_values("min", ascending=False).head(30)[k].round(2).to_string(index=False))
w = lambda g: ((g.pf_A > 1.1) & (g.pf_B > 1.1)).mean()
fam = E.groupby(["familie", "zufall"]).apply(w).unstack(); fam.columns = ["echt", "muenz"]; fam["vorsprung"] = fam.echt - fam.muenz; fam["n"] = e.groupby("familie").size()
print("\n== Familien mit Vorsprung vor dem Muenzwurf (Anteil PF>1,1 in beiden Zeitraeumen):"); print(fam[fam.n >= 40].sort_values("vorsprung", ascending=False).head(25).round(2).to_string())
# Vergleich mit Kerzen-Ergebnis 2026 (r147: pf_C = 2026 auf 1m-Kerzen)
K = pd.read_pickle("nacht/r147_MNQ_erg.pkl"); K = K[~K.zufall & (K.n_C >= 30)]
T = pd.read_pickle("nacht/r182.pkl"); T = T[~T.zufall]; T["n_2026"] = T.n_A + T.n_B; T["usd_2026"] = T.usd_A + T.usd_B
j = K.merge(T, on=["einstieg", "fenster", "filter", "exit"]); j = j[j.n_2026 >= 30]
j["usd_kerzen_je_trade"] = j.usd_C / j.n_C; j["usd_ticks_je_trade"] = j.usd_2026 / j.n_2026
print("\n== Kerzen vs. Ticks 2026 (Ø $ je Trade und Kontrakt, Median ueber alle Kombis) je Ausstieg:")
print(j.groupby("exit")[["usd_kerzen_je_trade", "usd_ticks_je_trade"]].median().round(2).to_string())
print(f"Rang-Korrelation Kerzen- vs. Tick-Ergebnis je Kombi: {j.usd_kerzen_je_trade.rank().corr(j.usd_ticks_je_trade.rank()):.2f}")
