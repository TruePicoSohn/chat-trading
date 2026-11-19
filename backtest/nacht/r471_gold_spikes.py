# Runde 471: Gold-Fund aus r470 genauer: "nach extremem Sturz in 15/60 s dagegen kaufen".
# 1) Wann treten die Stuerze auf (Uhrzeit, Nachrichten 08:30/10:00 NY)? 2) Bewegt sich Silber gleichzeitig mit (echte Marktbewegung)
#    oder nur Binance-Gold (Liquidations-Docht, beim CFD-Broker evtl. nicht vorhanden)? 3) Groesse der Stuerze in $.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster, merkmale, nicht_ueberlappend
s0, c, hi, lo, vb, vs, mb, ms, luecke = raster("XAU"); f = merkmale(c, hi, lo, vb, vs, mb, ms)
t0g, cg = s0, c
s0s, cs, his, los, *_ = raster("XAG")
for name, thr in (("Ret_15s", -26.0), ("Ret_60s", -26.1), ("Ret_60s_hoch", 27.9)):
    x = f[name.replace("_hoch", "")]; ev = (x > thr) if thr > 0 else (x < thr); ev &= ~luecke
    idx = nicht_ueberlappend(np.flatnonzero(ev[: len(c) - 400]), 300); idx = idx[~luecke[idx + 301]]
    w = 15 if "15" in name else 60
    sek = idx + s0; ts = pd.to_datetime(sek, unit="s", utc=True).tz_convert("America/New_York")
    drop = c[idx] - c[idx - w]; erholung = c[idx + 301] - c[idx + 1]
    # Silber zur selben Zeit (in Prozent) gegen Gold (in Prozent)
    j = sek - s0s; ok = (j - w >= 0) & (j + 301 < len(cs))
    g_pct = drop / c[idx - w] * 100; s_pct = np.full(len(idx), np.nan); s_pct[ok] = (cs[j[ok]] - cs[j[ok] - w]) / cs[j[ok] - w] * 100
    d = pd.DataFrame({"zeit_ny": ts.strftime("%Y-%m-%d %H:%M:%S"), "gold_$": drop.round(2), "gold_%": g_pct.round(3), "silber_%": s_pct.round(3),
                      "erholung_300s_$": erholung.round(2), "volumen_vs_normal": ((vb + vs)[idx - w:idx].sum() if False else np.nan)})
    print(f"\n=== {name} {thr}: {len(d)} Ereignisse | Gold-Bewegung Median {np.median(drop):.2f} $ | Erholung 300 s Median {np.median(erholung) * np.sign(-thr):.2f} $")
    print("Stunde (NY) Haeufigkeit:", ts.hour.value_counts().sort_index().to_dict())
    print(f"Silber bewegt sich mit (gleiches Vorzeichen, >= 1/3 der Gold-Bewegung in %): {np.mean((np.sign(s_pct) == np.sign(g_pct)) & (np.abs(s_pct) >= np.abs(g_pct) / 3)):.0%}")
    print(f"Anteil Ereignisse 08:25-08:40 oder 09:55-10:10 NY (Nachrichten): {np.mean(((ts.hour == 8) & (ts.minute >= 25) & (ts.minute <= 40)) | ((ts.hour == 9) & (ts.minute >= 55)) | ((ts.hour == 10) & (ts.minute <= 10))):.0%}")
    print(d.tail(12).to_string(index=False))
