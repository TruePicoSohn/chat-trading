# Runde 497: Welche Einzahlung braucht ein Vantage-Konto fuer woechentliche Entnahmen? Grundlage: Gold-Kern + Regeln im TESTTEIL (r491, nicht fuer
# die Auswahl benutzt) und zusaetzlich vorsichtiger Fall (R je Trade halbiert = Vorteil halb so gross). Wochen-Bootstrap 52 Wochen, 2.000 Laeufe,
# Risiko 1 % je Trade (Lots frei teilbar ab ca. 3.000 EUR), Entnahme jeden Freitag 50 % des Gewinns ueber Einzahlung.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r491_konten_test import mit_regeln, X0
D = mit_regeln(X0[X0.strategie.str.contains("FVG-Ruecklauf Asien|MSS Asien|AsienRange NY") & (X0.asset == "XAU")])
D["woche"] = D.zeit.dt.isocalendar().week.astype(int); W = [g.R.to_numpy() for _, g in D.groupby("woche")]
rng = np.random.default_rng(497)
for fall, faktor in (("Testteil wie gemessen", 1.0), ("vorsichtig (Vorteil halbiert)", 0.5)):
    print(f"\n{fall}: Ø {np.mean([w.sum() for w in W]):+.2f} R/Woche gemessen")
    for einz in (300, 1000, 3000, 10000):
        ent_w = []; ruin = 0; pos_w = []
        for _ in range(2000):
            kap = float(einz); e = []
            for wi in rng.integers(0, len(W), 52):
                for r in W[wi]:
                    r2 = r - (1 - faktor) * abs(np.mean([x.mean() for x in W]))   # Vorteil verkleinern
                    kap += kap * 0.01 * r2
                if kap > einz: b = (kap - einz) * 0.5; kap -= b; e.append(b)
                else: e.append(0.0)
                if kap < einz * 0.3: ruin += 1; break
            ent_w.append(np.mean(e)); pos_w.append(np.mean(np.array(e) > 0))
        print(f"  Einzahlung {einz:>6,} EUR: Ø Entnahme {np.median(ent_w):7,.0f} EUR/Woche | Wochen mit Entnahme {np.median(pos_w):.0%} | Konto -70 % in {ruin / 20:.1f} % der Laeufe")
