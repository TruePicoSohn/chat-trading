# r606b: NUR DIAGNOSE nach dem gescheiterten Test r606 (kein neues Urteil, keine Auswahl - die Testjahre 2024-26 sind verbraucht):
# Teile der Kombination einzeln auf 2024-26 und 2021-23, damit klar ist, woran es lag.
import sys; sys.argv = ["x"]; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
pd.set_option("display.width", 250); z = []
for JR in ((2021, 2023), (2024, 2026)):
    for nm, ae in (("Basis Fassung 5", {}), ("nur Ziel 3R", dict(aZiel=3.0, bZiel=3.0)), ("nur Ziel 2,5R", dict(aZiel=2.5, bZiel=2.5)), ("nur Trendfilter", dict(trend=True)),
                   ("Trendfilter + Ziel 3R", dict(trend=True, aZiel=3.0, bZiel=3.0))):
        P = dict(BASIS, **ae); K = kennz(kandidaten(P, *JR), P, JR); z.append({"Zeitraum": f"{JR[0]}-{JR[1] % 100:02d}", "Variante": nm, **{k: v for k, v in K.items()}})
R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r606b_diagnose.csv", index=False)
