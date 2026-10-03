# Runde 298: BTC OCO-STRADDLE (Nutzer): Buy-Stop oberhalb + Sell-Stop unterhalb gleichzeitig; loest eine Seite aus, wird die andere geloescht (One-Cancels-Other).
# BTC 1m (Binance) 09/2021-09/2026. Lernen 21-23 | Pruefen 24-25 | Test 2026.
# Ankerzeit: 00:00 UTC (Tageswechsel), 08:00 UTC (London), 09:30 NY (US-Eroeffnung), alle 4 Std (00/04/.../20 UTC).
# Abstand der Orders: (R) Hoch/Tief der 60 Min VOR dem Anker | (A) Anker-Kurs +- k x ATR(60m,14) k=0,5/1/2 | (P) +- 0,3 % / 0,6 % / 1,0 %.
# Orders gueltig bis zum naechsten Anker (max 4 Std / 24 Std bei Tagesankern). Stop: (O) an der anderen Order | (H) halber Abstand der beiden Orders.
# Ziel 1R / 2R / 3R / keins (raus beim naechsten Anker + Gueltigkeit). Kosten 6 Bp (Boerse/MBT) und 12 Bp (CFD) je Runde.
# Fuellung Stop-Order: max(Eroeffnung, Level). Beide Seiten in derselben Minute -> die naeher an der Eroeffnung zuerst, Stop in der Minute moeglich (konservativ).
# Kontrollen: gegen (beim Ausloesen in Gegenrichtung = Fehlausbruch ausfaden, Stop/Ziel gespiegelt) | Muenze.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
t0 = time.time()
d = markt.lade("BTC").reset_index(drop=True); T = d.t.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
utc = pd.to_datetime(T, unit="s", utc=True); ny = utc.tz_convert("America/New_York")
UM = (utc.hour * 60 + utc.minute).to_numpy(); NYM = (ny.hour * 60 + ny.minute).to_numpy(); J = utc.year.to_numpy()
PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
h60 = pd.Series(H).rolling(60).max().to_numpy(); l60 = pd.Series(L).rolling(60).min().to_numpy()
k60 = T // 3600; G = pd.DataFrame({"k": k60, "h": H, "l": L, "c": C}).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
tr = np.maximum(G.h - G.l, np.maximum(abs(G.h - G.c.shift()), abs(G.l - G.c.shift()))); atrh = tr.rolling(14).mean().shift(1)
ATR = atrh.reindex(k60).to_numpy()
ANKER = {"00:00 UTC": UM == 0, "08:00 UTC": UM == 480, "09:30 NY": NYM == 570, "alle 4 Std": (UM % 240) == 0}
@numba.njit
def sim(A, UP, DN, EXP, END, stopart, R, mode, flips, O, H, L, C, PER, kost_bp):
    out = np.zeros((3, 3)); n = len(C); frei = 0
    for z in range(len(A)):
        a = A[z]
        if a < frei or a + 1 >= n: continue
        up = UP[z]; dn = DN[z]; d = 0; f = -1; px = 0.0
        for k in range(a + 1, min(EXP[z], n)):
            hu = H[k] >= up; hd = L[k] <= dn
            if hu and hd:
                if abs(O[k] - up) <= abs(O[k] - dn): d = 1
                else: d = -1
            elif hu: d = 1
            elif hd: d = -1
            if d != 0:
                f = k; px = max(O[k], up) if d == 1 else min(O[k], dn); break
        if f < 0: frei = EXP[z]; continue
        dist = (px - dn) if d == 1 else (up - px)
        if stopart == 1: dist = 0.5 * (up - dn)
        if dist <= 0: frei = f + 1; continue
        dd = d * mode * flips[z]
        if mode * flips[z] == 1:
            st = px - d * dist; tp = px + d * R * dist if R > 0 else np.nan
        else:
            st = px + d * (R * dist if R > 0 else dist); tp = px - d * dist     # gegen: gespiegelt
        k = f; aus = np.nan
        while True:
            if (dd == 1 and L[k] <= st) or (dd == -1 and H[k] >= st): aus = st if k == f else (min(O[k], st) if dd == 1 else max(O[k], st)); break
            if tp == tp and k > f and ((dd == 1 and H[k] >= tp) or (dd == -1 and L[k] <= tp)): aus = tp; break
            if k + 1 >= n or k + 1 >= END[z]: aus = C[k]; break
            k += 1
        r = dd * (aus - px) / px * 1e4 - kost_bp                                   # Ergebnis in Basispunkten
        p = PER[f]
        if r > 0: out[p, 0] += r
        else: out[p, 1] -= r
        out[p, 2] += 1; frei = k + 1
    return out
