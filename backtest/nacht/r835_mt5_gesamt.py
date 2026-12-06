# r835 (Auswertung, keine Auswahl): 4 MT5-Tests des Nutzers (Vantage, EUR, 2021-01-01..2026-11-27, Zinseszins) -> gemeinsam auf 100K normiert
# + FTMO-Swing-100K-Simulation (flotte r797: Phase 1 10 %, Phase 2 5 %, Auszahlung alle 14 Tage ab 2.000 $, 5.000 $ Puffer, 80 %, Gebuehr 540 $).
# Normierung: jeder Deal x 100.000 / Kontostand davor (das Konto waechst im Test, bei FTMO bleibt es durch Auszahlungen bei ~100K).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r835_mt5_gesamt.py
import glob, openpyxl, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from r797_ftmo_flotte import flotte
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def deals(f):
    rows = [list(r) for r in openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)]
    k = [i for i, r in enumerate(rows) if r[0] == "Trades"][0]
    T = pd.DataFrame([r[:13] for r in rows[k + 2:] if r[2] and r[2] != "balance" and r[4] in ("in", "out", "in/out")],
                     columns=["zeit", "nr", "sym", "typ", "ri", "vol", "px", "auftrag", "komm", "swap", "gew", "konto", "kom"])
    T["zeit"] = pd.to_datetime(T.zeit, format="%Y.%m.%d %H:%M:%S")
    for c in ("komm", "swap", "gew", "konto"): T[c] = pd.to_numeric(T[c].astype(str).str.replace(" ", ""), errors="coerce").fillna(0.0)
    T["net"] = T.gew + T.komm + T.swap; vor = T.konto.shift(1).fillna(T.konto.iloc[0] - T.net.iloc[0])
    T["norm"] = T.net * 100000.0 / vor
    return T
B = {}
for f in sorted(glob.glob("../mt5_berichte/2026-12-06_FTMO_*_2021_-_heute_*.xlsx")):
    nm = f.split("FTMO_")[1].split("_2021")[0]; B[nm] = deals(f)
q("r835 - MT5-Tests des Nutzers (Vantage, EUR-Konto, 2021-01-01 bis 2026-11-27), normiert auf 100K ohne Zinseszins")
q(f"  {'Bot':12s} {'Trades':>6s} {'PF MT5':>7s} {'PF norm':>7s} {'Netto MT5 (Zinseszins)':>23s} {'je 100K/Monat':>14s} {'Rueckg. norm':>12s} {'Treffer':>7s} {'Komm.+Swap':>10s}")
MON = (pd.Timestamp("2026-11-27") - pd.Timestamp("2021-01-01")).days / 30.44
tag = {}
for nm, T in B.items():
    o = T[T.ri != "in"]; cs = T.norm.cumsum(); tag[nm] = T.groupby((T.zeit - pd.Timedelta(hours=1)).dt.normalize()).norm.sum()   # FTMO-Tag beginnt 01:00 Serverzeit
    q(f"  {nm:12s} {len(o):6d} {pf(o.net):7.2f} {pf(o.norm):7.2f} {T.net.sum():+23,.0f} {T.norm.sum() / MON:+14,.0f} {(cs.cummax() - cs).max():12,.0f} {(o.net > 0).mean():7.0%} {(T.komm + T.swap).sum():+10,.0f}")
