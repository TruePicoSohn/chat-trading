# Runde 495: Erklaert eine Stunden-Drift den Gold-Asien-Vorteil? Mittlere Gold-Rendite je NY-Stunde (Ticks, 1-s-Schluss), je Monat,
# und einfache Regel "Long 20:00-24:00 NY nur bei Aufwaertstrend (Kurs > Durchschnitt 20 Tage)" netto nach Kosten 0,35 $.
import numpy as np, pandas as pd
k = pd.read_parquet("daten/hf/XAU_1s.parquet", columns=["c"]); k["zeit"] = pd.to_datetime(k.index, unit="s", utc=True).tz_convert("America/New_York")
k["stunde"] = k.zeit.dt.floor("h"); h = k.groupby("stunde").c.last(); r = h.diff().dropna(); r = r[r.index.to_series().diff().dt.total_seconds().fillna(3600) <= 3600]
df = pd.DataFrame({"r": r, "std": r.index.hour, "monat": r.index.strftime("%Y-%m")})
print("Mittlere Gold-Bewegung je NY-Stunde ($, Stunde = Ende der Stunde):"); print(df.groupby("std").r.agg(["mean", "count"]).round(3).T.to_string())
asien = df[df["std"].isin([21, 22, 23, 0])]; print("\nAsien 20-24 Uhr je Monat (Summe $):"); print(asien.groupby("monat").r.sum().round(1).to_string())
tag = k.groupby(k.zeit.dt.date).c.last(); sma = tag.rolling(20).mean()
zeilen = []
for d, g in k.groupby(k.zeit.dt.date):
    a = g[(g.zeit.dt.hour >= 20)]
    if len(a) < 100: continue
    vortag = pd.Timestamp(d) - pd.Timedelta(days=1); s = sma.loc[:vortag.date()].iloc[-1] if len(sma.loc[:vortag.date()]) else np.nan
    if not np.isfinite(s): continue
    trend = 1 if a.c.iloc[0] > s else -1; zeilen.append({"tag": d, "trend": trend, "r": (a.c.iloc[-1] - a.c.iloc[0]) * trend - 0.35})
z = pd.DataFrame(zeilen); print(f"\nRegel 'Asien 20-24 in Trendrichtung (SMA20 Tage)': {len(z)} Trades, Summe {z.r.sum():+.1f} $/oz, Treffer {(z.r > 0).mean():.0%}, "
      f"PF {z.r[z.r > 0].sum() / -z.r[z.r < 0].sum():.2f}")