rows = []; rng = np.random.default_rng(11)
for an, mask in ANKER.items():
    idx = np.flatnonzero(mask); idx = idx[(idx > 60 * 24) & (idx < N - 2)]
    abst = (24 * 60) if an != "alle 4 Std" else 240
    for lv in ("R 60 Min", "A 0.5", "A 1", "A 2", "P 0.3", "P 0.6", "P 1.0"):
        if lv == "R 60 Min": UP, DN = h60[idx], l60[idx]
        elif lv[0] == "A": k = float(lv[2:]); UP, DN = C[idx] + k * ATR[idx], C[idx] - k * ATR[idx]
        else: p = float(lv[2:]) / 100; UP, DN = C[idx] * (1 + p), C[idx] * (1 - p)
        ok = np.isfinite(UP) & np.isfinite(DN) & (UP > DN); A = idx[ok]; UPa, DNa = UP[ok], DN[ok]
        for gl in (240, abst):
            if an == "alle 4 Std" and gl != 240: continue
            EXP = A + gl; END = A + gl * 2
            for stopart, R, kost in itertools.product((0, 1), (1.0, 2.0, 3.0, 0.0), (6.0, 12.0)):
                for mn, mo, fl in (("mit", 1, np.ones(len(A), np.int64)), ("gegen", -1, np.ones(len(A), np.int64)), ("Muenze", 1, rng.choice(np.array([-1, 1]), len(A)))):
                    a = sim(A, UPa, DNa, EXP, END, stopart, R, mo, fl, O, H, L, C, PER, kost)
                    z = dict(Anker=an, Abstand=lv, Gueltig_h=gl // 60, Stop=["andere Order", "halber Abstand"][stopart], Ziel=f"{R:.0f}R" if R else "Zeit",
                             Kosten_bp=kost, Modus=mn, N=int(a[:, 2].sum()))
                    for p_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"bp_{lab}"] = round(a[p_, 0] - a[p_, 1])
                    rows.append(z)
    print(an, f"{time.time() - t0:.0f}s", flush=True)
R_ = pd.DataFrame(rows); R_["besteht"] = (R_.PF_L > 1) & (R_.PF_P > 1) & (R_.PF_T > 1); R_.to_csv("nacht/r298_btc_oco.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
for kb in (6.0, 12.0):
    X = R_[R_.Kosten_bp == kb]; print(f"\n##### Kosten {kb:.0f} Bp je Runde")
    print(X.groupby("Modus").agg(Var=("N", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(2).to_string())
    for dim in ("Anker", "Abstand", "Stop", "Ziel"):
        print(f"  Median-PF (mit) nach {dim}:", X[X.Modus == "mit"].groupby(dim)[["PF_L", "PF_P", "PF_T"]].median().round(2).to_dict("index"))
    for mod in ("mit", "gegen", "Muenze"):
        y = X[(X.Modus == mod) & (X.N >= 100)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
        print(f"  Auswahl-Test {mod}: Top-20 -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    y = X[X.Modus == "mit"].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); print("  Beste 'mit':"); print(y.sort_values("s", ascending=False).head(8).drop(columns=["s", "Kosten_bp"]).to_string(index=False))
