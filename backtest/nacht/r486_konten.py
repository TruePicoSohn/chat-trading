# Runde 486/487: Portfolio-Trades (r485, echte Ticks, ~12/2025-11/2026) in zwei Konten:
# A) MFFU Builder 50K (Regeln r486_mffu_builder.simuliere): Micro-Futures MGC (10 oz) / SIL (1.000 oz), Kontrakte = abgerundet(Risiko$ / Stop-$),
#    mind. 1 nur wenn 1 Kontrakt <= 1,5 x Risiko$, max. 40 Micros; Start jede Woche, Laufzeit bis Datenende.
# B) Vantage live 300 EUR (~325 $): XAUUSD 0,01 Lot = 1 oz, XAGUSD 0,01 Lot = 50 oz; Lots = abgerundet(Risiko% x Kapital / Stop-$), mind. 0,01
#    (dann hoeheres Risiko); jeden Freitag Entnahme eines Teils des Gewinns ueber 325 $; Ruin wenn Kapital < 50 $.
# Vorbehalt: Kandidaten wurden auf denselben Daten ausgewaehlt (optimistisch), nur ~1 Jahr, Gold-Aufwaertstrend.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
T = pd.read_csv("nacht/r485_portfolio_trades.csv"); T["zeit"] = pd.to_datetime(T.t_ein, unit="s")
T["tag"] = (T.zeit.dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
MULT_F = {"XAU": 10.0, "XAG": 1000.0}; MULT_V = {"XAU": 1.0, "XAG": 50.0}   # $ je 1 Preis-Einheit: Micro-Future bzw. 0,01 CFD-Lot

print("=== A) MFFU Builder 50K ===")
for risiko in (150, 250, 400):
    stop_d = T.risiko_preis * T.asset.map(MULT_F); k = np.floor(risiko / stop_d)
    k = np.where((k == 0) & (stop_d <= 1.5 * risiko), 1, k); k = np.minimum(k, 40)
    pnl = T.R * stop_d * k; d = T.assign(pnl=pnl)[k > 0]
    tage = [(t, list(g.pnl)) for t, g in d.groupby("tag", sort=True)]
    res = pd.DataFrame([simuliere(tage, s, max_tage=len(tage)) for s in range(0, max(1, len(tage) - 60), 5)])
    print(f"Risiko {risiko} $/Trade (Kontrakte Median {np.median(k[k > 0]):.0f}): Starts {len(res)} | Evals Median {res.Evals.median():.0f} | "
          f"Auszahlungen Median {res.Auszahlungen.median():.0f} | Wochen mit Auszahlung {res['Wochen_mit_Auszahlung_%'].median():.0f} % | "
          f"erste Auszahlung nach {res.erste_Auszahlung_Tag.median():.0f} Tagen | Netto/Monat Median {res.Netto_je_Monat.median():,.0f} $ "
          f"(25 % {res.Netto_je_Monat.quantile(0.25):,.0f} $)", flush=True)

print("\n=== B) Vantage 300 EUR (~325 $) ===")
def vantage(risiko_pct, entnahme_anteil, start=325.0):
    kap = start; entn = []; ruin = False; T2 = T.sort_values("t_ein"); woche_alt = None; lots_log = []
    for r in T2.itertuples():
        w = r.zeit.isocalendar()[:2]
        if woche_alt is not None and w != woche_alt and kap > start:
            betrag = (kap - start) * entnahme_anteil; kap -= betrag; entn.append(betrag)
        woche_alt = w
        stop_d = r.risiko_preis * MULT_V[r.asset]; lots = max(1, np.floor(risiko_pct / 100 * kap / stop_d)); lots_log.append(lots * stop_d / kap * 100)
        kap += r.R * stop_d * lots
        if kap < 50: ruin = True; break
    return {"Risiko_%": risiko_pct, "Entnahme": entnahme_anteil, "Ruin": ruin, "Endkapital_$": round(kap), "entnommen_$": round(sum(entn)),
            "Wochen_mit_Entnahme": sum(1 for x in entn if x >= 1), "Wochen_gesamt": T.zeit.dt.isocalendar().week.nunique(),
            "Ø_Entnahme_$": round(np.mean(entn), 1) if entn else 0, "echtes_Risiko_Median_%": round(float(np.median(lots_log)), 1)}
print(pd.DataFrame([vantage(rp, ea) for rp in (1, 2, 3, 5) for ea in (0.5, 1.0)]).to_string(index=False))
