# Runde 299c: Wochenend-Momentum NUR LONG (Binance Spot, Deutschland: keine Futures) mit Trendfilter: nur wenn BTC ueber dem 50-Tage-Durchschnitt
# bzw. 50-Tage-Rendite > 0 (Tagesschluss vor dem Wochenende). Kosten 15 Bp (0,075 % je Seite mit BNB) und 20 Bp (0,1 %) + Vantage-CFD beide Richtungen (Spread ~8 Bp + Swap Long 0,019 %/Tag).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
exec(open("nacht/r299b.py").read().split('print("1) CME')[0])
D = pd.Series(BC, index=pd.to_datetime(BT, unit="s", utc=True)).resample("1D").last().dropna(); sma = D.rolling(50).mean(); mom = np.log(D).diff(50)
def lauf(R, kost, filt, nur_long, swap=False):
    dts, bp = [], []
    for i in lu:
        fr, so = KC[i - 1], KO[i]; g = so - fr
        if abs(g) / fr < 0.002: continue
        dd = np.sign(g)
        if nur_long and dd < 0: continue
        tag = pd.to_datetime(KT[i - 1], unit="s", utc=True).normalize()
        if filt == "SMA50" and not (D.asof(tag) > sma.asof(tag)): continue
        if filt == "Mom50" and not (mom.asof(tag) > 0): continue
        j = np.searchsorted(BT, KT[i])
        if j >= len(BT) or BT[j] - KT[i] > 120: continue
        px = BO[j]; st = px - dd * abs(g); tp = px + dd * R * abs(g); aus = None; m = j
        for m in range(j, min(j + 5 * 1440, len(BC))):
            if (dd == 1 and BL[m] <= st) or (dd == -1 and BH[m] >= st): aus = st; break
            if m > j and ((dd == 1 and BH[m] >= tp) or (dd == -1 and BL[m] <= tp)): aus = tp; break
        aus = BC[min(j + 5 * 1440, len(BC) - 1)] if aus is None else aus
        sw = 1.9 * (BT[m] - BT[j]) / 86400 if (swap and dd > 0) else 0
        dts.append(str(pd.to_datetime(KT[i], unit="s"))[:10]); bp.append(dd * np.log(aus / px) * 1e4 - kost - sw)
    return dts, bp
print("Binance Spot, nur Long  -> 2021-23 | 2024-25 | 2026")
for filt in ("kein", "SMA50", "Mom50"):
    for R in (1.0, 2.0):
        for kost in (15, 20):
            dts, bp = lauf(R, kost, filt, True); zeile(f"Filter {filt}, Ziel {R:.0f}R, {kost} Bp", dts, bp)
print("\nVantage CFD, beide Richtungen (8 Bp Spread + Swap Long 0,019 %/Tag)")
for R in (1.0, 2.0):
    dts, bp = lauf(R, 8, "kein", False, True); zeile(f"Ziel {R:.0f}R", dts, bp)
