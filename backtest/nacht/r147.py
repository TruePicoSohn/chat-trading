# Runde 147: "ALLES" - komplette Strategie-Bibliothek + Volumenprofil-Einstiege, Einstieg auf kleinen Zeitebenen (1/3/5/15m) und
# Kontext-Filter von hoeheren Zeitebenen (15m/60m/240m-Trend, Trend-Score, VWAP, Vortag, Wochen-Volumenprofil, relatives Volumen, Volatilitaet, Tageszeit).
# Maerkte: MNQ (CME 1m, 09/2021-09/2026) und BTC (Binance 1m mit Volumen, Ausfuehrung wie MBT: 5 $-Tick, 0,10 $/Pkt, 4 $ Gebuehr).
# Ausfuehrung auf 1m-Kerzen: Einstieg naechste Eroeffnung +1 Tick, Stop zuerst (Luecke -> Eroeffnung), Ziel nur wenn 1 Tick durch, Trailing wirkt erst ab
# der naechsten Kerze, flat 16:10 NY. Immer nur 1 Position je Kombination.
# DREI Zeitraeume gegen Overfitting: A = Lernzeit bis 2023, B = Pruefung 2024-2025, C = 2026 (Endpruefung, wird NICHT zur Auswahl benutzt).
# Kontrolle: dieselbe Pipeline mit Muenzwurf-Richtung.
import sys, os, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
MK = os.environ.get("MARKT", "MNQ")
SPEC = {"MNQ": (0.25, 2.0, 2.48, 4.0, 150.0), "BTC": (5.0, 0.1, 4.0, None, None)}
SPEC.update({"ES": (0.25, 5.0, 2.48, 0.83, 31.2), "MGC": (0.1, 10.0, 2.48, 0.34, 12.6), "MCL": (0.01, 100.0, 2.48, 0.03, 1.05)})   # Runde 259: Mikros MES/MGC/MCL, Stop-Grenzen wie MNQ 4-150 Pkt skaliert
RTHW = {"MGC": (500, 795), "MCL": (540, 855)}.get(MK, (570, 945))                                                          # Runde 259: Markt-RTH

@numba.njit(cache=True)
def simb(t, o, h, l, c, nm, sj, sdr, sdist, crv, trs, tro, tick, pv, fee):
    N = len(t); res = np.full((len(sj), 2), np.nan); frei = -1
    for q in range(len(sj)):
        i = sj[q] + 1
        if i >= N or i <= frei: continue
        if nm[i] >= 970 and nm[i] < 1080: continue
        if t[i] - t[i - 1] > 300: continue
        d = sdr[q]; dist = sdist[q]; e = o[i] + d * tick; sl = e - d * dist; stp = sl
        tp = e + d * crv * dist if crv > 0 else 0.0; akt = False; best = e; m = i; aus = np.nan
        while m < N:
            if m > i and t[m] - t[m - 1] > 3600: aus = c[m - 1] - d * tick; m -= 1; break
            if nm[m] >= 970 and nm[m] < 1080: aus = o[m] - d * tick; break
            if d == 1 and l[m] <= stp: aus = min(o[m], stp) - tick; break
            if d == -1 and h[m] >= stp: aus = max(o[m], stp) + tick; break
            if crv > 0 and ((d == 1 and h[m] >= tp + tick) or (d == -1 and l[m] <= tp - tick)): aus = tp; break
            if trs > 0:
                ex = h[m] if d == 1 else l[m]
                if not akt and (ex - e) * d >= trs * dist: akt = True; best = ex
                if akt:
                    best = max(best, ex) if d == 1 else min(best, ex)
                    stp = max(sl, best - tro * dist) if d == 1 else min(sl, best + tro * dist)
            m += 1
        if np.isnan(aus): break
        res[q, 0] = (aus - e) * d * pv - fee; res[q, 1] = t[i]; frei = m
    return res

