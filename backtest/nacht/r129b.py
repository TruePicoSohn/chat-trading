# Runde 129b: Schnellraster auf den bisher geladenen echten Ticks (Jan bis ca. Ende April 2026). Keine ungesehene Pruefzeit -> nur Vorschau.
# Halbzeit-Pruefung: Auswahl Jan-Feb, Ergebnis Maerz-April.
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import r129
tage = [t for t in r129.lade() if t[0] < "2026-06-01"]; print("Tage", len(tage), tage[0][0], "-", tage[-1][0], flush=True)
rows = []
for orb, tf, max_n, tmin, (slm, slp), (trs, tro) in itertools.product((555, 570), (3, 5), (1, 3), (0, 3), [(0, 20.0), (1, 0.0)], [(0.0, 0.0), (10.0, 5.0), (20.0, 10.0)]):
    for tpm, tpv in ({0: [(0, 0.0), (1, 20.0), (1, 40.0)], 1: [(0, 0.0), (2, 1.0), (2, 2.0), (2, 3.0)]}[slm]):
        T = r129.lauf(tage, orb, tf, max_n, tmin, slm, slp, tpm, tpv, trs, tro); a = r129.kennz(T); h1 = r129.kennz(T[T.tag < "2026-03-01"]); h2 = r129.kennz(T[T.tag >= "2026-03-01"])
        rows.append(dict(box=f"{orb // 60:02d}:{orb % 60:02d}", tf=tf, max_n=max_n, trend=tmin, stop="Box" if slm else f"{slp:.0f}", ziel=("-" if tpm == 0 else (f"{tpv:.0f}P" if tpm == 1 else f"{tpv:.0f}R")),
                         trail=("-" if trs == 0 else f"{trs:.0f}/{tro:.0f}"), n=a["n"], treffer=a["treffer"], pf=a["pf"], usd=a["usd"], pf_janfeb=h1["pf"], pf_maerzapr=h2["pf"]))
E = pd.DataFrame(rows); E.to_pickle("nacht/r129b.pkl"); pd.set_option("display.width", 250); F = lambda v: f"{v:.2f}"
ok = E[E.n >= 25]
print("\n== Top 15 nach PF (gesamt):"); print(ok.sort_values("pf", ascending=False).head(15).to_string(index=False, float_format=F))
print("\n== Top 10 nach PF Jan-Feb und ihr PF Maerz-April:"); print(ok.sort_values("pf_janfeb", ascending=False).head(10).to_string(index=False, float_format=F))
print("\n== Anteil Varianten mit PF > 1:", round((ok.pf > 1).mean(), 2), "| Median PF:", round(ok.pf.median(), 2))
print("== Median PF je Merkmal:")
for k in ("box", "tf", "max_n", "trend", "stop", "ziel", "trail"): print("  ", k, ok.groupby(k).pf.median().round(2).to_dict())
