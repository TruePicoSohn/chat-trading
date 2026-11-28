# r722 Teil 1: MT5-Bericht des Nutzers (Vantage-EA Kern V2 NAS100ft, Zinseszins 2 %, M1 2024.01.01-2026.11.27) in Trades zerlegen.
# Aufruf: python nacht/r722_mt5_bericht_parsen.py <bericht.xlsx>  -> nacht/r722_mt5_trades.csv
import sys, warnings; warnings.filterwarnings("ignore")
import openpyxl, pandas as pd
wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True); rows = list(wb.worksheets[0].iter_rows(values_only=True))
k = next(i for i, r in enumerate(rows) if r[0] == "Trades") + 2
offen = None; out = []
for r in rows[k:]:
    if r[3] not in ("buy", "sell"): continue
    if r[4] == "in": offen = r
    elif r[4] == "out" and offen is not None:
        d = 1 if offen[3] == "buy" else -1; vol = float(offen[5])
        out.append(dict(ein=pd.Timestamp(offen[0].replace(".", "-")), aus=pd.Timestamp(r[0].replace(".", "-")), richtung=d, lots=vol,
                        p_ein=float(offen[6]), p_aus=float(r[6]), pkt=d * (float(r[6]) - float(offen[6])), usd=float(r[10]),
                        saldo=float(r[11]), art=offen[12], grund=(r[12] or "Zeit/Ende").split(" ")[0]))
        offen = None
T = pd.DataFrame(out); T["usd_je_pkt_lot"] = T.usd / T.pkt / T.lots
T.to_csv("nacht/r722_mt5_trades.csv", index=False)
print(f"Trades {len(T)}, Saldo Ende {T.saldo.iloc[-1]:.1f}")
print("Lots vorkommend:", sorted(T.lots.unique())[:30])
print("$ je Punkt und Lot (Median):", round(T.usd_je_pkt_lot.median(), 2))
T["dauer_h"] = (T.aus - T.ein).dt.total_seconds() / 3600
print("\nTrades laenger als 7 Stunden:"); print(T[T.dauer_h > 7][["ein", "aus", "art", "grund", "lots", "pkt", "usd", "dauer_h"]].to_string())
print("\nAusstiegsgruende:", T.grund.value_counts().to_dict(), "| Arten:", T.art.value_counts().to_dict())
