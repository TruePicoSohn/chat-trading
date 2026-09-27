# Runde 284: TradingView "Pivot Reversal Strategy" (aus dem Script "Monthly Returns in PineScript Strategies") - Nachbau + ehrlicher Test.
# pivothigh/-low(links, rechts). Buy-Stop 1 Tick ueber dem letzten Pivot-Hoch, Sell-Stop 1 Tick unter dem letzten Pivot-Tief; Order bleibt bis zum Durchbruch; Stop-and-Reverse, immer im Markt.
# Fuellung Stop-Order: max(Eroeffnung, Level) + 1 Tick Slippage. Beide Level in einer Kerze: das naeher an der Eroeffnung zuerst (dann Umkehr in derselben Kerze).
# Varianten: Pivot (2,1) Original, (3,2), (5,3), (10,5); Zeitebene 1/5/15/60m; 24h (Original) oder Lucid (Einstiege nur 09:30-15:55 NY, flat 16:00).
# Kontrolle "gegen": gleiche Fuellungen, Position umgedreht. MNQ + MGC, 1 Mikro, 2,48 $ je Runde. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
PV = {"MNQ": (2.0, 0.25), "MGC": (10.0, 0.1)}
@numba.njit
def sim(O, H, L, C, PH, PL, NM, TAG, PER, lucid, flip, kost, tick, pv):
    out = np.zeros((3, 3)); n = len(C); pos = 0; px = 0.0; pe = 0
    hp = np.nan; lp = np.nan; le = False; se = False
    for i in range(1, n):
        # Orders aus Kerze i-1 auf Kerze i
        ok = True
        if lucid: ok = NM[i] >= 570 and NM[i] < 955 and TAG[i] == TAG[i - 1]
        if lucid and pos != 0 and (TAG[i] != TAG[i - 1] or NM[i] >= 960):
            aus = O[i] - pos * tick; r = pos * (aus - px) * pv - kost; p = PER[pe]
            if r > 0: out[p, 0] += r
            else: out[p, 1] -= r
            out[p, 2] += 1; pos = 0
        if ok:
            ev = np.zeros(2); lv = np.zeros(2); ne = 0
            bL = le and (pos * flip) <= 0 and H[i] >= hp + tick
            bS = se and (pos * flip) >= 0 and L[i] <= lp - tick
            if bL and bS:
                if abs(O[i] - hp) <= abs(O[i] - lp): ev[0] = 1; lv[0] = max(O[i], hp + tick); ev[1] = -1; lv[1] = min(O[i], lp - tick)
                else: ev[0] = -1; lv[0] = min(O[i], lp - tick); ev[1] = 1; lv[1] = max(O[i], hp + tick)
                ne = 2
            elif bL: ev[0] = 1; lv[0] = max(O[i], hp + tick); ne = 1
            elif bS: ev[0] = -1; lv[0] = min(O[i], lp - tick); ne = 1
            for q in range(ne):
                d = int(ev[q]) * flip; f = lv[q] + ev[q] * tick
                if pos == d: continue
                if pos != 0:
                    r = pos * (f - px) * pv - kost; p = PER[pe]
                    if r > 0: out[p, 0] += r
                    else: out[p, 1] -= r
                    out[p, 2] += 1
                pos = d; px = f; pe = i
        # Zustand am Ende von Kerze i (wie Pine)
        if PH[i] == PH[i]: hp = PH[i]; le = True
        elif le and H[i] > hp: le = False
        if PL[i] == PL[i]: lp = PL[i]; se = True
        elif se and L[i] < lp: se = False
    return out
rows = []
for m, (pv, tick) in PV.items():
    d = markt.lade(m).reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
    for tf in ("1min", "5min", "15min", "60min"):
        b = d if tf == "1min" else d.set_index("ts").resample(tf, label="left", closed="left").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), tag=("tag", "last")).dropna().reset_index()
        O, H, L, C = (b[x].to_numpy(np.float64) for x in "ohlc"); ny = b.ts.dt.tz_convert("America/New_York")
        NM = (ny.dt.hour * 60 + ny.dt.minute).to_numpy().astype(np.int64); TAG = b.tag.to_numpy().astype(np.int64); J = ny.dt.year.to_numpy()
        PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
        for lb, rb in ((2, 1), (3, 2), (5, 3), (10, 5)):
            hs, ls = pd.Series(H), pd.Series(L)
            c = hs.shift(rb); ph = (c > hs.shift(rb + 1).rolling(lb).max()) & (c >= hs.rolling(rb).max())       # Pivot bestaetigt rb Kerzen spaeter
            c2 = ls.shift(rb); pl = (c2 < ls.shift(rb + 1).rolling(lb).min()) & (c2 <= ls.rolling(rb).min())
            PH = np.where(ph, c, np.nan); PL = np.where(pl, c2, np.nan)
            for lucid, (mod, fl) in itertools.product((False, True), (("mit", 1), ("gegen", -1))):
                if lucid and tf == "60min": continue
                a = sim(O, H, L, C, PH, PL, NM, TAG, PER, lucid, fl, 2.48, tick, pv)
                z = dict(Markt=m, TF=tf, Pivot=f"{lb},{rb}", Lucid=lucid, Modus=mod, N=int(a[:, 2].sum()))
                for p_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"${lab}"] = round(a[p_, 0] - a[p_, 1])
                rows.append(z)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
R.to_csv("nacht/r284_pivot_reversal.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(R.to_string(index=False))
print(R.groupby(["Markt", "Modus"]).besteht.mean().round(2))
