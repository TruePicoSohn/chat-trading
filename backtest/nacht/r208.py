# Runde 208: NEUE Familie "Zeit- und Kalender-Effekte" (fehlte in der Bibliothek), MNQ 1m-Kerzen 10/2021-09/2026, gleiches Protokoll:
# Lernen 2021-10..2023 | Pruefen 2024-25 | Test 2026; jede Regel auch GEGEN die Richtung (Kontrolle).
# Regeln: Intraday-Momentum, Letzte-Stunde-Momentum, Mittags-Umkehr, Erste-Stunde-Umkehr, Gap-Fade, Gap-and-Go, Nacht-Richtung,
#         Wochentage, FOMC-Tag (vor/nach 14:00), Vor-Feiertag, Optionsverfall (3. Freitag), Monatsmitte.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools
T, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
O, H, L, C, V = (d[c].to_numpy(np.float64) for c in "ohlcv"); MI = d.mi.to_numpy(np.int64); DT = d.dt.to_numpy()
rth = d[(d.mi >= 570) & (d.mi < 960)]; day = rth.groupby("dt").agg(o=("o", "first"), c=("c", "last"), h=("h", "max"), l=("l", "min"), n=("o", "size"))
day = day[day.n > 300]; day["atr"] = (day.h - day.l).rolling(14).mean().shift(); TAGE = [t for t in day.index if t >= "2021-10-01" and day.atr[t] == day.atr[t]]
# Minuten-Index je Tag: idx[(tag, minute)] -> globale Zeile
first = {}; 
for i, (t, m) in enumerate(zip(DT, MI)):
    if (t, m) not in first: first[(t, m)] = i
def ix(t, m):
    for mm in range(m, m + 5):
        if (t, mm) in first: return first[(t, mm)]
    return -1
FOMC = set("2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 "
           "2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 "
           "2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16".split())
# Kalender-Check FOMC: Volumen 14:00-14:05 vs. Median anderer Tage
vf = [V[ix(t, 840):ix(t, 840) + 5].sum() for t in TAGE if t in FOMC and ix(t, 840) > 0]; vo = [V[ix(t, 840):ix(t, 840) + 5].sum() for t in TAGE if t not in FOMC and ix(t, 840) > 0]
print(f"FOMC-Check: Volumen 14:00-14:05 an FOMC-Tagen Median {np.median(vf):,.0f} vs. andere Tage {np.median(vo):,.0f} ({len(vf)} FOMC-Tage in Daten)")
@numba.njit
def sim(O, H, L, C, MI, i, dr, dist, crv, iend):
    e = O[i] + dr * T; sl = e - dr * dist; tp = e + dr * crv * dist
    for j in range(i, iend):
        if dr == 1 and L[j] <= sl: return (min(O[j], sl) - T - e) * dr
        if dr == -1 and H[j] >= sl: return (max(O[j], sl) + T - e) * dr
        if crv > 0 and j > i and ((dr == 1 and H[j] >= tp + T) or (dr == -1 and L[j] <= tp - T)): return (tp - e) * dr
    return (O[iend] - dr * T - e) * dr
wtag = {t: pd.Timestamp(t).dayofweek for t in TAGE}
alle_wt = set(pd.bdate_range(TAGE[0], TAGE[-1]).strftime("%Y-%m-%d")); handel_t = set(day.index)
vorFeiertag = {t for t in TAGE if (pd.Timestamp(t) + pd.offsets.BDay(1)).strftime("%Y-%m-%d") in alle_wt - handel_t}
def opex(t): x = pd.Timestamp(t); return x.dayofweek == 4 and 15 <= x.day <= 21
def ret(t, m1, m2):
    a, b = ix(t, m1), ix(t, m2); return (O[b] - O[a]) if a > 0 and b > 0 else 0.0
