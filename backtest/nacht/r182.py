# Runde 182: KOMPLETTE Bibliothek (r147: 341 Einstiege - Kerzenmuster, Chartformationen, Indikatoren 1-240m, FVG/IFVG, ICT/PO3, ORB-Raster, Volumenprofil ...,
# 17 Filter von hoeheren Zeitebenen, 5 Ausstiege) auf MNQ 2026 - Ausfuehrung auf 1-SEKUNDEN-KERZEN AUS ECHTEN TICKS (ganzer Tag, Asien+London+NY).
# Signale aus den 1m-Kerzen (97 % identisch mit Tick-Kerzen; Kontraktwechsel-Tage ausgeschlossen). Einstieg erste Sekunde nach Signal-Kerzenschluss +1 Tick,
# Stop zuerst, Ziel 1 Tick durch, Trailing je Sekunde, flat 16:10 NY. Lernen Jan-Mai, Pruefen Jun-Sep, Muenzwurf-Kontrolle; Vergleich mit Kerzen-Ergebnis.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from multiprocessing import Pool
TICK = 0.25; ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}
@numba.njit(cache=True)
def sim(t, o, h, l, c, st, dr, dist, crv, trs, tro, ende):
    n = len(t); res = np.full((len(st), 2), np.nan); frei = -1
    for q in range(len(st)):
        i = np.searchsorted(t, st[q])
        if i >= n or i <= frei or t[i] - st[q] > 120 or t[i] >= ende[q]: continue
        d = dr[q]; e = o[i] + d * TICK; sl = e - d * dist[q]; stp = sl; tp = e + d * crv * dist[q]; akt = False; best = e; j = i; x = np.nan
        while j < n:
            if t[j] >= ende[q]: x = o[j] - d * TICK; break
            if j > i and t[j] - t[j - 1] > 3600: x = c[j - 1] - d * TICK; break
            if (d == 1 and l[j] <= stp) or (d == -1 and h[j] >= stp): x = (min(o[j], stp) if d == 1 else max(o[j], stp)) - d * TICK; break
            if crv > 0 and ((d == 1 and h[j] >= tp + TICK) or (d == -1 and l[j] <= tp - TICK)): x = tp; break
            if trs > 0:
                ex = h[j] if d == 1 else l[j]
                if not akt and (ex - e) * d >= trs * dist[q]: akt = True; best = ex
                if akt:
                    best = max(best, ex) if d == 1 else min(best, ex)
                    stp = max(sl, best - tro * dist[q]) if d == 1 else min(sl, best + tro * dist[q])
            j += 1
        if x != x: break
        res[q, 0] = (x - e) * d * 2.0 - 2.48; res[q, 1] = t[i]; frei = j
    return res
EXITS = {"1R": (1.0, 0, 0), "2R": (2.0, 0, 0), "3R": (3.0, 0, 0), "Trail 1R/1R": (0.0, 1.0, 1.0), "bis 16:10": (0.0, 0, 0)}
G = None
def init():
    global G
    S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl"); z = np.load("nacht/r179_sek.npz")
    ny = pd.to_datetime(b["t"], unit="s", utc=True).tz_convert("America/New_York"); sess = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    ende = np.array([int(pd.Timestamp(f"{s} 16:10", tz="America/New_York").timestamp()) for s in pd.unique(sess)]); em = dict(zip(pd.unique(sess), ende))
    ok26 = (b["t"] >= z["t"][0]) & (b["t"] <= z["t"][-1]) & ~np.isin(sess, list(ROLL))
    G = (S, F, b, z, np.array([em[s] for s in sess]), ok26, sess)
def eval_(name):
    S, F, b, z, ende, ok26, sess = G; j0, dr0, st0 = S[name]; nm = b["nm"]; rows = []; rng = np.random.default_rng(abs(hash(name)) % 2**32)
    k = ok26[j0]; j0, dr0, st0 = j0[k], dr0[k], st0[k]
    if len(j0) < 40: return rows
    lern_sig = sess[j0] < "2026-06-01"; rth = (nm[j0] >= 570) & (nm[j0] < 945); stt = b["t"][j0] + 60
    for zuf in (False, True):
        dr = rng.choice(np.array([-1, 1]), len(dr0)) if zuf else dr0
        for fen in ("RTH", "ganzer Tag"):
            for fn, fa in F.items():
                mk = rth.copy() if fen == "RTH" else np.ones(len(j0), bool)
                if fa is not None: mk &= (fa[j0] * dr > 0) if fn.startswith("R:") else fa[j0]
                if mk.sum() < 30: continue
                for en, (crv, trs, tro) in EXITS.items():
                    r = sim(z["t"], z["o"], z["h"], z["l"], z["c"], stt[mk].astype(np.int64), dr[mk].astype(np.int64), st0[mk].astype(float), crv, trs, tro, ende[j0][mk].astype(np.int64))
                    ok = ~np.isnan(r[:, 0]); u = r[ok, 0]; lk = pd.to_datetime(r[ok, 1], unit="s") < pd.Timestamp("2026-06-01")
                    pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.nan
                    rows.append((name, fen, fn, en, zuf, int(lk.sum()), pf(u[lk]), u[lk].sum(), int((~lk).sum()), pf(u[~lk]), u[~lk].sum()))
    return rows
if __name__ == "__main__":
    names = list(pd.read_pickle("nacht/r147_MNQ.pkl")[0])
    with Pool(4, initializer=init) as pool:
        E = pd.DataFrame([r for rr in pool.imap_unordered(eval_, names, chunksize=2) for r in rr],
                         columns=["einstieg", "fenster", "filter", "exit", "zufall", "n_A", "pf_A", "usd_A", "n_B", "pf_B", "usd_B"])
    E.to_pickle("nacht/r182.pkl"); print("Kombis:", len(E), flush=True)
