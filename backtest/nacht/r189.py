# Runde 189: wie r184, aber BITCOIN: Signale aus Binance-1m (r147_BTC), Ausfuehrung auf CME-MBT-Sekunden aus echten Ticks 2025-01..2026-09.
# Kosten 4 $ + 1 Tick (5 Pkt) je Seite, 0,1 $/Pkt. Kontraktwechsel-Tage (Basis-Sprung, r188) ausgeschlossen. Lernen 2025, Pruefen 2026.
# (Original r184:) ERWEITERTE Bibliothek auf ECHTEN TICKS (MNQ 2026, 1-Sekunden-Kerzen aus Ticks, ganzer Tag). Jedes Signal wird EINZELN und in BEIDE Richtungen
# simuliert (keine Sperre durch offene Positionen) -> danach beliebig aufteilbar nach Sitzung, Filter, Ausstieg, Richtung (echt / gegen / Muenzwurf).
# Ausstiege: 1R, 2R, 3R, Trail 1R/1R, Break-even ab 1R mit Ziel 2R, bis Sitzungsende, bis 16:10. Sitzungen (Einstieg NY-Zeit):
# Asien 18:00-02:00 (Ende 02:00), London 02:00-08:00 (Ende 08:00), Vorboerse 08:00-09:30 (Ende 09:30), NY-Vormittag 09:30-12:00 (Ende 12:00), NY-Nachmittag 12:00-15:45 (Ende 16:10).
# Kosten 2,48 $ + 1 Tick je Seite. Kontraktwechsel-Tage ausgeschlossen. Ausgabe: nacht/r184_trades.parquet (ein Datensatz je Signal).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from multiprocessing import Pool
TICK = 5.0
_r = ['2025-01-08', '2025-01-27', '2025-02-03', '2025-03-03', '2025-03-31', '2025-04-28', '2025-05-05', '2025-06-02', '2025-06-30', '2025-07-28', '2025-08-01', '2025-09-01', '2025-09-29', '2025-11-03', '2025-12-01', '2025-12-29', '2026-02-02', '2026-03-02', '2026-03-30', '2026-04-27', '2026-06-01', '2026-06-29', '2026-08-03', '2026-08-31']
ROLL = set(_r) | set((pd.to_datetime(pd.Series(_r)) + pd.offsets.BDay(1)).dt.strftime('%Y-%m-%d'))
EX = [("1R", 1.0, 0.0, 0.0, 0.0, 0), ("2R", 2.0, 0.0, 0.0, 0.0, 0), ("3R", 3.0, 0.0, 0.0, 0.0, 0), ("Trail 1R/1R", 0.0, 1.0, 1.0, 0.0, 0),
      ("BE ab 1R, Ziel 2R", 2.0, 0.0, 0.0, 1.0, 0), ("bis Sitzungsende", 0.0, 0.0, 0.0, 0.0, 1), ("bis 16:10", 0.0, 0.0, 0.0, 0.0, 0)]
@numba.njit(cache=True)
def sim_alle(t, o, h, l, c, st, d, dist, crv, trs, tro, be, ende):
    n = len(t); out = np.full(len(st), np.nan)
    for q in range(len(st)):
        i = np.searchsorted(t, st[q])
        if i >= n or t[i] - st[q] > 120 or t[i] >= ende[q]: continue
        dq = d[q]; e = o[i] + dq * TICK; sl = e - dq * dist[q]; stp = sl; tp = e + dq * crv * dist[q]; akt = False; best = e; j = i; x = np.nan
        while j < n:
            if t[j] >= ende[q]: x = o[j] - dq * TICK; break
            if j > i and t[j] - t[j - 1] > 3600: x = c[j - 1] - dq * TICK; break
            if (dq == 1 and l[j] <= stp) or (dq == -1 and h[j] >= stp): x = (min(o[j], stp) if dq == 1 else max(o[j], stp)) - dq * TICK; break
            if crv > 0 and ((dq == 1 and h[j] >= tp + TICK) or (dq == -1 and l[j] <= tp - TICK)): x = tp; break
            ex = h[j] if dq == 1 else l[j]
            if be > 0 and (ex - e) * dq >= be * dist[q]: stp = max(stp, e + TICK) if dq == 1 else min(stp, e - TICK)
            if trs > 0:
                if not akt and (ex - e) * dq >= trs * dist[q]: akt = True; best = ex
                if akt:
                    best = max(best, ex) if dq == 1 else min(best, ex)
                    stp = max(stp, best - tro * dist[q]) if dq == 1 else min(stp, best + tro * dist[q])
            j += 1
        if x == x: out[q] = (x - e) * dq * 0.1 - 4.0
    return out
