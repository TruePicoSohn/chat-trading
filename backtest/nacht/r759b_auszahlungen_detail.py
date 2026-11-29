# r759b: Detail-Rechnung zu r759 (FTMO 100K, alle 3 Bots aus den MT5-Berichten, Start 2.1.2025, Puffer 10.000 $): jeder Schritt, jede Auszahlung, Monate.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r759_berichte_nas100cash_ftmo.py", encoding="utf-8").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("def ftmo(")], g)
TAGE, tage_all, E = g["TAGE"], g["tage_all"], g["E"]
PUF = 10000.0; ph = 1; bal = 1e5; nt = 0; erst = None; letzte = None; erstattet = False; log = []; ausz = []; tagesbuch = []
for i, d in enumerate(TAGE):
    if not d: continue
    tag = tage_all[i]; st = bal; nt += 1
    for u, rk in d:
        boden = max(90000.0, st - 5000.0)
        if bal - rk < boden or bal + u < boden: log.append((tag, "BRUCH - neue Pruefung")); ph = 1; bal = 1e5; nt = 0; break
        bal += u
    tagesbuch.append(dict(tag=tag.date(), phase={1: "Phase 1", 2: "Phase 2", 3: "FTMO-Konto"}[ph], tagesergebnis=round(bal - st), kontostand=round(bal)))
    if ph == 3 and erst is None: erst = tag; letzte = tag; log.append((tag, f"erster Trade im FTMO-Konto -> Auszahlung ab {(tag + pd.Timedelta(days=14)).date()} moeglich"))
    if ph == 1 and bal >= 110000 and nt >= 4: log.append((tag, f"Phase 1 bestanden (Kontostand {bal:,.0f} $, {nt} Handelstage)")); ph = 2; bal = 1e5; nt = 0
    elif ph == 2 and bal >= 105000 and nt >= 4: log.append((tag, f"Phase 2 bestanden (Kontostand {bal:,.0f} $, {nt} Handelstage) -> FTMO-Konto")); ph = 3; bal = 1e5; nt = 0
    elif ph == 3 and erst is not None and (tag - letzte).days >= 14 and bal > 1e5 + PUF:
        ueber = bal - 1e5 - PUF; anteil = 0.8 * ueber; geb = 590.0 if not erstattet else 0.0; erstattet = True
        ausz.append(dict(datum=tag.date(), kontostand_vorher=round(bal), ueber_110k=round(ueber), dein_anteil_80=round(anteil), gebuehr_zurueck=geb, ausgezahlt=round(anteil + geb)))
        bal = 1e5 + PUF; letzte = tag
A = pd.DataFrame(ausz); A["monat"] = pd.to_datetime(A.datum).dt.to_period("M").astype(str)
M = A.groupby("monat").ausgezahlt.agg(["count", "sum"]).rename(columns={"count": "Auszahlungen", "sum": "Betrag"})
alle = pd.period_range("2025-03", "2026-11", freq="M").astype(str); M = M.reindex(alle, fill_value=0)
print("ABLAUF:"); [print(f"  {t.date()}: {txt}") for t, txt in log]
print(f"\nAUSZAHLUNGEN ({len(A)}):"); print(A.drop(columns="monat").to_string(index=False))
print("\nJE MONAT:"); print(M.to_string())
mon = (tage_all[-1] - tage_all[0]).days / 30.44
print(f"\nSUMME: {A.ausgezahlt.sum():,.0f} $ ausgezahlt (davon 590 $ Gebuehr zurueck), Gebuehr bezahlt 590 $ -> netto {A.ausgezahlt.sum() - 590:,.0f} $")
print(f"Schnitt: {(A.ausgezahlt.sum() - 590) / mon:,.0f} $/Monat ueber {mon:.1f} Monate ab Start; {A.ausgezahlt.sum() / M.shape[0]:,.0f} $/Monat ab der ersten Auszahlung (Maerz 2025)")
print(f"Monate ohne Auszahlung: {int((M.Betrag == 0).sum())} von {len(M)}; Median-Monat {M.Betrag.median():,.0f} $; im FTMO-Konto stehen am Ende {bal:,.0f} $ (nicht ausgezahlter Puffer)")
with pd.ExcelWriter("berichte/FTMO_100K_Auszahlungen_3Bots_2025_2026.xlsx") as w:
    pd.DataFrame([(t.date(), txt) for t, txt in log], columns=["Datum", "Ereignis"]).to_excel(w, "Ablauf", index=False)
    A.drop(columns="monat").to_excel(w, "Auszahlungen", index=False); M.to_excel(w, "Je Monat")
    pd.DataFrame(tagesbuch).to_excel(w, "Tagesbuch", index=False)
    pd.DataFrame({"Annahme": ["Trades: deine 3 MT5-Berichte (NAS100 Cash, XAUUSD, BTCUSD), 01/2025-11/2026, jeder Trade als Vielfaches seines Risikos (aus Preisen)",
                              "Groesse FTMO-Plan: Nasdaq 1.250 $ je Trade, Gold 625 $ je Teil (ALT/NEU), BTC 625 $ (Teil 1 bis Stop, Teil 2 gleiche Lots)",
                              "FTMO 2-Step 100K: Phase 1 +10 %, Phase 2 +5 %, je mind. 4 Handelstage, Tagesverlust 5 %, Gesamtverlust 10 % fest",
                              "Auszahlung ab Tag 14 nach erstem Trade, dann alle 14 Tage; nur Betrag ueber 110.000 $ (10.000 $ Puffer), 80 % Anteil",
                              "Pruefungsgebuehr 590 $ (Annahme), mit der ersten Auszahlung erstattet; ohne Swap/Spread-Unterschiede FTMO vs. Vantage"]}).to_excel(w, "Annahmen", index=False)
print("Excel: berichte/FTMO_100K_Auszahlungen_3Bots_2025_2026.xlsx")
