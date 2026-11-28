# r716: Abgleich NorthTrader-Backtest Gold-Bot (GNF ALT+NEU, 21.09.-27.11.2026, 7 Trades vom Nutzer) mit der Python-Rechnung (r664-Regel).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
a, k20, e, x, atrv = T.a.values, T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values
ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv) & (atrv > 0); r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(r) / np.where(ok, atrv, np.inf)
i = np.flatnonzero(ok & (q > 0.5)); sd = np.sign(r[i]).astype(np.int64); g = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, 0.5 * atrv[i], MO, MH, ML)
zeit = pd.to_datetime(t[e[i]], unit="s", utc=True).tz_convert("America/New_York") if t.max() < 1e11 else pd.to_datetime(t[e[i]], utc=True).tz_convert("America/New_York")
Z = pd.DataFrame({"Einstieg_NY": zeit, "Seite": np.where(sd > 0, "Long", "Short"), "Einheiten": np.where(q[i] > 0.75, 2, 1), "Nacht_ATR": np.round(q[i], 2),
                  "Einstieg": MO[e[i]], "Ausstieg_16_25_oder_Stop": np.round(MO[e[i]] + sd * g, 2), "Punkte": np.round(g, 2), "ATR20": np.round(atrv[i], 1)})
Z = Z[Z.Einstieg_NY >= pd.Timestamp("2026-09-21", tz="America/New_York")]
pd.set_option("display.width", 200); print(Z.to_string(index=False))
nt = pd.DataFrame({"Tag": ["2026-10-22", "2026-10-30", "2026-11-04", "2026-11-10", "2026-11-12", "2026-11-18", "2026-11-23"], "Seite": ["Short", "Short", "Long", "Short", "Short", "Short", "Long"],
                   "Anz": [2, 1, 2, 1, 2, 1, 1], "Ein": [4084.5, 3972.6, 4050.4, 4080.9, 3929.9, 3768.1, 3624.1], "Aus": [4038.3, 3886.8, 4074.3, 4038.0, 3877.9, 3729.1, 3636.6]})
print("\nNorthTrader (Nutzer):"); print(nt.to_string(index=False))
