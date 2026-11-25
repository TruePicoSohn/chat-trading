# r610: Nutzerfrage "war Fassung 4 nicht besser als 5?" - Vergleich NUR 2021-heute (MNQ-Minuten, Kosten streng 1,74 Pkt, 3 MNQ je Bot, gleiche Logik wie r606).
# Fassung 4: B bis 15:00, nur EINE Position, Tagessperre 900 $. Fassung 5: B bis 12:00, gleiche Richtung darf dazu, Tagessperre 600 $.
# Die Aenderungen 4 -> 5 wurden nur auf den Tick-Jahren 12/2024-11/2026 ausgesucht -> 2021-2023 ist fuer diesen Vergleich unberuehrt.
import sys; sys.argv = ["x"]; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
pd.set_option("display.width", 250)
VAR = (("Fassung 4", dict(bBis=900, eine=True, limit=900.0)), ("Fassung 5", {}), ("Fassung 5, nur eine Position", dict(eine=True)))
tj = pd.Series(JA, index=TAG).groupby(level=0).first(); z = []; zj = []
for nm, ae in VAR:
    P = dict(BASIS, **ae); X = g2["regeln"](kandidaten(P, 2021, 2026), P)
    for zr, j0, j1 in (("2021-23 (unberuehrt)", 2021, 2023), ("2024-26 (Auswahljahre)", 2024, 2026), ("2021-26", 2021, 2026)):
        kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if j0 <= tj.get(t, 0) <= j1))); Xz = X[X.tag.isin(kal)]
        y = Xz.groupby("tag").usd.sum().reindex(kal, fill_value=0.0); d = pd.Timestamp("2000-01-01") + pd.to_timedelta(kal, unit="D"); m = pd.Series(y.values, index=d).groupby(d.strftime("%Y-%m")).sum()
        z.append({"Variante": nm, "Zeitraum": zr, "Trades": len(Xz), "PF": round(pf(Xz.usd.values), 2), "$/Monat": round(m.mean()), "Monate +": f"{(m > 0).sum()}/{len(m)}",
                  "schlechtester Monat $": round(m.min()), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()), "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2)})
    for j, G in X.groupby(X.tag.map(tj)): zj.append({"Variante": nm, "Jahr": j, "PF": round(pf(G.usd.values), 2), "$": round(G.usd.sum())})
R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r610_f4_gegen_f5.csv", index=False)
J = pd.DataFrame(zj).pivot(index="Jahr", columns="Variante", values=["PF", "$"]); print("\nJe Jahr:"); print(J.to_string())
