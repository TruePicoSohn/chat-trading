# r573b: Nachbarschaft der 4 r573-Treffer (alle "gegen": Oszillator verlaesst Extremzone -> FORTSETZUNG des vorherigen Trends statt Umkehr).
# Regel "Fortsetzung": Oszillator kreuzt von unten durch die untere Schwelle (verlaesst ueberverkauft) -> SHORT; kreuzt von oben durch die obere -> LONG.
# Raster: Oszillatoren CMO14, ULTOSC, BOP-SMA, RSI7, RSI14, MFI14, STOCHRSI, WILLR x je 3 Schwellenpaare x Zeitebene 10/15/30 Min x Ziel 2R / 15:55.
# VORAB: Familie robust, wenn >= 50 % der Varianten PF >= 1,05 in allen drei Zeitraeumen haben UND der Median des schwaechsten Zeitraums >= 1,05.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, talib as ta
import ict_lib as I
exec(open("nacht/r571_indikatoren.py").read().split('ZEITRAEUME = (')[0].replace("def daten(pfad):", "def daten_alt(pfad):"))
OSZ = {"CMO14": ((-40, 40), (-50, 50), (-60, 60)), "ULTOSC": ((25, 75), (30, 70), (35, 65)), "BOP-SMA14": ((-0.2, 0.2), (-0.3, 0.3), (-0.4, 0.4)),
       "RSI7": ((15, 85), (20, 80), (25, 75)), "RSI14": ((25, 75), (30, 70), (35, 65)), "MFI14": ((15, 85), (20, 80), (25, 75)),
       "STOCHRSI": ((10, 90), (20, 80), (30, 70)), "WILLR": ((-90, -10), (-80, -20), (-70, -30))}
def osz(name, o, h, l, c, v):
    f = lambda x: np.asarray(x, dtype=np.float64)
    return f({"CMO14": lambda: ta.CMO(c, 14), "ULTOSC": lambda: ta.ULTOSC(h, l, c), "BOP-SMA14": lambda: ta.SMA(ta.BOP(o, h, l, c), 14), "RSI7": lambda: ta.RSI(c, 7),
              "RSI14": lambda: ta.RSI(c, 14), "MFI14": lambda: ta.MFI(h, l, c, v, 14), "STOCHRSI": lambda: ta.STOCHRSI(c)[0], "WILLR": lambda: ta.WILLR(h, l, c)}[name]())
def daten(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["v", "c"]); D["V"] = R.v.to_numpy(np.float64); D["CROH"] = R.c.to_numpy(np.float64); TF = {}
    for tf in (10, 15, 30):
        o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); v = np.add.reduceat(D["V"], i0)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        S = {}
        for name, paare in OSZ.items():
            x = osz(name, o, h, l, c, v)
            for lo, hi in paare:
                S[f"{name} {lo}/{hi}"] = np.where(kreuz_auf(x, lo), -1, np.where(kreuz_ab(x, hi), 1, 0)).astype(np.int64)   # Fortsetzung
        TF[tf] = (S, atr, c, i0, i1)
    return D, TF
ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time(); DS = {"nq": daten("daten/nq_1m_db.parquet"), "mnq": daten("daten/mnq_1m_db.parquet")}; zeilen = []
    for tf in (10, 15, 30):
        for name in DS["mnq"][1][tf][0]:
            for rr in (2.0, 0.0):
                z = {"Signal": name, "TF": f"{tf}m", "Ziel": f"{rr:g}R" if rr else "15:55"}
                for zr, key, jahre, skal in ZR:
                    D, TF = DS[key]; r = lauf(D, setups(D, TF, tf, name, rr), jahre, skal)
                    for v, vn in ((0, "Fortsetzung"), (1, "Umkehr")):
                        x = r[v][0]; z[f"{vn} PF {zr}"] = round(pf(x), 2) if len(x) else np.nan; z[f"{vn} N {zr}"] = len(x)
                zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r573b_oszillator_nachbarn.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    for vn in ("Fortsetzung", "Umkehr"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1)
        a105 = (m >= 1.05).mean(); a110 = (m >= 1.10).mean()
        print(f"{vn}: {len(R)} Varianten | alle 3 Zeitraeume >= 1,05: {100 * a105:.0f} % | >= 1,10: {100 * a110:.0f} % | Median schwaechster Zeitraum {m.median():.2f} | Median je Zeitraum {R[pfc].median().round(2).to_dict()}")
    pfc = [f"Fortsetzung PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1)
    robust = ((m >= 1.05).mean() >= 0.5) and (m.median() >= 1.05)
    print(f"\nVORAB-URTEIL Familie 'Fortsetzung nach Extremzone': {'ROBUST' if robust else 'NICHT robust'}")
    print("\nMedian schwaechster Zeitraum je Oszillator / Zeitebene (Fortsetzung):")
    R["min"] = m; R["Osz"] = R.Signal.str.split(" ").str[0]; print(R.pivot_table(index="Osz", columns="TF", values="min", aggfunc="median").round(2).to_string())
    print(f"Laufzeit {time.time() - t0:.0f}s")