G = None
def init():
    global G
    S, F, b = pd.read_pickle("nacht/r147_BTC.pkl"); z = np.load("nacht/r188_mbt_sek.npz")
    ny = pd.to_datetime(b["t"] + 60, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    sess = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy(); tag = ny.strftime("%Y-%m-%d").to_numpy()
    sitz = np.select([(mi >= 1080) | (mi < 120), mi < 480, mi < 570, mi < 720, mi < 945], ["Asien", "London", "Vorboerse", "NY-Vormittag", "NY-Nachmittag"], "keine")
    def ts(dstr, hhmm): return int(pd.Timestamp(f"{dstr} {hhmm // 100:02d}:{hhmm % 100:02d}", tz="America/New_York").timestamp())
    cache = {}
    def ende_fix(s):
        if s not in cache: cache[s] = ts(s, 1610)
        return cache[s]
    e1610 = np.array([ende_fix(s) for s in sess])
    se = {"Asien": 200, "London": 800, "Vorboerse": 930, "NY-Vormittag": 1200, "NY-Nachmittag": 1610}
    esitz = np.zeros(len(mi), np.int64); cache2 = {}
    for k in range(len(mi)):
        if sitz[k] == "keine": continue
        dd = sess[k]; key = (dd, sitz[k])
        if key not in cache2: cache2[key] = ts(dd, se[sitz[k]])
        esitz[k] = cache2[key]
    ok = (b["t"] >= z["t"][0]) & (b["t"] + 60 <= z["t"][-1]) & ~np.isin(sess, list(ROLL)) & (sitz != "keine")
    G = (S, F, b, z, ok, sitz, e1610, esitz, sess)
def eval_(name):
    S, F, b, z, ok, sitz, e1610, esitz, sess = G; j, dr, st = S[name]; k = ok[j]; j, dr, st = j[k], dr[k].astype(np.int64), st[k].astype(float)
    if len(j) == 0: return None
    stt = (b["t"][j] + 60).astype(np.int64); D = {"einstieg": name, "j": j, "dr": dr, "stop": st, "sitzung": sitz[j], "tag": sess[j]}
    for fn, fa in F.items():
        if fa is None: continue
        D[fn] = (fa[j] * dr > 0) if fn.startswith("R:") else fa[j].astype(bool)
    for en, crv, trs, tro, be, sflag in EX:
        ende = esitz[j] if sflag else e1610[j]
        for rn, dd in (("mit", dr), ("gegen", -dr)):
            D[f"{en}|{rn}"] = sim_alle(z["t"], z["o"], z["h"], z["l"], z["c"], stt, dd, st, crv, trs, tro, be, ende.astype(np.int64)).astype(np.float32)
    return pd.DataFrame(D)
if __name__ == "__main__":
    names = list(pd.read_pickle("nacht/r147_BTC.pkl")[0]); parts = []
    with Pool(4, initializer=init) as pool:
        for i, df in enumerate(pool.imap_unordered(eval_, names, chunksize=2)):
            if df is not None: parts.append(df)
            if i % 20 == 0: print(f"{i}/{len(names)} Einstiege fertig", flush=True)
    T = pd.concat(parts, ignore_index=True); T.to_parquet("nacht/r189_trades.parquet"); print("Signale:", len(T), flush=True)
