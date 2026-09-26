# Runde 168b: Monatliche Auszahlungen 2024-09/2026 fuer ausgewaehlte, massvolle Einstellungen (Intraday-Pruefung wie r168).
import sys; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {}; exec(open("nacht/r168.py").read().split("TG = {mn")[0], g)
FIRMEN, MIX, tage = g["FIRMEN"], g["MIX"], g["tage"]
def platz_mon(T, R):
    ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; mon_last = None; A = {}; K = {}; K[T.index[0][:7]] = R["fee"]; ev = 1
    for tag, pnl, tief, hoch in zip(T.index, T.pnl.to_numpy(), T.tief.to_numpy(), T.hoch.to_numpy()):
        mo = tag[:7]
        if ph == "eval" and R["mon"] and mo != mon_last: K[mo] = K.get(mo, 0) + R["mon"]; mon_last = mo
        if pnl == 0 and tief == 0: continue
        if R["dll"] and tief <= -R["dll"]: pnl = -R["dll"]; tief = -R["dll"]
        if R["intra"] and ph == "funded": peak_i = max(peak_i, bal + hoch); grenze = min(peak_i - R["dd"], 0.0)
        else: grenze = 100.0 if hoch_s >= R["dd"] + 100 else hoch_s - R["dd"]
        if bal + tief <= grenze: ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; K[mo] = K.get(mo, 0) + R["fee"]; ev += 1; continue
        bal += pnl; hoch_s = max(hoch_s, bal); best = max(best, pnl)
        if ph == "eval":
            if bal >= R["ziel"] and (R["kons"] is None or best <= R["kons"] * bal): ph = "funded"; K[mo] = K.get(mo, 0) + R["akt"]; bal = hoch_s = peak_i = 0.0; gt = 0; na = 0
        else:
            gt += pnl >= max(R["gmin"], 1); frei = bal - R["puffer"]
            if gt >= R["nt"] and frei > 500:
                b = min(R["ant"] * frei, R["cap"]); A[mo] = A.get(mo, 0) + R["split"] * b; bal -= b; gt = 0; na += 1
                if na >= R["maxa"]: ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; K[mo] = K.get(mo, 0) + R["fee"]; ev += 1
    return A, K, ev
AUSW = [("Lucid Flex 150K", "r153-Mix", 1), ("Lucid Flex 50K", "gleich", 2), ("Apex EOD 150K", "gleich", 3), ("Tradeify Select Flex 150K", "gleich", 4),
        ("Tradeify Select Flex 150K", "gleich", 6), ("Alpha Futures Adv 150K", "r153-Mix", 2), ("Alpha Futures Adv 150K", "r153-Mix", 3), ("Take Profit Trader 150K", "ohne A/Q", 3)]
TG = {}
for fn, mn, k in AUSW:
    if mn not in TG: TG[mn] = tage(MIX[mn])
    T = TG[mn]; T = T[T.index >= "2024"] * k; A, K, ev = platz_mon(T, FIRMEN[fn]); mons = sorted(set(T.index.str[:7]))
    net = pd.Series({m: A.get(m, 0) - K.get(m, 0) for m in mons}); au = pd.Series({m: A.get(m, 0) for m in mons})
    r6 = net.rolling(6).sum()
    print(f"{fn:26s} {mn:9s} k{k} ({sum(MIX[mn].values()) * k:.0f} Micros): netto Ø {net.mean():+,.0f} $/Monat | Monate mit Auszahlung {(au > 0).mean():.0%} | "
          f"Monate netto im Minus {(net < 0).mean():.0%} | schlechteste 6 Monate {r6.min():+,.0f} $ | Evals {ev} in {len(mons)} Monaten")
