# Runde 344a: Sind die Scalping-Ergebnisse aus r343 nur ein Artefakt der 1m-Kerzen (Stop vor Ziel in derselben Kerze)?
# Gleiche Trades (Morgen 09:30-11:30) auf ECHTEN TICKS 09/2025-09/2026 nachgespielt: Reihenfolge von Ziel/Stop exakt, Ziel erst bei 1 Tick durch, Stop -1 Tick.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r343.py").read().split("rows = []")[0].replace("@numba.njit(cache=True)", "@numba.njit"))
import glob, os
TAGE_T = {os.path.basename(f)[:10]: f for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet"))}
@numba.njit
def tick_aus(ts, px, t0, dr, tp, sl, t_end, T, KOM):
    k = np.searchsorted(ts, t0)
    if k >= len(ts): return np.nan
    e = px[k] + dr * T; stp = e - dr * sl; zl = e + dr * tp; last = e
    for m in range(k, len(ts)):
        if ts[m] >= t_end: return (last - dr * T - e) * dr - KOM
        p = px[m]; last = p
        if (dr == 1 and p <= stp) or (dr == -1 and p >= stp): return ((min(p, stp) if dr == 1 else max(p, stp)) - dr * T - e) * dr - KOM
        if (dr == 1 and p >= zl + T) or (dr == -1 and p <= zl - T): return (zl - e) * dr - KOM
    return np.nan
tsec = d.t.to_numpy()
win = FENSTER["Morgen 09:30-11:30"]; ok = ok_basis & win
WAHL = ["EMA20-Ruecksetzer im Trend (1m)", "VWAP-Band 2s Fade", "RSI2 Extrem Fade", "Engulfing 1m mit", "15-Min-Sweep zurueck (Stop-Run-Umkehr)", "Donchian 20 Ausbruch mit", "3 Kerzen gleiche Richtung Fade"]
rows = []; cache = {}
def ticks(tag):
    if tag not in cache:
        x = pd.read_parquet(TAGE_T[tag], columns=["price", "t"]); cache.clear(); cache[tag] = (x.t.to_numpy(np.int64), x.price.to_numpy(float))
    return cache[tag]
for sn in WAHL + ["MUENZE (EMA20-Zeiten)"]:
    sig = SIG[sn] if sn in SIG else np.where(SIG["EMA20-Ruecksetzer im Trend (1m)"] != 0, rng_.choice(np.array([-1, 1], np.int8), len(C)), 0).astype(np.int8)
    for tp, sl in ((4, 4), (4, 8), (8, 8), (8, 4), (12, 12), (20, 20)):
        e1, p1 = lauf(O, H, L, C, sig, ok, flat, float(tp), float(sl), 30, T, KOM)
        sel = np.array([ses_dt[e] in TAGE_T for e in e1]); e1, p1 = e1[sel], p1[sel]
        order = np.argsort([ses_dt[e] for e in e1], kind="stable"); pt = np.full(len(e1), np.nan)
        for q in order:
            ts, px = ticks(ses_dt[e1[q]]); t0 = int(tsec[e1[q]]) * 1000
            pt[q] = tick_aus(ts, px, t0, int(sig[e1[q] - 1]), float(tp), float(sl), t0 + 31 * 60000, T, KOM)
        m = ~np.isnan(pt)
        z = dict(Signal=sn, Ziel=tp, Stop=sl, Trades=int(m.sum()), Pkt_1m=round(p1[m].mean(), 2), Pkt_Tick=round(pt[m].mean(), 2), PF_1m=round(pf(p1[m]), 2), PF_Tick=round(pf(pt[m]), 2),
                 Treffer_1m=round((p1[m] > 0).mean(), 2), Treffer_Tick=round((pt[m] > 0).mean(), 2), Brutto_Tick=round(pt[m].mean() + KOM, 2))
        rows.append(z); print(z, flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r344a_ticks.csv", index=False); pd.set_option("display.width", 250); print(R.to_string(index=False))
print(f"\nMittel: Pkt je Trade 1m {R.Pkt_1m.mean():.2f} vs Tick {R.Pkt_Tick.mean():.2f}; PF 1m {R.PF_1m.median():.2f} vs Tick {R.PF_Tick.median():.2f}")
