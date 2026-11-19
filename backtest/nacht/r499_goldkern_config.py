# Runde 499: Exakt die Bot-Einstellung Gold-Kern (3 Familien, je 2R, M15) aus den r493-Tick-Trades: Lernteil / Testteil (ab 28.07.2026), mit Tagesstopp -2R.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
T = pd.read_parquet("daten/hf/r493_trades_XAU.parquet")
V = ["ICT|15|MSS|Asien|T1|2R", "IND|15|AsienRange|NY|T1|A1|2R", "IND|15|Vortag|LondonOpen|T0|A1|2R"]
D = T[T["var"].isin(V)].copy(); D["zeit"] = pd.to_datetime(D.t, unit="s"); D = D.sort_values("t")
D["tag"] = (D.zeit.dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
keep = []; tr = {}
for i, r in D.iterrows():
    if tr.get(r.tag, 0) <= -2: continue
    keep.append(i); tr[r.tag] = tr.get(r.tag, 0) + r.R
D = D.loc[keep]; pf = lambda r: r[r > 0].sum() / -r[r < 0].sum()
for nm, X in (("ganzes Jahr", D), ("Lernteil", D[D.zeit < "2026-07-28"]), ("Testteil", D[D.zeit >= "2026-07-28"])):
    w = X.set_index("zeit").R.resample("W").sum(); eq = X.R.cumsum()
    print(f"{nm}: {len(X)} Trades ({len(X) / max(1, len(w)):.1f}/Woche), PF {pf(X.R):.2f}, {X.R.sum():+.1f} R, Wochen im Plus {(w > 0).mean():.0%}, max. Rueckgang {(eq.cummax() - eq).max():.1f} R")
    print("   je Familie: " + " | ".join(f"{v.split('|')[2]} {len(g)} Tr PF {pf(g.R):.2f}" for v, g in X.groupby('var')))
X = D[D.zeit >= "2026-07-28"]
for risiko in (150, 250):
    k = np.maximum(1, np.floor(risiko / (X.risiko * 10.0))); d = X.assign(pnl=X.R * X.risiko * 10.0 * k)
    tage = [(t, list(g.pnl)) for t, g in d.groupby("tag", sort=True)]
    res = pd.DataFrame([simuliere(tage, s, max_tage=len(tage)) for s in range(0, max(1, len(tage) - 15), 2)])
    print(f"MFFU (MGC) Testteil Risiko {risiko} $: mind. 1 Auszahlung {(res.Auszahlungen > 0).mean():.0%}, Netto Median {res.netto.median():,.0f} $")
