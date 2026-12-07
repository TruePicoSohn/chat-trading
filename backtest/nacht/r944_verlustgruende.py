# r944 (Diagnose): Warum geht das FTMO-Konto verloren? Tagesgrenze vs Gesamtgrenze, Phase, Monat des Pfads; Plan = EA-Endfassung. Aufruf: cd backtest/nacht && python3 r944_verlustgruende.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
Y = (T.y + (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)).rename("y")
s9 = open("r869c_risiko.py").read(); kt = s9[s9.index("def konto"):s9.index("def lauf")]
alt = "        if v + cr[j] * f <= -0.05 * S or cum <= -0.10 * S:\n            verl += 1;"
assert kt.count(alt) == 1
kt = kt.replace(alt, "        if v + cr[j] * f <= -0.05 * S or cum <= -0.10 * S:\n            GRUND.append(('Tag' if v + cr[j] * f <= -0.05 * S else 'Gesamt', ph, mon[j], round(v), round(cr[j] * f))); verl += 1;")
exec(kt); GRUND = []
for von, bis in (("2021-01-01", "2026-12-31"),):
    E = lauf(von, bis, "C0", n=1500)
G = pd.DataFrame(GRUND, columns=["art", "phase", "monat", "tag", "carry"])
q(f"r944 - {len(G)} Kontoverluste in 1.500 Pfaden x 48 Monaten (2021-26), Pfade mit Verlust {(E.verl > 0).mean():.0%}")
q("  nach Art und Phase: " + G.groupby(["art", "phase"]).size().to_string().replace("\n", " | "))
t = G[G.art == "Tag"]; q(f"  Tagesgrenze: Tagesergebnis Median {t.tag.median():+,.0f} $, offene Nacht-Verluste Median {t.carry.median():+,.0f} $ (Anteil Faelle mit Carry < -1.000 $: {(t.carry < -1000).mean():.0%})")
open("r944_log.txt", "w").write("\n".join(LOG) + "\n")
