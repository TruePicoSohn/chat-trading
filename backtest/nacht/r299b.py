# Runde 299b: Nachpruefung der Treffer aus r299 fuer 100 EUR Eigengeld (Kosten je Runde 6 / 20 / 50 Bp = Boerse guenstig / normal / teure EU-App).
# 1) CME-Wochenendluecke MITGEHEN: Signal aus CME-BTC (Fr-Schluss -> So-Eroeffnung), Ausfuehrung auf Binance-Kurs zur selben Minute (So 18:00 NY).
#    Stop = CME-Freitagsschluss (Luecke geschlossen), Ziel = Lueckengroesse nochmal (1R) / 2R / keins, max 5 Tage.
# 2) 50-Tage-Trendfolge (Vorzeichen der 50-Tage-Rendite, taeglich 00:00 UTC), long/flach und long/short, plus Nachbarn 30/40/60/70 Tage.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
per = lambda s: np.where(np.asarray(s) < "2024", 0, np.where(np.asarray(s) < "2026", 1, 2)); pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
b = markt.lade("BTC").reset_index(drop=True); BT = b.t.to_numpy(); BO, BH, BL, BC = (b[x].to_numpy(float) for x in "ohlc")
k = markt.lade("BTCK").reset_index(drop=True); KT = k.t.to_numpy(); KO, KC = k.o.to_numpy(float), k.c.to_numpy(float)
lu = np.flatnonzero(np.diff(KT) > 36 * 3600) + 1
def zeile(name, dts, bp):
    bp = np.asarray(bp); p = per(dts); eq = np.cumsum(bp)
    s = " | ".join(f"PF {pf(bp[p == q]):.2f} ({bp[p == q].sum() / 100:+.0f} %)" for q in range(3))
    print(f"  {name:48s} N {len(bp):3d} | {s} | Treffer {(bp > 0).mean():.0%} | max. Rueckgang {(eq - np.maximum.accumulate(eq)).min() / 100:.0f} %")
print("1) CME-Wochenendluecke mitgehen (Ausfuehrung Binance)  -> Spalten: 2021-23 | 2024-25 | 2026")
for R in (1.0, 2.0, 0.0):
    for kost in (6, 20, 50):
        dts, bp = [], []
        for i in lu:
            fr, so = KC[i - 1], KO[i]; g = so - fr
            if abs(g) / fr < 0.002: continue
            j = np.searchsorted(BT, KT[i])
            if j >= len(BT) or BT[j] - KT[i] > 120: continue
            dd = np.sign(g); px = BO[j]; st = px - dd * abs(g); tp = px + dd * R * abs(g) if R else np.nan; aus = None
            for m in range(j, min(j + 5 * 1440, len(BC))):
                if (dd == 1 and BL[m] <= st) or (dd == -1 and BH[m] >= st): aus = st; break
                if tp == tp and m > j and ((dd == 1 and BH[m] >= tp) or (dd == -1 and BL[m] <= tp)): aus = tp; break
            aus = BC[min(j + 5 * 1440, len(BC) - 1)] if aus is None else aus
            dts.append(str(pd.to_datetime(KT[i], unit="s"))[:10]); bp.append(dd * np.log(aus / px) * 1e4 - kost)
        zeile(f"Ziel {'%.0fR' % R if R else 'keins (5 T)'}, Kosten {kost} Bp", dts, bp)
print("\n2) Trendfolge (Vorzeichen N-Tage-Rendite)")
d = b.assign(ts=pd.to_datetime(b.t, unit="s", utc=True)).set_index("ts").c.resample("1D").last().dropna(); dr = np.log(d).diff() * 1e4; dts = d.index.strftime("%Y-%m-%d").to_numpy()
print(f"  Kaufen und Halten: " + " | ".join(f"{dr.values[per(dts) == q].sum() / 100:+.0f} %" for q in range(3)))
for N_ in (30, 40, 50, 60, 70):
    s = np.sign(np.log(d).diff(N_)).shift(1)
    for art in ("long/flach", "long/short"):
        pos = s.clip(lower=0) if art == "long/flach" else s
        for kost in (6, 20, 50):
            w = pos.diff().abs().fillna(0); r = (pos * dr - w * kost / (1 if art == "long/flach" else 2)).fillna(0)
            v = r.values; p = per(dts); eq = np.cumsum(v)
            print(f"  {N_:3d} T {art:10s} {kost:2d} Bp | Wechsel {int(w.sum() / (1 if art == 'long/flach' else 2)):3d} | " +
                  " | ".join(f"PF {pf(v[p == q]):.2f} ({v[p == q].sum() / 100:+.0f} %)" for q in range(3)) + f" | max. Rueckgang {(eq - np.maximum.accumulate(eq)).min() / 100:.0f} %")
print("\n3) CME-Wochenendluecke mitgehen - getrennt Long / Short (Ziel 2R bzw. 1R)")
for R in (1.0, 2.0):
    for kost in (6, 20, 50):
        res = []
        for i in lu:
            fr, so = KC[i - 1], KO[i]; g = so - fr
            if abs(g) / fr < 0.002: continue
            j = np.searchsorted(BT, KT[i])
            if j >= len(BT) or BT[j] - KT[i] > 120: continue
            dd = np.sign(g); px = BO[j]; st = px - dd * abs(g); tp = px + dd * R * abs(g); aus = None
            for m in range(j, min(j + 5 * 1440, len(BC))):
                if (dd == 1 and BL[m] <= st) or (dd == -1 and BH[m] >= st): aus = st; break
                if m > j and ((dd == 1 and BH[m] >= tp) or (dd == -1 and BL[m] <= tp)): aus = tp; break
            aus = BC[min(j + 5 * 1440, len(BC) - 1)] if aus is None else aus
            res.append((str(pd.to_datetime(KT[i], unit="s"))[:10], dd, dd * np.log(aus / px) * 1e4 - kost))
        X = pd.DataFrame(res, columns=["dt", "dd", "bp"])
        for nm, g_ in (("nur Long", X[X.dd > 0]), ("nur Short", X[X.dd < 0])): zeile(f"{nm}, Ziel {R:.0f}R, Kosten {kost} Bp", g_.dt.to_numpy(), g_.bp.to_numpy())