alle = pd.concat([T[T.ri != "in"].norm for T in B.values()]); ein_k = sum(T[T.ri == "in"].norm.sum() for T in B.values())
D = pd.DataFrame(tag).fillna(0.0); idx = pd.date_range(D.index.min(), D.index.max(), freq="D"); D = D.reindex(idx).fillna(0.0)
D = D[(D.index.weekday < 5) | (D.abs().sum(1) > 0)]; y = D.sum(1)
M = y.groupby(y.index.to_period("M")).sum(); cs = y.cumsum()
q(f"\nGESAMT (alle 4 zusammen, je 100K, ohne Zinseszins):")
q(f"  Trades {len(alle)} | PF gesamt {pf(alle):.2f} (Einstiegs-Kommission {ein_k:+,.0f}) | Netto {y.sum():+,.0f} in {MON:.0f} Monaten = {M.mean():+,.0f} je Monat")
q(f"  Monate im Plus {(M > 0).mean():.0%} ({(M > 0).sum()}/{len(M)}) | bester Monat {M.max():+,.0f} | schlechtester Monat {M.min():+,.0f} ({M.idxmin()})")
q(f"  groesster Rueckgang (geschlossene Trades) {(cs.cummax() - cs).max():,.0f} | schlimmster Tag {y.min():+,.0f} ({y.idxmin().date()}) | Tage < -4.500: {(y <= -4500).sum()}")
for j, s in M.groupby(M.index.year): q(f"    {j}: {s.sum():+8,.0f} | Monate im Plus {(s > 0).sum()}/{len(s)}")
q(f"  Korrelation der Tage:\n    " + D.corr().round(2).to_string().replace("\n", "\n    "))
# FTMO-Simulation: 1 Konto je Start, Start jeden Monat 2021-01 bis 2024-11, je 24 Monate
dt = y.index; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
q(f"\nFTMO SWING 100K (je Start 1 Konto, bei Verlust neu kaufen; {len(STARTS)} Starts je 24 Monate; Auszahlung alle 14 Tage ab 2.000 $ ueber 5.000 $ Puffer, 80 %):")
R = []
for i0 in STARTS:
    i1 = int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))); ev = []
    r = flotte(y.values, dt, i0, min(i1, len(dt)), 2000, 1, log=ev, puffer=5000)
    t = lambda w: next((d for d, _, ww, _ in ev if ww.startswith(w)), None)
    p1, p2, a1 = t("Phase 1"), t("Phase 2"), t("Auszahlung"); az = [b for _, _, w, b in ev if w.startswith("Auszahlung")]
    R.append(dict(start=dt[i0], p1=(p1 - dt[i0]).days if p1 else np.nan, p2=(p2 - dt[i0]).days if p2 else np.nan, a1=(a1 - dt[i0]).days if a1 else np.nan,
                  n_az=len(az), az_mittel=np.mean(az) if az else 0, netto=r["netto"] + r["offen"], verl=r["verl"], aus=r["aus"]))
R = pd.DataFrame(R); vollst = R[R.start <= pd.Timestamp("2024-11-27") - pd.DateOffset(months=24) + pd.DateOffset(months=24)]
q(f"  Phase 1 (+10 %) bestanden nach: Median {R.p1.median():.0f} Tage (schnellster {R.p1.min():.0f}, langsamster {R.p1.max():.0f})")
q(f"  Phase 2 (+5 %)  bestanden nach: Median {R.p2.median():.0f} Tage ab Start")
q(f"  ERSTE AUSZAHLUNG nach:          Median {R.a1.median():.0f} Tage ab Kauf = {R.a1.median() / 30.44:.1f} Monate (schnellster {R.a1.min():.0f}, langsamster {R.a1.max():.0f} Tage)")
q(f"  Auszahlungen je 24 Monate: Median {R.n_az.median():.0f} | mittlere Auszahlung {R.az_mittel[R.az_mittel > 0].mean():,.0f} $")
q(f"  Netto nach Gebuehren je 24 M: Median {R.netto.median():+,.0f} $ = {R.netto.median() / 24:+,.0f} $/Monat im Schnitt | schlechtester Start {R.netto.min():+,.0f} | bester {R.netto.max():+,.0f}")
q(f"  Konto verloren: {R.verl.mean():.2f}x je 24 M ({(R.verl > 0).mean():.0%} der Starts mind. 1x)")
nach = y[y.index >= dt[STARTS[0]]]; mf = M[M.index >= pd.Period("2021-01", "M")]
q(f"  Ab funded (ohne Pruefungszeit): Monatsgewinn im Schnitt {M.mean():+,.0f} -> 80 % = {0.8 * M.mean():+,.0f} $ Auszahlung je Monat im Schnitt")
for _, r in R.iterrows(): q(f"    Start {r.start.date()}: Phase1 {r.p1:4.0f} T | Phase2 {r.p2:4.0f} T | 1. Auszahlung {r.a1:4.0f} T | {r.n_az:2.0f} Auszahlungen | netto {r.netto:+8,.0f} | verloren {r.verl:.0f}")
q("\n  Variante Puffer (bleibt nach jeder Auszahlung im Konto):")
for pu in (0, 2500, 5000):
    a1, nz, ne, vl = [], [], [], []
    for i0 in STARTS:
        i1 = min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)); ev = []
        r = flotte(y.values, dt, i0, i1, 2000, 1, log=ev, puffer=pu); d1 = next((d for d, _, w, _ in ev if w.startswith("Auszahlung")), None)
        a1.append((d1 - dt[i0]).days if d1 else np.nan); nz.append(sum(w.startswith("Auszahlung") for _, _, w, _ in ev)); ne.append(r["netto"] + r["offen"]); vl.append(r["verl"])
    q(f"    Puffer {pu:5,d} $: 1. Auszahlung Median {np.nanmedian(a1):.0f} Tage | Auszahlungen/24 M {np.median(nz):.0f} | netto 24 M Median {np.median(ne):+,.0f} | schlechtester {min(ne):+,.0f} | verloren {np.mean(vl):.2f}x")
open("r835_log.txt", "w").write("\n".join(LOG) + "\n")
