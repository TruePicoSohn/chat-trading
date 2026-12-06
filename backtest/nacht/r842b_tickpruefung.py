# r842b: Tick-Pruefung der staerksten r842-Variante (5-Min-ORB, Mindestkoerper 0,1 ATR, Stop 0,1 ATR, Ziel 10R / Schluss) auf ECHTEN MNQ-Trades 2024-11..2026-11.
# Einstieg = erster Trade ab 09:35:00, Stop = erster Trade jenseits (Fuellung zu diesem Trade-Kurs = echter Schlupf), Ziel = Limit zum Level, Schluss erster Trade ab 15:55.
# Vergleich mit der 1-Min-Rechnung (r842-Logik) fuer dieselben Tage. Aufruf: cd backtest/nacht && python3 r842b_tickpruefung.py
import glob, sys, numpy as np, pandas as pd, numba
sys.path.insert(0, "/home/user/btc"); from lesen import lies
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/NQ_1m_20*.parquet"))[-4:]]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K.index = ny; mi = ny.hour * 60 + ny.minute; K = K[(mi >= 570) & (mi < 960)]; K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
sp, ATR, MIN = [], {}, {}
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14:
        ATR[tag] = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values)
        MIN[tag] = {tg: orb(*a, 5, 0.10 * ATR[tag], 1, 0.10 * ATR[tag], tg)[0] for tg in (10.0, 0.0)}
    sp.append(g.h.max() - g.l.min())
def tick_tag(d, atr, tg):
    f = f"/home/user/btc/databento/MNQ_trades/{d.year}/{d.date()}.parquet"
    try: x = lies(f)
    except Exception: return np.nan
    if x.empty: return np.nan
    front = x.groupby("inst")["size"].sum().idxmax(); x = x[x.inst == front]
    t = pd.to_datetime(x.t.to_numpy(), unit="ns").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); p = x.price.to_numpy()
    s = (t - d).total_seconds().to_numpy()
    w0 = (s >= 34200) & (s < 34500)
    if w0.sum() < 50: return np.nan
    op, cl = p[w0][0], p[w0][-1]; body = cl - op
    if body == 0 or abs(body) <= 0.10 * atr: return np.nan
    dr = 1 if body > 0 else -1; i0 = np.argmax(s >= 34500); e = p[i0]; sl = e - dr * 0.10 * atr; tp = e + dr * tg * 0.10 * atr if tg > 0 else None
    rest = p[i0 + 1:]; srest = s[i0 + 1:]
    for pi, si in zip(rest, srest):
        if si >= 57300: return dr * (pi - e)
        if (dr == 1 and pi <= sl) or (dr == -1 and pi >= sl): return dr * (pi - e)
        if tp is not None and ((dr == 1 and pi >= tp) or (dr == -1 and pi <= tp)): return dr * (tp - e)
    return dr * (rest[-1] - e) if len(rest) else np.nan
Z = []
for d in sorted(ATR):
    if d < pd.Timestamp("2024-11-25"): continue
    z = {"tag": d}
    for tg in (10.0, 0.0): z[f"tick{tg}"] = tick_tag(d, ATR[d], tg); z[f"min{tg}"] = MIN[d][tg]
    Z.append(z)
R = pd.DataFrame(Z).set_index("tag").dropna(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
LOG = [f"r842b - Tick-Pruefung 5-Min-ORB (th 0,1 ATR, Stop 0,1 ATR) auf MNQ-Trades {R.index[0].date()}..{R.index[-1].date()}, {len(R)} Trades, Punkte, Kosten 1,5 Pkt"]
for tg in (10.0, 0.0):
    a, b = R[f"tick{tg}"] - 1.5, R[f"min{tg}"] - 1.5
    LOG.append(f"  Ziel {'10R' if tg else 'Schluss'}: Ticks PF {pf(a):.2f} ({a.sum():+,.0f} Pkt, Treffer {(a > 0).mean():.0%}) | 1-Min PF {pf(b):.2f} ({b.sum():+,.0f} Pkt) | gleiche Tage, Korrelation {a.corr(b):.2f}")
print("\n".join(LOG)); open("r842b_log.txt", "w").write("\n".join(LOG) + "\n")
