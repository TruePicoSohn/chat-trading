# Runde 176: TICK-GENAUE Pruefung der Paket-Strategien auf MNQ 2026 mit der GANZEN NY-Sitzung (Ticks 09:14-12:00 + 12:00-16:15).
# B (ORB 09:30-09:45, Staerke>=3, 3R), C (ORB 10:00-10:30, Staerke>=3, 2R), M (Monatswechsel Long 09:35-15:59, Stop 0,5 ATR),
# E (Eroeffnungs-Schub r171: Richtung 09:30-09:45 >= 0,1 ATR, Stop 1 ATR, raus 15:59), L (Marken-Regel r173, 30 Min).
# Tick-Ausfuehrung: Einstieg erster Tick nach Signal-Kerzenschluss +1 Tick; Stop erster Tick am/ueber Stop -1 Tick; Ziel nur wenn 1 Tick durch;
# Zeitausstieg erster Tick ab Ausstiegszeit -1 Tick. Vergleich mit derselben Liste auf 1m-Kerzen.
import sys, glob; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
TICK = 0.25
def ticks_tag(tag):
    fs = [f"daten/ticks_MNQ/trades/{tag}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{tag}.parquet"]
    xs = [pd.read_parquet(f, columns=["t", "price"]) for f in fs if __import__("os").path.exists(f)]
    if not xs: return None
    x = pd.concat(xs).drop_duplicates().sort_values("t", kind="stable"); return x.t.to_numpy(np.int64), x.price.to_numpy(float)
@numba.njit(cache=True)
def tick_trade(t, p, t_ein, d, stop_abst, ziel_abst, t_aus):
    i = np.searchsorted(t, t_ein)
    if i >= len(t) or t[i] - t_ein > 120000: return np.nan, np.nan
    e = p[i] + d * TICK; sl = e - d * stop_abst; tp = e + d * ziel_abst if ziel_abst > 0 else 0.0
    j = i
    while j < len(t):
        if t[j] >= t_aus: return e, p[j] - d * TICK
        if d * (p[j] - sl) <= 0: return e, p[j] - d * TICK
        if ziel_abst > 0 and d * (p[j] - tp) >= TICK: return e, tp
        j += 1
    return e, p[len(t) - 1] - d * TICK
def ny_ms(tag, hhmm):
    ts = pd.Timestamp(f"{tag} {hhmm // 100:02d}:{hhmm % 100:02d}", tz="America/New_York"); return int(ts.tz_convert("UTC").value // 1_000_000)
def signale():
    S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl"); t, nm = b["t"], b["nm"]; out = []
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d").to_numpy()
    for key, name, filt, crv in (("B", "ORB NYSE 09:30 15m", "B:Staerke |Trend|>=3", 3.0), ("C", "ORB-Raster 10:00 30m", "B:Staerke |Trend|>=3", 2.0)):
        j, dr, st = S[name]; mk = (nm[j] >= 570) & (nm[j] < 945) & F[filt][j] & (ny[j] >= "2025-09-01")
        if key == "B": mk &= (st >= 4) & (st <= 150)
        last = ""
        for jj, d_, s_ in zip(j[mk], dr[mk], st[mk]):
            if ny[jj] == last: continue                                   # 1 Trade je Tag
            last = ny[jj]; out.append((key, ny[jj], int((t[jj] + 60) * 1000), int(d_), float(s_), crv * float(s_), ny_ms(ny[jj], 1610)))
    return out
if __name__ == "__main__":
    import r151, markt
    from r150 import S_
    SIG = signale()
    dd, R, arr, jidx = r151.basis("MNQ"); mask = ((R.rev < 1) | (R.pos < 2)).to_numpy(); dts = R.dt.dt.strftime("%Y-%m-%d").to_numpy()
    for tg, a in zip(dts[mask], R.atr.to_numpy()[mask]):
        if tg >= "2025-09-01": SIG.append(("M", tg, ny_ms(tg, 935), 1, 0.5 * a, 0.0, ny_ms(tg, 1559)))
    d = markt.lade("MNQ"); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute)
    r = d[(d.mi >= 570) & (d.mi < 960)]; day = r.groupby("dt").agg(H=("h", "max"), L=("l", "min")); atr = (day.H - day.L).rolling(14).mean().shift()
    for tg, g in r[r.dt >= "2025-09-01"].groupby("dt"):
        g = g.set_index("mi")
        if 570 in g.index and 584 in g.index and np.isfinite(atr.get(tg, np.nan)):
            mv = g.c[584] - g.o[570]
            if abs(mv) >= 0.1 * atr[tg]: SIG.append(("E", tg, ny_ms(tg, 945), int(np.sign(mv)), 1.0 * atr[tg], 0.0, ny_ms(tg, 1559)))
    rows = []
    for key, tg, te, d_, sa, za, ta in SIG:
        tk = ticks_tag(tg)
        if tk is None: continue
        if tk[0][-1] < ta - 60000 and key in "BCME":                      # Tag muss bis zum Ausstieg Ticks haben
            voll = False
        else: voll = True
        e, x = tick_trade(tk[0], tk[1], te, d_, sa, za, ta)
        if np.isfinite(e): rows.append((key, tg, voll, (x - e) * d_ * 2.0 - 2.48))
    T = pd.DataFrame(rows, columns=["strat", "tag", "voll", "usd"]); T.to_pickle("nacht/r176.pkl")
    pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
    print("== Tick-genau (nur Tage mit Ticks bis zum Ausstieg):")
    for k, g in T[T.voll].groupby("strat"):
        for per, gg in (("2025-09..12", g[g.tag < "2026"]), ("2026", g[g.tag >= "2026"])):
            if len(gg): print(f"  {k} {per:12s}: {len(gg):3d} Tr, Treffer {(gg.usd > 0).mean():.0%}, PF {pf(gg.usd):.2f}, Summe {gg.usd.sum():+,.0f} $ je Kontrakt")
