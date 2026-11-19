# Runde 510: Tageszeit-Drift Gold ueber 4 Jahre echte Ticks (HistData 2023-25 Mitte, Binance-Perp 2026): Rendite je NY-Stunde und je Halte-Fenster a->b
# (Handelstag 18:00-17:00 NY). Netto nach 0,35 $ je Runde. "Ueberschuss" = Fenster-Rendite minus anteiliger Tages-Drift (bereinigt um "Gold steigt").
import numpy as np, pandas as pd
QU = {"XAUH23": 2023, "XAUH24": 2024, "XAUH25": 2025, "XAU": 2026}; zeilen = []
for a, j in QU.items():
    k = pd.read_parquet(f"daten/hf/{a}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    df = pd.DataFrame({"c": k.c.to_numpy(), "tag": (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d"), "h": ny.hour, "wd": ny.day_of_week})
    st = df.groupby(["tag", "h"]).c.last().unstack()           # Schlusskurs am Ende jeder NY-Stunde
    st = st[[h for h in list(range(18, 24)) + list(range(0, 17)) if h in st.columns]]
    st = st.dropna(thresh=20); st["jahr"] = j; zeilen.append(st)
S = pd.concat(zeilen); stunden = [c for c in S.columns if c != "jahr"]; print(f"{len(S)} Handelstage, Stunden {stunden}")
# Stunden-Rendite in $ (Schluss h minus Schluss der vorigen Stunde)
R = S[stunden].diff(axis=1); R["jahr"] = S.jahr
print("\nMittlere Rendite je NY-Stunde in $ (Ende der Stunde):")
print(R.groupby("jahr")[stunden[1:]].mean().T.round(2).to_string())
# Halte-Fenster a -> b (Einstieg Schluss Stunde a, Ausstieg Schluss Stunde b)
erg = []
tag_drift = (S[stunden[-1]] - S[stunden[0]])
for ia, ha in enumerate(stunden):
    for ib in range(ia + 1, len(stunden)):
        hb = stunden[ib]; w = S[hb] - S[ha]; anteil = (ib - ia) / (len(stunden) - 1); ex = w - anteil * tag_drift
        for richtung in (1, -1):
            netto = richtung * w - 0.35; z = {"von": ha, "bis": hb, "richtung": "Long" if richtung == 1 else "Short"}
            for j in QU.values():
                m = S.jahr == j; z[f"n{j}"] = netto[m].mean(); z[f"x{j}"] = (richtung * ex[m]).mean()
            v = netto.dropna(); z["t"] = v.mean() / (v.std() / np.sqrt(len(v))); z["netto_alle"] = v.mean(); z["pf"] = v[v > 0].sum() / -v[v < 0].sum()
            erg.append(z)
E = pd.DataFrame(erg); jj = list(QU.values())
E["alle_jahre_netto_plus"] = (E[[f"n{j}" for j in jj]] > 0).all(axis=1); E["alle_jahre_ueberschuss_plus"] = (E[[f"x{j}" for j in jj]] > 0).all(axis=1)
E.to_csv("nacht/r510_fenster.csv", index=False)
print(f"\n{len(E)} Fenster (Long+Short). Netto plus in allen 4 Jahren: {E.alle_jahre_netto_plus.sum()} | davon auch Ueberschuss (ueber Tages-Drift) in allen Jahren: "
      f"{(E.alle_jahre_netto_plus & E.alle_jahre_ueberschuss_plus).sum()}")
cols = ["von", "bis", "richtung", "pf", "t", "netto_alle"] + [f"n{j}" for j in jj] + [f"x{j}" for j in jj]
print("\nBeste nach t-Wert, die in allen Jahren netto UND im Ueberschuss plus sind:")
print(E[E.alle_jahre_netto_plus & E.alle_jahre_ueberschuss_plus].sort_values("t", ascending=False).head(15)[cols].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print("\nBeste Short-Fenster (alle Jahre netto plus):")
print(E[E.alle_jahre_netto_plus & (E.richtung == "Short")].sort_values("t", ascending=False).head(8)[cols].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
