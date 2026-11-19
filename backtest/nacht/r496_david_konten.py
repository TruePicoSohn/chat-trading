# Runde 496: David-V2 (Nutzer-Bot, Signale unveraendert, r468 auf Ticks: Gold H4 + EUR H1) im Vantage-300-EUR-Konto.
# MFFU Builder entfaellt: der Bot haelt ueber Nacht (verboten bei MFFU). Vantage: 0,01 Lot Gold = 1 oz, 0,01 Lot EURUSD = 1.000 EUR (0,10 $/Pip);
# Lots = max(0,01, abgerundet(Risiko% x Kapital / Stop-$)); Trades mit Risiko bei 0,01 Lot > Grenze werden ausgelassen; Entnahme 50 % Wochengewinn.
import numpy as np, pandas as pd
T = pd.read_csv("nacht/r468_trades_david_XAU-H4+EUR-H1.csv"); T["zeit"] = pd.to_datetime(T.t_ein, unit="ms"); T = T.sort_values("t_ein")
MULT = {"XAU": 1.0, "EUR": 1000.0}; T["risiko_001"] = T.stop * T.asset.map(MULT)
print(T.groupby("asset").risiko_001.describe()[["count", "50%", "min", "max"]].round(2).to_string())
for risiko_pct, grenze in ((0.5, 3), (1.0, 4), (2.0, 5), (1.0, 100)):
    kap = 325.0; entn = []; wo = None; n = 0; tief = kap; spitze = kap; dd = 0
    for r in T.itertuples():
        w = r.zeit.isocalendar()[:2]
        if wo is not None and w != wo and kap > 325: b = (kap - 325) * 0.5; kap -= b; entn.append(b)
        wo = w
        if r.risiko_001 > grenze / 100 * kap: continue
        lots = max(1, np.floor(risiko_pct / 100 * kap / r.risiko_001)); kap += r.R * r.risiko_001 * lots; n += 1
        spitze = max(spitze, kap); dd = max(dd, spitze - kap)
        if kap < 50: break
    print(f"Risiko {risiko_pct} %, Grenze {grenze} %: {n} Trades | Endkapital {kap:,.0f} $ | entnommen {sum(entn):,.0f} $ in {sum(1 for x in entn if x >= 1)} Wochen "
          f"(von {T.zeit.dt.isocalendar().week.nunique()}) | max. Rueckgang {dd:,.0f} $")
