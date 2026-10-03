# Runde 326b: Wochenend-Momentum (CME-Luecke mitgehen, r299b/c) auf ECHTEN Binance-24/7-Minuten nachgerechnet (Stop/Ziel auch samstags/in der CME-Pause, Ausstieg nach 5 KALENDERtagen).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
b = pd.read_parquet("daten/btc_binance_1m_247.parquet"); BT = b.t.to_numpy(); BO, BH, BL, BC = (b[x].to_numpy(float) for x in "ohlc")
k = markt.lade("BTCK").reset_index(drop=True); KT = k.t.to_numpy(); KO, KC = k.o.to_numpy(float), k.c.to_numpy(float)
lu = np.flatnonzero(np.diff(KT) > 36 * 3600) + 1
d = pd.Series(BC, index=pd.to_datetime(BT, unit="s")).resample("1D").last().dropna(); mom50 = np.log(d).diff(50)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); per = lambda dts: np.where(np.array(dts) < "2024", 0, np.where(np.array(dts) < "2026", 1, 2))
for nur_long, filt in ((False, False), (True, False), (True, True)):
    for R in (1.0, 2.0):
        for kost in (8, 20):
            dts, bp = [], []
            for i in lu:
                fr, so = KC[i - 1], KO[i]; g = so - fr
                if abs(g) / fr < 0.002: continue
                dd = np.sign(g)
                if nur_long and dd < 0: continue
                tag = pd.to_datetime(KT[i], unit="s").normalize() - pd.Timedelta(days=2)
                if filt and not (mom50.asof(tag) > 0): continue
                j = np.searchsorted(BT, KT[i])
                if j >= len(BT) or BT[j] - KT[i] > 120: continue
                px = BO[j]; st = px - dd * abs(g); tp = px + dd * R * abs(g); ende = np.searchsorted(BT, BT[j] + 5 * 86400); aus = None
                for m in range(j, min(ende, len(BC))):
                    if (dd == 1 and BL[m] <= st) or (dd == -1 and BH[m] >= st): aus = st; break
                    if m > j and ((dd == 1 and BH[m] >= tp) or (dd == -1 and BL[m] <= tp)): aus = tp; break
                aus = BC[min(ende, len(BC) - 1)] if aus is None else aus
                dts.append(str(pd.to_datetime(KT[i], unit="s"))[:10]); bp.append(dd * np.log(aus / px) * 1e4 - kost)
            bp = np.array(bp); p = per(dts); eq = np.cumsum(bp)
            print(f"{'nur Long' if nur_long else 'beide Richtungen':16s} {'+50T-Filter' if filt else '':11s} Ziel {R:.0f}R Kosten {kost:2d} Bp | N {len(bp):3d} | " +
                  " | ".join(f"PF {pf(bp[p == q]):.2f} ({bp[p == q].sum() / 100:+.0f} %)" for q in range(3)) + f" | max. Rueckgang {(eq - np.maximum.accumulate(eq)).min() / 100:.0f} %", flush=True)
