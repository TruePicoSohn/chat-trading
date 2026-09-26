# Runde 171: (a) "Eroeffnungs-Schub": Richtung 09:30-09:45 (nur wenn |Rendite| >= x * ATR) -> Einstieg 09:46, raus 11:59 oder 15:59, Stop 0,5/1,0 ATR.
#     Regeln VORHER festgelegt (x 0 / 0,1 / 0,2), gewertet 2021-09..2025 (Kerzen, MNQ und ES) und 2026. Vergleich: gegen die Richtung.
# (b) Tick-Filter "Tempo" (Trades 09:30-09:45 je Minute / Trades 09:15-09:30 je Minute) nur 2026: Median aus Jan-Mai.
# (c) Extreme Bewegung im Handel (60-Min <= -4 / >= +4 Sigma, 10:30-15:00) -> MITGEHEN 60 Min (Gegenstueck zu Krypto), MNQ/ES 5 J.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r158
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
def tagestrades(m, tick, pv, x, raus, stopf, gegen=False):
    d = markt.lade(m); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute)
    r = d[(d.mi >= 570) & (d.mi < 960)]; day = r.groupby("dt").agg(H=("h", "max"), L=("l", "min")); atr = (day.H - day.L).rolling(14).mean().shift()
    out = []
    for dt, g in r.groupby("dt"):
        if dt < "2021-10-01" or not np.isfinite(atr.get(dt, np.nan)): continue
        g = g.set_index("mi")
        if 570 not in g.index or 584 not in g.index or 585 not in g.index: continue
        mv = g.c[584] - g.o[570]; A = atr[dt]
        if abs(mv) < x * A or mv == 0: continue
        dr = int(np.sign(mv)) * (-1 if gegen else 1); e = g.o[585] + dr * tick; st = e - dr * stopf * A; ex = None
        for mi_, row in g.loc[585:raus].iterrows():
            if (dr == 1 and row.l <= st) or (dr == -1 and row.h >= st): ex = (min(row.o, st) - tick) if dr == 1 else (max(row.o, st) + tick); break
        if ex is None: ex = g.loc[:raus].c.iloc[-1] - dr * tick
        out.append((dt, (ex - e) * dr * pv - 2.48))
    return pd.DataFrame(out, columns=["dt", "usd"])
print("== (a) Eroeffnungs-Schub (je 1 Kontrakt):")
for m, tick, pv in (("MNQ", 0.25, 2.0), ("ES", 0.25, 5.0)):
    for x, raus, stp, geg in ((0.0, 719, 0.5, False), (0.1, 719, 0.5, False), (0.2, 719, 0.5, False), (0.1, 959, 0.5, False), (0.1, 959, 1.0, False), (0.1, 719, 0.5, True)):
        T = tagestrades(m, tick, pv, x, raus, stp, geg); y = T.dt.str[:4]; a = T[y <= "2025"].usd; c = T[y == "2026"].usd
        print(f"  {m} x{x} raus {raus // 60}:{raus % 60:02d} Stop {stp} ATR{' GEGEN' if geg else ''}: 2021-25 {len(a)} Tr PF {pf(a):.2f} {a.sum():+,.0f} $ | 2026 {len(c)} Tr PF {pf(c):.2f} {c.sum():+,.0f} $ | je Jahr: "
              + " ".join(f"{yy}:{pf(T[y == yy].usd):.2f}" for yy in sorted(y.unique())))
        if m == "MNQ" and x == 0.1 and raus == 719 and stp == 0.5 and not geg: BASIS = T
print("\n== (b) MNQ 2026: Eroeffnungs-Schub x0,1 bis 11:59 geteilt nach Tick-Tempo:")
M = pd.read_pickle("nacht/r162_M.pkl")
tempo = M.groupby("tag").apply(lambda g: g[(g.mi >= 570) & (g.mi < 585)].n.sum() / 15 / max(g[g.mi < 570].n.sum() / 15, 1))
B = BASIS[BASIS.dt >= "2026"].set_index("dt").join(tempo.rename("tempo"), how="inner"); med = B[B.index < "2026-06-01"].tempo.median()
for nm, sel in (("Tempo niedrig", B.tempo <= med), ("Tempo hoch", B.tempo > med)):
    for per, pm in (("Jan-Mai", B.index < "2026-06-01"), ("Jun-Sep", B.index >= "2026-06-01")):
        u = B[sel & pm].usd; print(f"  {nm:13s} {per}: {len(u)} Tr PF {pf(u):.2f} {u.sum():+,.0f} $")
print("\n== (c) Extreme 60-Min-Bewegung im Handel (10:30-15:00) -> mitgehen 60 Min:")
for m, tick, pv in (("MNQ", 0.25, 2.0), ("ES", 0.25, 5.0)):
    d = markt.lade(m); d = d.set_index((d.t // 60).astype(np.int64)); d = d[~d.index.duplicated()]; d = d.reindex(np.arange(d.index.min(), d.index.max() + 1)); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    d["v"] = d.v.fillna(0); z, v, s = r158.merkmale(d); ny = pd.to_datetime(d.index.to_numpy() * 60, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy(); yr = ny.year.to_numpy()
    o, c = d.o.to_numpy(), d.c.to_numpy()
    for Z in (3.0, 4.0):
        for sg, nm in ((-1, "nach Absturz SHORT"), (1, "nach Anstieg LONG")):
            ev = np.flatnonzero((z * sg >= Z) & (mi >= 630) & (mi < 900) & np.isfinite(s)); u = []; yy = []; last = -10**9
            for i in ev:
                if i - last < 60 or i + 61 >= len(d): continue
                last = i; e = o[i + 1] + sg * tick; x = c[i + 60] - sg * tick; u.append((x - e) * sg * pv - 2.48); yy.append(yr[i])
            u = np.array(u); yy = np.array(yy)
            print(f"  {m} Z{Z} {nm:20s}: {len(u)} Tr PF {pf(u):.2f} Ø {u.mean():+.1f} $ | " + " ".join(f"{y_}:{pf(u[yy == y_]):.2f}" for y_ in sorted(set(yy))))
