# Runde 478: Laeuft Silber (oder Platin) dem Gold um Sekunden hinterher? Beide Binance-Perpetuals, gleiche Boerse, 1-s-Raster aus Ticks.
# Signal: Gold bewegt sich in den letzten w Sekunden um >= k Standardabweichungen, das Folge-Metall in derselben Zeit kaum (< 1/3 der Gold-Bewegung in %).
# Handel im Folge-Metall in Gold-Richtung, Einstieg naechste Sekunde, h Sekunden halten. Kosten Silber 0,025 $, Platin 1,5 $ je Runde.
# Dazu Kreuzkorrelation der 1-s-Renditen bei Verzoegerung 0..10 s. Lernen bis 2026-06-30 / Test ab 2026-07-01.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster, nicht_ueberlappend, KOSTEN
GRENZE = int(pd.Timestamp("2026-07-01", tz="UTC").timestamp())
s0g, cg, *_g, lg = raster("XAU")
for folge in ("XAG", "XPT"):
    s0f, cf, *_f, lf = raster(folge)
    a, b = max(s0g, s0f), min(s0g + len(cg), s0f + len(cf)); G = cg[a - s0g: b - s0g]; F = cf[a - s0f: b - s0f]
    luecke = lg[a - s0g: b - s0g] | lf[a - s0f: b - s0f]; n = len(G)
    rg = np.diff(np.log(G), prepend=np.log(G[0])); rf = np.diff(np.log(F), prepend=np.log(F[0])); ok = ~luecke & np.isfinite(rg) & np.isfinite(rf)
    kk = " ".join(f"{L}s:{np.corrcoef(rg[ok][: len(rg[ok]) - L], rf[ok][L:])[0, 1]:+.3f}" for L in range(0, 6))
    print(f"\n{folge}: Korrelation 1-s-Rendite Gold(t) mit {folge}(t+Verzoegerung): {kk}")
    sd = pd.Series(rg).rolling(600, min_periods=60).std().to_numpy() + 1e-12; zeilen = []; lern = (np.arange(n) + a) < GRENZE
    for w in (2, 5, 10):
        dg = np.log(G) - np.log(np.roll(G, w)); df = np.log(F) - np.log(np.roll(F, w)); z = dg / (sd * np.sqrt(w))
        for kz in (3, 5, 8):
            ev = (np.abs(z) >= kz) & (np.abs(df) < np.abs(dg) / 3) & ~luecke
            for h in (5, 10, 30, 60):
                idx = nicht_ueberlappend(np.flatnonzero(ev[: n - h - 2]), h); idx = idx[~luecke[idx + h + 1]]
                if len(idx) < 30: continue
                r = (F[idx + 1 + h] - F[idx + 1]) * np.sign(dg[idx]); L = lern[idx]
                zeilen.append({"w_s": w, "z": kz, "h_s": h, "n_L": int(L.sum()), "n_T": int((~L).sum()),
                               "brutto_L": r[L].mean() / KOSTEN[folge], "brutto_T": r[~L].mean() / KOSTEN[folge], "treffer_T": np.mean(r[~L] > KOSTEN[folge])})
    e = pd.DataFrame(zeilen); e.to_csv(f"nacht/r478_{folge}.csv", index=False)
    print(f"{folge}: Brutto-Ertrag je Trade in Vielfachen der Kosten (>1 = lohnt):")
    print(e.sort_values("brutto_T", ascending=False).head(12).round(2).to_string(index=False))
