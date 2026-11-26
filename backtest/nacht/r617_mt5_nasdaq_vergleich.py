# r617: MT5-Tester-Bericht des Nutzers (Kern-Bot-EA v1.10, NAS100ft = Vantage-Nasdaq-Future-CFD, M1, 2026-01-01..11-25, 0,2 Lots, nur eine Position)
# Trade fuer Trade gegen den Python-Backtest (r606 BASIS, eine Position, MNQ rueckgerechnet) vergleichen. "Gewinn in Pips" = Kurspunkte/0,01 x Lots.
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, openpyxl
P = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/fded1665-nasdaq_1_min_chart.xlsx"
rows = [r for r in openpyxl.load_workbook(P, data_only=True).active.iter_rows(values_only=True)]
i0 = next(i for i, r in enumerate(rows) if r[0] == "Trades"); kopf = [str(x) for x in rows[i0 + 1]]
T = pd.DataFrame([r for r in rows[i0 + 2:] if r[0] and r[2] not in (None, "balance")], columns=kopf).dropna(subset=["Richtung"]).reset_index(drop=True)
T["Zeit"] = pd.to_datetime(T.Zeit); T[["Preis", "Gewinn", "Volumen"]] = T[["Preis", "Gewinn", "Volumen"]].astype(float)
assert (T.Richtung.values[0::2] == "in").all() and (T.Richtung.values[1::2] == "out").all(), "nicht abwechselnd (eine Position erwartet)"
E, X = T.iloc[0::2].reset_index(drop=True), T.iloc[1::2].reset_index(drop=True)
M = pd.DataFrame({"t": E.Zeit - pd.Timedelta(hours=7), "bot": E.Kommentar.str.contains("Kern A").map({True: "A", False: "B"}), "d": np.where(E.Typ == "buy", 1, -1),
                  "e": E.Preis, "x": X.Preis, "grund": X.Kommentar.fillna("15:55").str.split().str[0], "lots": E.Volumen, "pips": X.Gewinn})
M["pkt"] = M.d * (M.x - M.e); M["datum"] = M.t.dt.date
assert np.allclose(M.pkt * M.lots / 0.01, M.pips, atol=1.0), "Pips-Umrechnung passt nicht"
print(f"MT5: {len(M)} Trades (A {int((M.bot == 'A').sum())}, B {int((M.bot == 'B').sum())}), Summe {M.pkt.sum():,.1f} Index-Punkte je 1 Kontrakt/Lot-Einheit "
      f"(= {M.pips.sum():,.1f} Pips bei {M.lots.iloc[0]} Lots), Treffer {100 * (M.pkt > 0).mean():.1f} %")
g = {"__name__": "modul"}; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
PB = dict(g["BASIS"], eine=True); C = g["kandidaten"](PB, 2026, 2026); acc = []
for tag, G in C.sort_values(["tag", "j_ein"]).groupby("tag"):
    of = []; an = []; n = 0
    for x in G.itertuples():
        of = [o for o in of if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in an if ja <= x.j_ein)
        if geschl <= -PB["limit"] or n >= PB["maxT"] or of: continue
        acc.append(dict(tag=tag, bot=x.bot, d=x.d, pkt_py=x.pkt + g["KOST"])); of.append(x); an.append((x.j_aus, x.pkt * 6)); n += 1
B = pd.DataFrame(acc); B["datum"] = (pd.Timestamp("2000-01-01") + pd.to_timedelta(B.tag, unit="D")).dt.date
B = B[B.datum <= M.datum.max()]
V = M.merge(B, on=["datum", "bot", "d"], how="outer", indicator=True)
gl = V[V._merge == "both"]
print(f"Python-Backtest 2026 (gleicher Zeitraum): {len(B)} Trades, Summe {B.pkt_py.sum():,.1f} Pkt (vor Kosten)")
print(f"Gleich (Tag+Bot+Richtung): {len(gl)} | nur MT5: {int((V._merge == 'left_only').sum())} | nur Python: {int((V._merge == 'right_only').sum())}")
print(f"Bei gleichen Trades: MT5 {gl.pkt.sum():,.1f} Pkt vs Python {gl.pkt_py.sum():,.1f} Pkt -> Unterschied {(gl.pkt - gl.pkt_py).mean():+.2f} Pkt je Trade (Spread/Kurs-Unterschied CFD vs MNQ)")
print(f"Gleiches Ergebnis (Gewinn/Verlust) bei {100 * (np.sign(gl.pkt) == np.sign(gl.pkt_py)).mean():.1f} % der gleichen Trades")
print("\nNur MT5 (erste 12):"); print(V[V._merge == "left_only"][["datum", "bot", "d", "e", "x", "pkt", "grund"]].head(12).to_string(index=False))
print("\nNur Python (erste 12):"); print(V[V._merge == "right_only"][["datum", "bot", "d", "pkt_py"]].head(12).to_string(index=False))
mon = M.groupby(M.t.dt.strftime("%Y-%m")).pkt.sum(); print("\nMT5 je Monat (Index-Punkte je Kontrakt):"); print(mon.round(0).to_string())
V.to_csv("nacht/r617_mt5_nasdaq_vergleich.csv", index=False)
