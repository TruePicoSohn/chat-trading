# Runde 144: KOMPLETTE Strategie-Bibliothek auf ECHTEN MNQ-Ticks 2026 (09:14-12:00 NY; Einstiege 09:30-11:30, flat 11:59).
# (Kopie von r143 fuer MNQ: Signale aus MNQ-1m (Futures, unangepasste Kurse), Lernzeit Jan-Mai, Pruefzeit Jun-Sep.)
# Einstiege wie r115: bib (ORB, Crabel, Stretch, ...), Kerzenmuster + Chartformationen (5/15/60/240m), Checkliste (neu84), Internet-Strategien und
# Indikatoren (neu87), neue Indikatoren (neu115: Turtle, Williams %R, PSAR, Heikin-Ashi, TTM-Squeeze, Hull, KAMA, Aroon, Vortex, ROC), ORB-Raster.
# Signale kommen aus BTC-1m (Binance, inkl. Volumen); Ausfuehrung auf MBT-Ticks: Einstieg erster Tick nach Kerzenschluss +1 Tick (nur wenn innerhalb 60 s),
# Stop-Abstand aus dem Signal, Stop-Fuellung erster Tick am Stop -1 Tick, Ziel nur wenn 1 Tick durch. Flat 16:59 NY. Je Strategie immer nur 1 Position.
# Filter: keiner / Trend>=2 / Trend>=3 (Richtung) / Staerke |Trend|>=3. Ausstiege: 1R, 2R, 3R, Trailing ab 1R mit 1R Abstand, bis Schluss.
# Lernzeit 2025, Pruefzeit 2026 (ungesehen), Muenzwurf-Kontrolle. MBT 0,50 $/Tick, 2 $ je Seite.
import sys, glob, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV, FEE = 0.25, 2.0, 1.24

@numba.njit(cache=True)
def sim(t, px, s_t, s_end, s_d, s_dist, crv, tr_start, tr_off, idx0):
    # t: UTC-ms aller MBT-Ticks (sortiert); je Signal: Zeit, Tagesende (UTC-ms), Richtung, Stop-Abstand; idx0 = erster Tick nach Signal
    n = len(t); res = np.full((len(s_t), 3), np.nan); frei = -1
    for q in range(len(s_t)):
        i = idx0[q]
        if i <= frei or i >= n: continue
        if t[i] - s_t[q] > 60000 or t[i] >= s_end[q]: continue
        d = s_d[q]; e = px[i] + d * TICK; dist = s_dist[q]; sl = e - d * dist
        tp = e + d * crv * dist if crv > 0 else 0.0; aktiv = False; best = e; j = i; aus = 0.0
        while j < n:
            p = px[j]
            if t[j] >= s_end[q]: aus = px[j - 1] - d * TICK; break
            if crv > 0 and d * (p - tp) >= TICK: aus = tp; break
            if tr_start > 0:
                if not aktiv and d * (p - e) >= tr_start * dist: aktiv = True; best = p
                elif aktiv:
                    if d == 1: best = max(best, p)
                    else: best = min(best, p)
            stp = sl
            if aktiv:
                if d == 1: stp = max(stp, best - tr_off * dist)
                else: stp = min(stp, best + tr_off * dist)
            if d * (p - stp) <= 0: aus = p - d * TICK; break
            j += 1
        if j >= n: j = n - 1; aus = px[j] - d * TICK
        res[q, 0] = ((aus - e) * d * 2.0 - 2.48); res[q, 1] = t[i]; res[q, 2] = dist
        frei = j
    return res

def ticks():
    T, P = [], []
    for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
        x = pd.read_parquet(f, columns=["t", "price"]); T.append(x.t.to_numpy(np.int64)); P.append(x.price.to_numpy(float))
    t = np.concatenate(T); p = np.concatenate(P); o = np.argsort(t, kind="stable"); t, p = t[o], p[o]
    k = np.r_[True, t[1:] != t[:-1]] | True; return t, p

