# r808c (beschreibend): alle Kennzahlen FTMO 200K Swing je Bot und gesamt, Tagesergebnisse 2021-01-04..2026-11-23 (100K-Plan r770 + 9 Regeln, x2).
import numpy as np, pandas as pd
src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
B = {c: 2 * tb[c].reindex(alle_idx).fillna(0) for c in tb.columns}; B["9 Rueckkauf-Regeln"] = 2 * r9a; B["GESAMT"] = sum(B.values())
J = (alle_idx[-1] - alle_idx[0]).days / 365.25; Z = []
for nm, y in B.items():
    t = y[y != 0]; g, v = t[t > 0], t[t < 0]; eq = y.cumsum(); mon = y.groupby(y.index.to_period("M")).sum()
    Z.append({"Bot": nm, "Handelstage": len(t), "je Jahr": round(len(t) / J), "PF (Tage)": round(g.sum() / -v.sum(), 2), "Treffer": f"{len(g) / len(t):.0%}",
              "Ø Gewinntag": round(g.mean()), "Ø Verlusttag": round(v.mean()), "$/Monat": round(y.sum() / (J * 12)), "$/Jahr": round(y.sum() / J),
              "Monate plus": f"{(mon > 0).mean():.0%}", "max. Rueckgang": round((eq.cummax() - eq).max()), "schlechtester Tag": round(y.min()), "bester Tag": round(y.max())})
q(pd.DataFrame(Z).to_string(index=False))
q("\nJahr fuer Jahr ($):")
q(pd.DataFrame({nm: y.groupby(y.index.year).sum().round() for nm, y in B.items()}).astype(int).to_string())
q("\nKorrelation der Tagesergebnisse:")
q(pd.DataFrame({k: v for k, v in B.items() if k != "GESAMT"}).corr().round(2).to_string())
open("r808c_log.txt", "w").write("\n".join(LOG) + "\n")
