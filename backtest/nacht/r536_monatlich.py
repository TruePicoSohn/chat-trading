# Runde 536: "Jeden Monat eine Auszahlung?" - je 12-Monats-Fenster: in wie vielen Monaten kommt Geld (MFFU-Auszahlung bzw. Vantage-Entnahme)?
# MFFU Builder 50K (Regeln r486): Sitzungsplan (CFD-Ticks 2017-26 und nur 2021-26), Baustein P x4/x8. Vantage: Gold-Monatswechsel (k=1/3) und Haupt Gold H1
# (14 Jahre, Bot-Trades), Entnahme = Monatsgewinn, wenn das Konto ueber dem Startwert liegt.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
src = open("nacht/r486_mffu_builder.py").read().split("def auswerten")[0]
src = src.replace('return {"Auszahlungen": len(auszahl),', 'return {"liste": [d for d, _ in auszahl], "Auszahlungen": len(auszahl),')
exec(src)
def mffu_monate(tage, name, schritt=10):
    erg = []
    for s in range(0, max(1, len(tage) - 252), schritt):
        r = simuliere(tage, s, max_tage=252); start = pd.Timestamp(tage[s][0])
        m = {(d.year, d.month) for d in r["liste"]}; erg.append((len(m), r["netto"], r["Evals"]))
    E = np.array(erg)
    print(f"MFFU {name}: {len(E)} Startzeitpunkte | Monate mit Auszahlung je 12 Monate: Median {np.median(E[:, 0]):.0f}, Mittel {E[:, 0].mean():.1f}, "
          f">= 6 Monate: {(E[:, 0] >= 6).mean():.0%}, alle 12: {(E[:, 0] >= 12).mean():.0%}, keiner: {(E[:, 0] == 0).mean():.0%} | netto Median {np.median(E[:, 1]):,.0f} $ | Evals Median {np.median(E[:, 2]):.0f}")
GR = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N": 3, "I": 1}
T = pd.concat([pd.read_csv(f) for f in ("nacht/r515_trades_2017_2020.csv", "nacht/r515_trades.csv", "nacht/r515_trades_2026.csv")]); T["u"] = T.usd * T.baustein.map(GR)
for name, D in (("Sitzungsplan 2017-2026", T), ("Sitzungsplan nur 2021-2026", T[T.datum >= "2021"])):
    for f in (1, 2):
        mffu_monate([(d, list(g.sort_values("minute").u * f)) for d, g in D.groupby("datum", sort=True)], f"{name} x{f}")
P = pd.read_csv("nacht/r521_p_basis_trades.csv")
for f in (4, 8): mffu_monate([(d, list(g.sort_values("minute").usd * f)) for d, g in P.groupby("datum", sort=True)], f"Baustein P x{f} MNQ (2017-26)")
# Vantage: monatliche Entnahme
def vantage(reihe_usd_monat, kap0, name):
    kap = kap0; mon = []
    for m, v in reihe_usd_monat.items():
        kap += v; ent = max(0.0, kap - kap0); kap -= ent; mon.append(ent)
    s = pd.Series(mon, index=reihe_usd_monat.index); fen = [(s.iloc[i:i + 12] > 0).sum() for i in range(0, len(s) - 11)]
    print(f"Vantage {name}: Monate mit Entnahme je 12: Median {np.median(fen):.0f} (min {min(fen)}, max {max(fen)}) | Entnahme Schnitt {s.mean():,.0f} $/Monat, "
          f"in Entnahme-Monaten Median {s[s > 0].median():,.0f} $ | Konto-Tiefstand {kap0 + min(0, (reihe_usd_monat.cumsum() - reihe_usd_monat.cumsum().cummax()).min()):,.0f} $ (Start {kap0:,.0f})")
teile = []
for q in [f"XAUH{j:02d}" for j in range(9, 27)]:
    k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    teile.append(pd.Series(k.c.to_numpy(), index=(ny + pd.Timedelta(hours=7)).strftime("%Y-%m-%d")).groupby(level=0).last())
C = pd.concat(teile); C = C[~C.index.duplicated(keep="last")].sort_index(); C.index = pd.to_datetime(C.index); C = C[C.index.day_of_week < 5]
per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])[1:]
for kk, oz, kap0 in ((1, 1, 325), (3, 1, 325), (3, 10, 32500)):
    e, a = erst - 1, erst - 1 + kk; ok = a < len(C); e, a = e[ok], a[ok]
    usd = (C.iloc[a].to_numpy() - C.iloc[e].to_numpy() - 0.35 - 0.04 / 365 * (C.index[a] - C.index[e]).days.to_numpy() * C.iloc[e].to_numpy()) * oz
    vantage(pd.Series(usd, index=C.index[a].to_period("M")).groupby(level=0).sum(), kap0, f"Gold-Monatswechsel k={kk}, {oz / 100:.2f} Lot, Start {kap0:,} $")
H = pd.read_csv("nacht/r518_haupt_gold_h1_14jahre.csv"); H["m"] = pd.to_datetime(H.t_aus, unit="ms").dt.to_period("M")
for kap0 in (3250, 10800):
    risiko = 0.01 * kap0; reihe = (H.R * risiko).groupby(H.m).sum(); alle = pd.period_range(reihe.index.min(), reihe.index.max(), freq="M")
    vantage(reihe.reindex(alle, fill_value=0.0), kap0, f"Haupt Gold H1 (1 % Risiko), Start {kap0:,} $")