def vorbereiten():
    import markt, scalp, bib, kerzen, chart, neu84, neu87, neu115, r146
    os.environ.pop("ROH", None)
    tick = markt.SPEC[MK][0]; TFS = (1, 3, 5, 15, 60, 240)
    d, S, ctx = bib.signale(MK); R, B, r60, tt = bib.filter_minute(MK, d, S, ctx); N = len(d); tcl = d.t.to_numpy() + 60; d["t_close"] = d.t + 60
    for tfm in TFS:
        k = bib.kerzen(d, tfm); tz = k.tz.to_numpy(); kc = k.c.to_numpy()
        for pn, (L_, S_, stl, sts) in kerzen.muster(*(k[x].to_numpy() for x in "ohlc"), tick).items():
            jj = np.flatnonzero(L_ | S_); dr_ = np.where(L_[jj], 1, -1)
            st_ = np.where(dr_ == 1, kc[jj] - stl[jj], sts[jj] - kc[jj]) + tick; jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"Kerze {pn} {tfm}m"] = (jm[ok], dr_[ok], st_[ok])
        if tfm >= 5:
            for fn, lst in chart.formationen(*(k[x].to_numpy() for x in "ohlc"), tick).items():
                a = np.array(lst)
                if len(a) == 0: continue
                jj = a[:, 0].astype(int); jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"Chart {fn} {tfm}m"] = (jm[ok], a[ok, 1].astype(int), a[ok, 2])
    S.update(neu84.einstiege(d, tick, (1, 3, 5, 15))); S.update(neu87.einstiege(d)); S.update(neu87.indikatoren(d, tick, TFS)); S.update(neu115.indikatoren2(d, tick, TFS))
    for s0 in range(0, 1440, 60):
        for n_ in (15, 30, 60):
            try: a = scalp.orb(d, tick, s0, n_, 1, fenster=120)
            except ValueError: continue
            if len(a) >= 50: S[f"ORB-Raster {s0 // 60:02d}:00 {n_}m"] = (bib.auf_minute(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(int), a.stop.to_numpy())
    # Volumenprofil-Einstiege (r146, korrektes HL-Profil) - Vorwoche und Vortag
    dv = d.copy(); dv["sym"] = "x"; PW = None
    for art in ("Woche", "Tag"):
        P = r146.levels(dv, art, "HL"); PW = P if art == "Woche" else PW
        X = pd.DataFrame(r146.signale(dv, P, tick), columns=["strat", "lvl", "j", "dr", "stop", "z"])
        for (st, lv), g in X.groupby(["strat", "lvl"]): S[f"VP {art} {st} {lv}"] = (g.j.to_numpy(), g.dr.to_numpy(), g.stop.to_numpy())
    # Filter: Richtungsfilter (+1/-1 je Minute) und Ja/Nein-Filter
    F = {"-": None}
    for k_ in ("Trend >= 2 (Wert)", "15m-EMA20", "60m-EMA20", "240m-SMA50", "VWAP-Seite", "Vortagesschluss-Seite"): F["R:" + k_] = R[k_]
    F["R:Trend >= 3 (Wert)"] = np.where(np.abs(tt) >= 3, tt, 0)
    F["R:Wochen-POC-Seite"] = np.sign(d.c.to_numpy() - PW[:, 0])
    c = d.c.to_numpy(); F["B:Staerke |Trend|>=3"] = np.abs(tt) >= 3
    F["B:ausserhalb Wochen-VA"] = (c > PW[:, 1]) | (c < PW[:, 2]); F["B:innerhalb Wochen-VA"] = (c <= PW[:, 1]) & (c >= PW[:, 2])
    v15 = pd.Series(d.v.to_numpy(float)).rolling(15, min_periods=5).sum()
    ref = v15.groupby(d.nymin.to_numpy()).transform(lambda s: s.shift().rolling(20, min_periods=10).mean())
    F["B:hohes Volumen (>1,5x)"] = (v15 > 1.5 * ref).to_numpy(); F["B:niedriges Volumen (<0,7x)"] = (v15 < 0.7 * ref).to_numpy()
    F["B:Volatil (ATR>Median)"] = B["Volatil (ATR > 60-Tage-Median)"]; F["B:ruhiger Vortag"] = B["ruhiger Vortag"]
    nm = d.nymin.to_numpy(); F["B:Vormittag 09:30-11:30"] = (nm >= 570) & (nm < 690); F["B:Nachmittag 13:00-15:45"] = (nm >= 780) & (nm < 945)
    tk, pv, fee, smin, smax = SPEC[MK]; px = d.c.to_numpy()
    OUT = {}
    for k_, (j, dr, st) in S.items():
        j = np.asarray(j, np.int64); dr = np.asarray(dr, np.int64); st = np.asarray(st, float)
        ok = (j >= 0) & (j < N - 1) & np.isfinite(st) & (dr != 0)
        j, dr, st = j[ok], dr[ok], st[ok]
        lo, hi = (smin, smax) if smin else (px[j] * 0.0005, px[j] * 0.02)
        ok = (st >= lo) & (st <= hi) & (((nm[j] >= 570) & (nm[j] < 945)) | (nm[j] >= 1080) | (nm[j] < 570))
        j, dr, st = j[ok], dr[ok], st[ok]
        if len(j) < 100: continue
        o_ = np.argsort(j, kind="stable"); OUT[k_] = (j[o_], dr[o_], st[o_])
    bars = {x: d[x].to_numpy() for x in ("t", "o", "h", "l", "c")}; bars["nm"] = nm.astype(np.int64)
    bars["jahr"] = pd.to_datetime(d.t, unit="s").dt.year.to_numpy()
    return OUT, F, bars

G = None
def init():
    global G; G = pd.read_pickle(f"nacht/r147_{MK}.pkl")
EXITS = {"1R": (1.0, 0, 0), "2R": (2.0, 0, 0), "3R": (3.0, 0, 0), "Trail 1R/1R": (0.0, 1.0, 1.0), "bis 16:10": (0.0, 0, 0)}
def pf(x): return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else (np.inf if len(x) else np.nan)
def eval_(name):
    S, F, b = G; j0, dr0, st0 = S[name]; tk, pv, fee = SPEC[MK][:3]; rows = []; rng = np.random.default_rng(abs(hash(name)) % 2**32)
    nm = b["nm"]; rth = (nm[j0] >= RTHW[0]) & (nm[j0] < RTHW[1])
    for zuf in (False, True):
        dr = rng.choice(np.array([-1, 1]), len(dr0)) if zuf else dr0
        for fen in ("RTH", "ganzer Tag"):
            for fn, fa in F.items():
                mk = rth.copy() if fen == "RTH" else np.ones(len(j0), bool)
                if fa is not None: mk &= (fa[j0] * dr > 0) if fn.startswith("R:") else fa[j0]
                if mk.sum() < 60: continue
                for en, (crv, trs, tro) in EXITS.items():
                    r = simb(b["t"], b["o"], b["h"], b["l"], b["c"], nm, j0[mk], dr[mk], st0[mk], crv, trs, tro, tk, pv, fee)
                    ok = ~np.isnan(r[:, 0]); u = r[ok, 0]; y = pd.to_datetime(r[ok, 1], unit="s").year.to_numpy()
                    A, B_, C = u[y <= 2023], u[(y >= 2024) & (y <= 2025)], u[y >= 2026]
                    rows.append((name, fen, fn, en, zuf, len(A), pf(A), A.sum(), len(B_), pf(B_), B_.sum(), len(C), pf(C), C.sum()))
    return rows

if __name__ == "__main__":
    if not os.path.exists(f"nacht/r147_{MK}.pkl"):
        pd.to_pickle(vorbereiten(), f"nacht/r147_{MK}.pkl")
    names = list(pd.read_pickle(f"nacht/r147_{MK}.pkl")[0]); print(MK, "Einstiege:", len(names), flush=True)
    with Pool(4, initializer=init) as pool:
        E = pd.DataFrame([r for rr in pool.imap_unordered(eval_, names, chunksize=4) for r in rr],
                         columns=["einstieg", "fenster", "filter", "exit", "zufall", "n_A", "pf_A", "usd_A", "n_B", "pf_B", "usd_B", "n_C", "pf_C", "usd_C"])
    E.to_pickle(f"nacht/r147_{MK}_erg.pkl"); print("Kombis:", len(E), flush=True)
