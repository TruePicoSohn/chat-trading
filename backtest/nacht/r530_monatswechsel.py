# Runde 530: Monatswechsel-Effekt als Regel (Vantage-tauglich, haelt ueber Nacht): Kauf zum Schluss (16:50 NY) des letzten Handelstags, Verkauf zum Schluss
# des k-ten Handelstags des neuen Monats (k = 1/2/3/4). Gold 2013-26, NAS100 2017-26, S&P 2018-26 aus Ticks. Kosten: Spread (Gold 0,35 $, NQ 2 Pkt, SPX 0,8 Pkt)
# + Finanzierung 4 %/Jahr. Kontrolle: gleich lange Halte-Fenster zu Zufallszeitpunkten (2.000x) -> Rang.
import numpy as np, pandas as pd
M = {"Gold": ([f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)], 0.35), "NAS100": ([f"NQH{j}" for j in range(17, 27)], 2.0),
     "SP500": ([f"SPH{j}" for j in range(18, 27)], 0.8), "Silber": ([f"XAGH{j}" for j in (13, 14, 15, 21, 22, 23, 24, 25)], 0.03),
     "Gold2009-12": ([f"XAUH{j:02d}" for j in (9, 10, 11, 12)], 0.35), "GoldBinance26": (["XAU"], 0.35),
     "XAUEUR": ([f"XEUH{j}" for j in range(13, 19)], 0.35), "Gold2013-18": ([f"XAUH{j}" for j in range(13, 19)], 0.35), "EURUSD": (["EURH23", "EURH24", "EURH25"], 0.0001),
     "Gold2023-25": (["XAUH23", "XAUH24", "XAUH25"], 0.35)}
import os
if os.environ.get("NUR"): M = {k: v for k, v in M.items() if k == os.environ["NUR"]}
rng = np.random.default_rng(530)
for name, (qs, spread) in M.items():
    teile = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        tag = (ny + pd.Timedelta(hours=7)).strftime("%Y-%m-%d"); teile.append(pd.Series(k.c.to_numpy(), index=tag).groupby(level=0).last())
    C = pd.concat(teile); C = C[~C.index.duplicated(keep="last")].sort_index(); C.index = pd.to_datetime(C.index); C = C[C.index.dayofweek < 5]
    per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])     # erster Handelstag je Monat
    for kk in (1, 2, 3, 4):
        ein = erst[1:] - 1; aus = ein + kk; ok = aus < len(C); ein, aus = ein[ok], aus[ok]
        r = (C.iloc[aus].to_numpy() - C.iloc[ein].to_numpy() - spread) / C.iloc[ein].to_numpy() - 0.04 / 365 * (C.index[aus] - C.index[ein]).days.to_numpy()
        jahre = C.index[ein].year; j = pd.Series(r).groupby(jahre).apply(lambda x: (1 + x).prod() - 1)
        zs = []
        for _ in range(2000):
            e2 = rng.integers(0, len(C) - kk, len(ein)); r2 = (C.iloc[e2 + kk].to_numpy() - C.iloc[e2].to_numpy() - spread) / C.iloc[e2].to_numpy() - 0.04 / 365 * (kk * 1.4)
            zs.append(np.mean(r2))
        print(f"{name} Monatswechsel bis Tag {kk}: {len(r)} Trades, Schnitt {np.mean(r) * 100:+.3f} %/Trade, Trefferquote {np.mean(r > 0):.0%}, Jahre plus {(j > 0).sum()}/{len(j)}, "
              f"gesamt {(1 + r).prod() - 1:+.0%} | Rang gegen Zufallsfenster {np.mean(np.array(zs) < np.mean(r)):.0%}", flush=True)