def signale():
    import markt, scalp, bib, kerzen, chart, neu84, neu87, neu115
    import os; os.environ["ROH"] = "1"; m = "MNQ"; tick = markt.SPEC[m][0]
    d, S, ctx = bib.signale(m); R, B, r60, tt = bib.filter_minute(m, d, S, ctx); N = len(d); tcl = d.t.to_numpy() + 60; d["t_close"] = d.t + 60
    TFS = (5, 15, 60, 240)
    for tfm in TFS:
        k = bib.kerzen(d, tfm); tz = k.tz.to_numpy(); kc = k.c.to_numpy()
        for pn, (L_, S_, stl, sts) in kerzen.muster(*(k[x].to_numpy() for x in "ohlc"), tick).items():
            jj = np.flatnonzero(L_ | S_); dr_ = np.where(L_[jj], 1, -1)
            st_ = np.where(dr_ == 1, kc[jj] - stl[jj], sts[jj] - kc[jj]) + tick; jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"Kerze {pn} {tfm}m"] = (jm[ok], dr_[ok], st_[ok])
        for fn, lst in chart.formationen(*(k[x].to_numpy() for x in "ohlc"), tick).items():
            a = np.array(lst)
            if len(a) == 0: continue
            jj = a[:, 0].astype(int); jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"Chart {fn} {tfm}m"] = (jm[ok], a[ok, 1].astype(int), a[ok, 2])
    S.update(neu84.einstiege(d, tick, (5, 15))); S.update(neu87.einstiege(d)); S.update(neu87.indikatoren(d, tick, TFS)); S.update(neu115.indikatoren2(d, tick, TFS))
    for s0 in range(0, 1440, 60):
        for n_ in (15, 30, 60):
            try: a = scalp.orb(d, tick, s0, n_, 1, fenster=120)
            except ValueError: continue
            if len(a) >= 50: S[f"ORB-Raster {s0 // 60:02d}:00 {n_}m"] = (bib.auf_minute(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(int), a.stop.to_numpy())
    t0 = pd.Timestamp("2026-01-01", tz="UTC").timestamp(); tcl_ = d.t.to_numpy() + 60
    ny = pd.to_datetime(tcl_, unit="s", utc=True).tz_convert("America/New_York")
    ende = ny.normalize() + pd.Timedelta(hours=11, minutes=59)
    ende_ms = ((ende.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy(np.int64)
    OUT = {}
    for k_, (j, dr, st) in S.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float)
        ok = (j < N - 1) & np.isfinite(st) & (st >= 4.0) & (st <= 150.0)
        j, dr, st = j[ok], dr[ok], st[ok]; nm_ = ny.hour.to_numpy()[j] * 60 + ny.minute.to_numpy()[j]; ok = (tcl_[j] >= t0) & (nm_ >= 570) & (nm_ < 690); j, dr, st = j[ok], dr[ok], st[ok]
        if len(j) < 25: continue
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
        OUT[k_] = (tcl_[j] * 1000, ende_ms[j], dr, st, tt[j])
    return OUT

TK = None; SG = None
def init():
    global TK, SG; TK = ticks(); SG = pd.read_pickle("nacht/r144_signale.pkl")
FILTER = ["-", "Trend>=2", "Trend>=3", "Staerke>=3"]
EXITS = {"1R": (1.0, 0, 0), "2R": (2.0, 0, 0), "3R": (3.0, 0, 0), "Trail 1R/1R": (0.0, 1.0, 1.0), "bis Schluss": (0.0, 0, 0)}
def eval_(name):
    t, p = TK; st_, en, dr0, dist, tr = SG[name]; rows = []; rng = np.random.default_rng(abs(hash(name)) % 2**32)
    idx0 = np.searchsorted(t, st_, side="right").astype(np.int64); T26 = pd.Timestamp("2026-06-01", tz="UTC").timestamp() * 1000
    for zuf in (False, True):
        dr = rng.choice(np.array([-1, 1]), len(dr0)) if zuf else dr0
        for fn in FILTER:
            mk = np.ones(len(dr), bool) if fn == "-" else (dr * tr >= 2) if fn == "Trend>=2" else (dr * tr >= 3) if fn == "Trend>=3" else (np.abs(tr) >= 3)
            if mk.sum() < 20: continue
            for en_, (crv, trs, tro) in EXITS.items():
                r = sim(t, p, st_[mk], en[mk], dr[mk], dist[mk], crv, trs, tro, idx0[mk]); ok = ~np.isnan(r[:, 0]); u = r[ok, 0]; tt_ = r[ok, 1]
                a, b = u[tt_ < T26], u[tt_ >= T26]
                pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else (np.inf if len(x) else np.nan)
                rows.append(dict(einstieg=name, filter=fn, exit=en_, zufall=zuf, n_25=len(a), pf_25=pf(a), usd_25=a.sum(), n_26=len(b), pf_26=pf(b), usd_26=b.sum()))
    return rows

if __name__ == "__main__":
    import os
    if not os.path.exists("nacht/r144_signale.pkl"):
        SGx = signale(); pd.to_pickle(SGx, "nacht/r144_signale.pkl"); print("Einstiege:", len(SGx), flush=True)
    names = list(pd.read_pickle("nacht/r144_signale.pkl"))
    with Pool(4, initializer=init) as pool:
        E = pd.DataFrame([r for rr in pool.imap_unordered(eval_, names, chunksize=2) for r in rr])
    E.to_pickle("nacht/r144.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 55); F = lambda v: f"{v:.2f}"
    k = ["einstieg", "filter", "exit", "n_25", "pf_25", "usd_25", "n_26", "pf_26", "usd_26"]
    for zuf, g in E.groupby("zufall"):
        g = g[(g.n_25 >= 20) & (g.n_26 >= 15)]
        print(f"{'MUENZWURF' if zuf else 'ECHT     '}: Kombis {len(g)} | PF>1 Jan-Mai {(g.pf_25 > 1).mean():.0%} | PF>1 Jun-Sep {(g.pf_26 > 1).mean():.0%} | beide >1,2: {((g.pf_25 > 1.2) & (g.pf_26 > 1.2)).sum()}"
              f" | Jan-Mai PF>=1,3 -> Jun-Sep Median {g[g.pf_25 >= 1.3].pf_26.median():.2f} ({(g[g.pf_25 >= 1.3].pf_26 > 1).mean():.0%} > 1)")
    e = E[~E.zufall & (E.n_25 >= 20) & (E.n_26 >= 15)].copy(); e["beide"] = np.minimum(e.pf_25, e.pf_26)
    e["familie"] = e.einstieg.str.replace(r" \d+m$| 4h$", "", regex=True).str.replace(r"ORB-Raster \d\d:\d\d \d+m", "ORB-Raster", regex=True)
    z = E[E.zufall & (E.n_25 >= 20) & (E.n_26 >= 15)].copy(); z["familie"] = z.einstieg.str.replace(r" \d+m$| 4h$", "", regex=True).str.replace(r"ORB-Raster \d\d:\d\d \d+m", "ORB-Raster", regex=True)
    print("\n== Top 25 in der Lernzeit Jan-Mai und ihr Ergebnis Jun-Sep:"); print(e.sort_values("pf_25", ascending=False).head(25)[k].to_string(index=False, float_format=F))
    print("\n== Top 25 stabil in BEIDEN Jahren (schlechterer PF):"); print(e.sort_values("beide", ascending=False).head(25)[k].to_string(index=False, float_format=F))
    fam = e.groupby("familie").apply(lambda g: pd.Series({"kombis": len(g), "pf25": g.pf_25.median(), "pf26": g.pf_26.median(), "beide>1": ((g.pf_25 > 1) & (g.pf_26 > 1)).mean()})).reset_index()
    fz = z.groupby("familie").apply(lambda g: ((g.pf_25 > 1) & (g.pf_26 > 1)).mean()).rename("beide>1_zufall").reset_index()
    fam = fam.merge(fz, on="familie", how="left"); fam["vorsprung"] = fam["beide>1"] - fam["beide>1_zufall"]
    print("\n== Familien mit dem groessten Vorsprung vor dem Muenzwurf (Anteil Kombis mit PF>1 in beiden Jahren):")
    print(fam[fam.kombis >= 8].sort_values("vorsprung", ascending=False).head(20).to_string(index=False, float_format=F))
