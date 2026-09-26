# Runde 145: Wie genau ist ein Volumenprofil (POC/VAH/VAL) aus 1m-Kerzen gegenueber dem echten Profil aus MNQ-Ticks?
# Je Tag Profil 09:15-12:00 NY aus echten Trades (Tick-genau, 0,25-Zeilen) vs. aus 1m-Kerzen, die aus denselben Trades gebaut sind:
# (a) Volumen auf Typical Price (h+l+c)/3 - so wie in r138, (b) Volumen gleichmaessig ueber Hoch-Tief verteilt (wie TradingView-VP aus kleineren Kerzen).
# Zusaetzlich 2-Tages- und 5-Tages-Profile (naeher am Wochenprofil). Abweichung in Punkten und in Prozent der Profil-Spanne.
import glob, numpy as np, pandas as pd
T = 0.25
def va(h, lo):
    p = int(np.argmax(h)); a = b = p; s = h[p]; g = h.sum()
    while s < 0.7 * g and (a > 0 or b < len(h) - 1):
        x = h[a - 1] if a > 0 else -1; y = h[b + 1] if b < len(h) - 1 else -1
        if x >= y: a -= 1; s += x
        else: b += 1; s += y
    return lo + p * T, lo + b * T, lo + a * T
def profile(tr):
    lo = tr.price.min(); n = int(round((tr.price.max() - lo) / T)) + 1
    ht = np.bincount(np.round((tr.price.to_numpy() - lo) / T).astype(int), weights=tr["size"].to_numpy(float), minlength=n)
    m = tr.groupby(tr.t // 60000).agg(h=("price", "max"), l=("price", "min"), c=("price", "last"), v=("size", "sum"))
    ha = np.zeros(n); hb = np.zeros(n)
    tp = ((m.h + m.l + m.c) / 3 / T).round() * T
    np.add.at(ha, np.round((tp.to_numpy() - lo) / T).astype(int), m.v.to_numpy(float))
    for h, l, v in zip(m.h.to_numpy(), m.l.to_numpy(), m.v.to_numpy(float)):
        i, j = int(round((l - lo) / T)), int(round((h - lo) / T)); hb[i:j + 1] += v / (j - i + 1)
    return (tr.price.max() - lo), va(ht, lo), va(ha, lo), va(hb, lo)
F = sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")); tage = []
for f in F:
    d = pd.read_parquet(f, columns=["t", "price", "size"])
    ny = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); mm = ny.dt.hour * 60 + ny.dt.minute
    x = d[(mm >= 555) & (mm < 720)]
    if len(x) > 1000: tage.append(x)
for fenster in (1, 2, 5):
    R = []
    for k in range(0, len(tage) - fenster + 1, fenster):
        sp, E, A, B = profile(pd.concat(tage[k:k + fenster]))
        R.append([sp] + [abs(A[i] - E[i]) for i in range(3)] + [abs(B[i] - E[i]) for i in range(3)])
    R = np.array(R); print(f"\n== Profil ueber {fenster} Tag(e) 09:15-12:00, {len(R)} Profile, Spanne Median {np.median(R[:, 0]):.0f} Pkt")
    for nm, o in (("Typical Price (r138)", 1), ("gleichm. Hoch-Tief (TV-Art)", 4)):
        for i, lv in enumerate(("POC", "VAH", "VAL")):
            x = R[:, o + i]; print(f"  {nm:28s} {lv}: Abw. Median {np.median(x):5.2f} Pkt | 80%-Wert {np.percentile(x, 80):5.2f} | <=2 Pkt {np.mean(x <= 2):4.0%} | >10 Pkt {np.mean(x > 10):4.0%} | Median in % Spanne {np.median(x / R[:, 0]):.1%}")
