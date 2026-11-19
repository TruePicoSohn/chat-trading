# Runde 480: Ab welchen Kosten je Runde wuerde das Orderbuch-Ungleichgewicht (Gold, Imb_1 / Imb_10, staerkste 1-5 %) Gewinn bringen?
# Je Tag getrennt (11 kostenlose Tardis-Tage), Schwellen aus den ersten 6 Tagen.
import numpy as np, pandas as pd
D = pd.read_parquet("daten/hf/XAU_dom_1s.parquet"); tage = sorted(D.tag.unique()); lern = D.tag.isin(tage[:6]).to_numpy()
for m, q, h in (("Imb_1", 0.05, 120), ("Imb_1", 0.01, 30), ("Imb_1", 0.05, 60), ("Imb_10", 0.01, 120)):
    v = D[m].to_numpy(); lo, hi = np.nanquantile(v[lern], [q, 1 - q]); s = np.where(v > hi, 1, np.where(v < lo, -1, 0)); y = D[f"fwd_{h}"].to_numpy()
    idx = np.flatnonzero((s != 0) & np.isfinite(y)); keep = []; frei = -1
    for i in idx:
        if i >= frei: keep.append(i); frei = i + h + 1
    keep = np.array(keep); r = s[keep] * y[keep]; tag = D.tag.to_numpy()[keep]
    jt = pd.Series(r).groupby(tag).mean()
    print(f"{m} staerkste {q:.0%}, {h} s halten: {len(r)} Trades, brutto {r.mean():.3f} $ je Trade | Tage brutto > 0: {(jt > 0).sum()}/{len(jt)} | "
          + " | ".join(f"Kosten {k:.2f}: netto {r.mean() - k:+.3f} $" for k in (0.05, 0.10, 0.15, 0.25)))
