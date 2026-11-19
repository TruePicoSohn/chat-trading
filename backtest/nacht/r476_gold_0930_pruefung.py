# Runde 476: Pruefung Kandidat r475 "Gold 09:30 NY: Richtung der ersten 60 s, 300 s mitgehen".
# Faire Kontrolle: dieselbe Regel zu JEDER Minute des Handelstages (ausser Pause) -> Rang von 09:30 im Lern- und Testteil.
# Dazu Nachbarschaft (w 30/45/60/90, h 180/240/300/420) und Ausfuehrung auf echten Ticks mit 0,5 s Verzoegerung.
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
K = 0.25; GRENZE = pd.Timestamp("2026-07-01").date()
s0, c, hi, lo, vb, vs, mb, ms, luecke = raster("XAU")
ny = pd.to_datetime(np.arange(len(c)) + s0, unit="s", utc=True).tz_convert("America/New_York")
hm = ny.hour.to_numpy() * 3600 + ny.minute.to_numpy() * 60 + ny.second.to_numpy(); wd = ny.day_of_week.to_numpy()
lern_tag = np.array(ny.date < GRENZE)

def regel(sek, w, h):
    i0 = np.flatnonzero((hm == sek) & (wd < 5)); i0 = i0[i0 + w + h + 2 < len(c)]
    i0 = i0[~luecke[i0 + w] & ~luecke[i0 + w + h + 1] & ~luecke[i0]]
    erst = c[i0 + w] - c[i0 - 1]; ok = np.abs(erst) >= 0.5 * K; i0, erst = i0[ok], erst[ok]
    r = (c[i0 + w + 1 + h] - c[i0 + w + 1]) * np.sign(erst) - K; L = lern_tag[i0]
    return r[L].mean() if L.sum() >= 30 else np.nan, r[~L].mean() if (~L).sum() >= 30 else np.nan, int(L.sum()), int((~L).sum())

rows = [(m,) + regel(m * 60, 60, 300) for m in range(24 * 60) if not (17 * 60 <= m < 18 * 60)]
R = pd.DataFrame(rows, columns=["minute", "netto_L", "netto_T", "n_L", "n_T"]).dropna()
z = R[R.minute == 9 * 60 + 30].iloc[0]
print(f"09:30: netto Lernen {z.netto_L:+.3f} $ | Test {z.netto_T:+.3f} $ (n {z.n_L}/{z.n_T})")
print(f"Rang unter {len(R)} Minuten: Lernen besser als {np.mean(R.netto_L < z.netto_L):.1%}, Test besser als {np.mean(R.netto_T < z.netto_T):.1%}")
print(f"Minuten mit netto > 0 in BEIDEN Teilen: {((R.netto_L > 0) & (R.netto_T > 0)).sum()} von {len(R)}")
print("Beste 10 Minuten nach min(Lernen, Test):"); R["min_LT"] = R[["netto_L", "netto_T"]].min(axis=1)
print(R.sort_values("min_LT", ascending=False).head(10).assign(uhr=lambda x: x.minute.map(lambda m: f"{m // 60:02d}:{m % 60:02d}")).round(3).to_string(index=False))
print("\nNachbarschaft 09:30 (netto Lernen / Test in $):")
for w in (30, 45, 60, 90):
    print(f"  w={w:3d}s: " + " | ".join(f"h={h}: {a:+.2f}/{b:+.2f}" for h in (180, 240, 300, 420) for a, b, *_ in [regel(9 * 3600 + 1800, w, h)]))