def signale():
    """liefert dict Regelname -> list (tag, einstiegsminute, richtung, ausstiegsminute)"""
    S = {}
    def add(n, t, m, dr, mx):
        if dr != 0: S.setdefault(n, []).append((t, m, int(dr), mx))
    for k, t in enumerate(TAGE):
        if k == 0: continue
        vt = TAGE[k - 1] if TAGE[k - 1] in day.index else None; pc = day.c[vt]; op = day.o[t]; a_ = day.atr[t]; gap = op - pc
        r0930_1000 = ret(t, 570, 600); r_pc_1000 = O[ix(t, 600)] - pc if ix(t, 600) > 0 else 0
        add("IntradayMom 09:30-10:00 -> 15:30-16:00", t, 930, np.sign(r0930_1000), 960)
        add("IntradayMom Vortag-10:00 -> 15:30-16:00", t, 930, np.sign(r_pc_1000), 960)
        add("IntradayMom 09:30-10:00 -> 15:00-16:00", t, 900, np.sign(r0930_1000), 960)
        add("LetzteStunde 09:30-15:00 -> 15:00-16:00", t, 900, np.sign(ret(t, 570, 900)), 960)
        add("LetzteHalbe 09:30-15:30 -> 15:30-16:00", t, 930, np.sign(ret(t, 570, 930)), 960)
        add("Mittag-Umkehr 09:30-12:00 -> 12:00-14:00", t, 720, -np.sign(ret(t, 570, 720)), 840)
        add("Mittag-Umkehr 09:30-12:00 -> 12:00-16:00", t, 720, -np.sign(ret(t, 570, 720)), 960)
        add("ErsteStunde-Umkehr 09:30-10:30 -> 10:30-12:00", t, 630, -np.sign(ret(t, 570, 630)), 720)
        add("ErsteStunde-Umkehr 09:30-10:30 -> 10:30-16:00", t, 630, -np.sign(ret(t, 570, 630)), 960)
        for g in (0.1, 0.2, 0.3):
            if abs(gap) >= g * a_:
                add(f"Gap-Fade >= {g} ATR -> bis 12:00", t, 571, -np.sign(gap), 720); add(f"Gap-Fade >= {g} ATR -> bis 16:00", t, 571, -np.sign(gap), 960)
                add(f"Gap-and-Go >= {g} ATR -> bis 16:00", t, 575, np.sign(gap), 960)
        ov = ix(t, 0); add("Nacht-Richtung 00:00-09:30 -> 09:35-16:00", t, 575, np.sign(O[ix(t, 570)] - O[ov]) if ov > 0 else 0, 960)
        add(f"Wochentag {['Mo', 'Di', 'Mi', 'Do', 'Fr'][wtag[t]]} long 09:35-16:00", t, 575, 1, 960)
        if t in FOMC:
            add("FOMC long 09:35-13:55", t, 575, 1, 835); add("FOMC nach 14:00 Richtung 14:00-14:05 -> 14:05-16:00", t, 845, np.sign(ret(t, 840, 845)), 960)
            add("FOMC nach 14:00 GEGEN 14:00-14:05 -> 14:05-16:00", t, 845, -np.sign(ret(t, 840, 845)), 960)
        if t in vorFeiertag: add("Vor-Feiertag long 09:35-16:00", t, 575, 1, 960)
        if opex(t): add("Optionsverfall Fr long 09:35-16:00", t, 575, 1, 960)
        x = pd.Timestamp(t)
        if x.dayofweek == 0 and 15 <= x.day + 4 <= 21: add("OPEX-Woche Mo long 09:35-16:00", t, 575, 1, 960)
        if 14 <= x.day <= 16: add("Monatsmitte long 09:35-16:00", t, 575, 1, 960)
    return S
S = signale()
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; TRD = {}
for n, sig in S.items():
    for stp, crv in itertools.product((0.1, 0.25, 0.5, 5.0), (0.0, 1.0, 2.0)):
        for richt in ("mit", "gegen"):
            u = []
            for t, m, dr, mx in sig:
                i = ix(t, m); ie = ix(t, mx) if mx < 960 else ix(t, 959) + 1 if ix(t, 959) > 0 else -1
                if i < 0 or ie <= i: continue
                dd = dr if richt == "mit" else -dr
                u.append((t, sim(O, H, L, C, MI, i, dd, stp * day.atr[t], crv, ie) * PV - FEE))
            if not u: continue
            U = pd.DataFrame(u, columns=["dt", "usd"]); per = np.where(U.dt < "2024-01-01", 0, np.where(U.dt < "2026-01-01", 1, 2))
            r = dict(regel=n, stop=f"{stp} ATR" if stp < 5 else "ohne (5 ATR)", ziel="Zeit" if crv == 0 else f"{crv:g}R", richtung=richt)
            for p_ in range(3):
                v = U.usd.to_numpy()[per == p_]; r[f"N{p_}"] = len(v); r[f"PF{p_}"] = round(pf(v), 2) if len(v) else np.nan; r[f"S{p_}"] = round(v.sum())
            rows.append(r); TRD[(n, r["stop"], r["ziel"], richt)] = U
R = pd.DataFrame(rows); R.to_csv("nacht/r208_kalender.csv", index=False); pd.to_pickle(TRD, "nacht/r208_trades.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
for richt in ("mit", "gegen"):
    X = R[R.richtung == richt]; a = (X.N0 >= 40) & (X.PF0 >= 1.2); b = a & (X.N1 >= 30) & (X.PF1 >= 1.15); c = b & (X.N2 >= 10) & (X.PF2 >= 1.1)
    print(f"{richt:6s}: {len(X)} Varianten | Lernen PF>=1,2: {a.sum()} | + Pruefen >=1,15: {b.sum()} | + Test 2026 >=1,1: {c.sum()}")
X = R[(R.N0 >= 40) & (R.PF0 >= 1.2) & (R.N1 >= 30) & (R.PF1 >= 1.15)].sort_values("PF1", ascending=False)
print("\nBestehen Lernen + Pruefen (dazu Test 2026):"); print(X.to_string(index=False))
print("\nJe Regel beste Variante nach Lernen (Ueberblick, 'mit'):")
Y = R[(R.richtung == "mit") & (R.N0 >= 20)].sort_values("PF0", ascending=False).groupby("regel").head(1).sort_values("PF0", ascending=False)
print(Y.to_string(index=False))
