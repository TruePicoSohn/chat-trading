# Runde 489: EHRLICHER Test: Kandidaten NUR nach dem Lernteil gewaehlt (PF_L aus r481/r483, n >= 30), je Familie (Einstieg x Killzone) die beste,
# Gold + Silber, hoechstens 10. Bewertung NUR im Testteil ab 2026-07-28 (unberuehrt fuer die Auswahl): Portfolio-PF, Wochen im Plus,
# MFFU Builder und Vantage 300 EUR. Echte Ticks (1-s-Ausfuehrung).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r485_portfolio import trades
from r486_mffu_builder import simuliere
TEST_AB = pd.Timestamp("2026-07-28")
kand = []
for a in ("XAU", "XAG"):
    for q, art in (("r481", "ict"), ("r483", "ind")):
        d = pd.read_csv(f"nacht/{q}_{a}.csv"); d = d[(d.n >= 30) & (d.PF_L >= 1.5)].copy(); d["art"] = art; d["asset"] = a; kand.append(d)
K = pd.concat(kand, ignore_index=True).sort_values("PF_L", ascending=False)
K["familie"] = K.asset + "|" + K.einstieg + "|" + K.get("killzone", pd.Series(index=K.index, dtype=object)).fillna(K.get("kz"))
K = K.drop_duplicates("familie").head(10)
print("Gewaehlt (nur Lernteil):"); print(K[["asset", "art", "einstieg", "killzone", "kz", "trend", "adx", "tf", "rr", "PF_L"]].to_string(index=False))
alle = []
for a in ("XAU", "XAG"):
    sub = K[K.asset == a]
    if sub.empty: continue
    s0, c1, hi, lo, *_ = raster(a)
    for r in sub.itertuples():
        if r.art == "ict": P = dict(art=r.einstieg, kz=r.killzone, trend=bool(r.trend), tf=int(r.tf), rr=float(r.rr))
        else: P = dict(name=r.einstieg, kz=r.kz, trend=bool(r.trend), adx=bool(r.adx), tf=int(r.tf), rr=float(r.rr))
        t = trades(a, r.art, P, s0, c1, hi, lo); t["strategie"] = f"{a} {r.einstieg} {P['kz']} T{int(P['trend'])} {P['rr']:.0f}R"; t["asset"] = a; alle.append(t)
    del c1, hi, lo
T = pd.concat(alle).sort_values("t_ein").reset_index(drop=True); T["zeit"] = pd.to_datetime(T.t_ein, unit="s")
T.to_csv("nacht/r489_trades.csv", index=False)
L, X = T[T.zeit < TEST_AB], T[T.zeit >= TEST_AB]
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
for nm, D in (("LERNTEIL (zur Auswahl benutzt)", L), ("TESTTEIL (unberuehrt)", X)):
    w = D.set_index("zeit").R.resample("W").sum(); eq = D.R.cumsum()
    print(f"\n{nm}: {len(D)} Trades ({len(D) / max(1, len(w)):.1f}/Woche), PF {pf(D.R):.2f}, {D.R.sum():+.1f} R, Wochen im Plus {(w > 0).mean():.0%} ({(w > 0).sum()}/{len(w)}), "
          f"max. Rueckgang {(eq.cummax() - eq).max():.1f} R")
    print(D.groupby("strategie").R.agg(n="size", R="sum", PF=lambda r: pf(r)).round(2).to_string())
# Konten NUR im Testteil
X = X.copy(); X["tag"] = (X.zeit.dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
MULT_F = {"XAU": 10.0, "XAG": 1000.0}; MULT_V = {"XAU": 1.0, "XAG": 50.0}
print("\nMFFU Builder 50K im Testteil:")
for risiko in (150, 250, 400):
    sd = X.risiko_preis * X.asset.map(MULT_F); k = np.floor(risiko / sd); k = np.where((k == 0) & (sd <= 1.5 * risiko), 1, k); k = np.minimum(k, 40)
    d = X.assign(pnl=X.R * sd * k)[k > 0]; tage = [(t, list(g.pnl)) for t, g in d.groupby("tag", sort=True)]
    res = pd.DataFrame([simuliere(tage, s, max_tage=len(tage)) for s in range(0, max(1, len(tage) - 20), 3)])
    print(f"  Risiko {risiko} $: Starts {len(res)} | Prüfung bestanden+Auszahlung in {(res.Auszahlungen > 0).mean():.0%} | Auszahlungen Median {res.Auszahlungen.median():.0f} | "
          f"Evals Median {res.Evals.median():.0f} | Netto/Monat Median {res.Netto_je_Monat.median():,.0f} $ (25 % {res.Netto_je_Monat.quantile(0.25):,.0f} $)")
print("\nVantage 300 EUR im Testteil (Mindestlot 0,01, Entnahme 50 % des Gewinns jeden Freitag):")
for rp in (2, 5):
    kap = 325.0; entn = []; wo = None; ruin = False
    for r in X.itertuples():
        w = r.zeit.isocalendar()[:2]
        if wo is not None and w != wo and kap > 325: b = (kap - 325) * 0.5; kap -= b; entn.append(b)
        wo = w; sd = r.risiko_preis * MULT_V[r.asset]; lots = max(1, np.floor(rp / 100 * kap / sd)); kap += r.R * sd * lots
        if kap < 50: ruin = True; break
    print(f"  Risiko {rp} %: Ruin {ruin} | Endkapital {kap:,.0f} $ | entnommen {sum(entn):,.0f} $ in {sum(1 for x in entn if x >= 1)} von {X.zeit.dt.isocalendar().week.nunique()} Wochen")
