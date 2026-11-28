# r717: Abgleich NorthTrader-Backtest Kern-Bot MNQ (Kennzahlen vom Nutzer: 23 Trades, 9 W / 14 L, PF 1,48, +4.192 $) mit der Python-Rechnung
# (r667-Handel auf MNQ-Minuten, 3 MNQ, eine Position, Tagessperre 600 $, Kosten 1,74 Pkt). Zeitraum ab 21.09.2026 wie beim Gold-Abgleich.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)
D = m["lade"]("daten/mnq_1m_db.parquet"); T0 = pd.Timestamp("2000-01-01")
print("Daten bis", T0 + pd.Timedelta(days=int(D["TAG"].max())))
for nm, ae in (("F5 (Stop A = 0,25 ATR)", m["F5"]), ("V2 (Stop A = Range 09:15-09:29)", dict(m["F5"], aRange=True, aZiel=2.0))):
    y, X = m["tagesreihe"](D, ae, (2026, 2026), False)
    for ab in ("2026-09-21", "2026-10-19"):
        Z = X[X.tag >= (pd.Timestamp(ab) - T0).days]; u = Z.usd.values
        print(f"{nm} ab {ab}: Trades {len(Z)} (A {int((Z.bot == 'A').sum())}, B {int((Z.bot != 'A').sum())}), Gewinner {int((u > 0).sum())} / Verlierer {int((u <= 0).sum())}, "
              f"PF {m['pf'](u):.2f}, Netto {u.sum():+.0f} $")
    if nm.startswith("F5"):
        Z = X[X.tag >= (pd.Timestamp("2026-09-21") - T0).days].copy(); Z["Datum"] = [(T0 + pd.Timedelta(days=int(t))).date() for t in Z.tag]
        print(Z[["Datum", "bot", "usd"]].to_string(index=False))
