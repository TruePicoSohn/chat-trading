# Runde 535: Gold-Monatswechsel in Geld je 1 Unze (= 0,01 Lot XAUUSD bei Vantage, ~2.000-4.000 $ Nominalwert): je Monat Gewinn/Verlust,
# bester/schlechtester Monat, groesster Rueckgang, 2009-2026 aus Ticks. Kosten 0,35 $ + Finanzierung 4 %/Jahr. Haltedauer k = 1 und 3 Tage.
import numpy as np, pandas as pd
teile = []
for q in [f"XAUH{j:02d}" for j in range(9, 27)]:
    k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    tag = (ny + pd.Timedelta(hours=7)).strftime("%Y-%m-%d"); teile.append(pd.Series(k.c.to_numpy(), index=tag).groupby(level=0).last())
C = pd.concat(teile); C = C[~C.index.duplicated(keep="last")].sort_index(); C.index = pd.to_datetime(C.index); C = C[C.index.day_of_week < 5]
per = C.index.to_period("M"); erst = np.flatnonzero(np.r_[True, per[1:] != per[:-1]])[1:]
for kk in (1, 3):
    e, a = erst - 1, erst - 1 + kk; ok = a < len(C); e, a = e[ok], a[ok]
    pe, pa = C.iloc[e].to_numpy(), C.iloc[a].to_numpy(); tage = (C.index[a] - C.index[e]).days.to_numpy()
    usd = pa - pe - 0.35 - 0.04 / 365 * tage * pe
    eq = np.cumsum(usd); dd = (np.maximum.accumulate(eq) - eq).max(); j = pd.Series(usd).groupby(C.index[e].year).sum()
    print(f"k={kk}: {len(usd)} Monate | je 1 oz (0,01 Lot): Schnitt {usd.mean():+.1f} $/Monat, Median {np.median(usd):+.1f} $, bester {usd.max():+.0f} $, schlechtester {usd.min():+.0f} $, "
          f"gesamt {usd.sum():+.0f} $, max. Rueckgang {dd:.0f} $ | Jahre plus {(j > 0).sum()}/{len(j)} | letzte 3 Jahre Schnitt {usd[-34:].mean():+.1f} $/Monat")
    print("   je Jahr ($ je oz): " + " ".join(f"{y}:{v:+.0f}" for y, v in j.items()))
