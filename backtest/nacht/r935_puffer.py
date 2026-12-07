# r935: Auszahlungs-Puffer im FTMO-Konto. Vorab r935_vorab.json. Aufruf: cd backtest/nacht && python3 r935_puffer.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
Y = (T.y + (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)).rename("y")
s9 = open("r869c_risiko.py").read(); kt = s9[s9.index("def konto"):s9.index("def lauf")]
assert kt.count("PUF = 0.10 * S") == 1
exec(kt.replace("PUF = 0.10 * S", "PUF = PUFFER * S"))
ER_ = {}
for pu in (0.04, 0.06, 0.08, 0.10, 0.12):
    PUFFER = pu; r = [f"Puffer {pu:.0%}:"]
    for von, bis, zn in (("2021-01-01", "2023-12-31", "21-23"), ("2024-01-01", "2026-12-31", "24-26"), ("2021-01-01", "2026-12-31", "21-26")):
        E = lauf(von, bis, "C0", n=1500); ER_[(pu, zn)] = E; r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
v10 = (ER_[(0.10, "21-23")].verl > 0).mean()
kand = [pu for pu in (0.04, 0.06, 0.08, 0.10, 0.12) if (ER_[(pu, "21-23")].verl > 0).mean() <= v10 + 0.02]
sel = max(kand, key=lambda pu: ER_[(pu, "21-23")].summe.median())
a, b = ER_[(0.10, "24-26")], ER_[(sel, "24-26")]
ok = sel != 0.10 and b.summe.median() > a.summe.median() and (b.verl > 0).mean() <= (a.verl > 0).mean() + 0.02
q(f"  Lern-Auswahl: Puffer {sel:.0%} -> Pruefen {b.summe.median() / 48:,.0f} vs {a.summe.median() / 48:,.0f} $/Mon, Verlust {(b.verl > 0).mean():.0%} vs {(a.verl > 0).mean():.0%} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r935_log.txt", "w").write("\n".join(LOG) + "\n")
