# Runde 129: ORB auf MNQ mit ECHTEN TICKS optimieren (2026, 09:14-12:00 NY). Auswahl NUR auf Jan-Mai (Lernzeit), Pruefung auf Jun-Sep (ungesehen).
# Raster: Box 09:15/09:30 | Signal-Kerze 1/3/5 min | max. Trades je Tag 1/3 | Trendfilter aus/Trend>=2/Trend>=3 (bib, Minute des Signals)
# | Stop: 20 Pkt / 40 Pkt / andere Box-Seite | Ziel: 20/40 Pkt / 1R/2R/3R (bei Box-Stop) / keins | Trailing: aus / Start 5,10,20 mit Abstand 5,10.
# Fuellung: Market = naechster Tick + 1 Tick; Stop/Trail: erster Tick am Stop, Fuellung dieser Tick - 1 Tick; Ziel: Limit, nur wenn 1 Tick durchgehandelt.
# 1 MNQ, 1,24 $ je Seite (Ergebnis in Punkten und $/Kontrakt). Schluss 11:59 (Datenende).
import sys, glob, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV, FEE = 0.25, 2.0, 1.24

@numba.njit(cache=True)
def tag_sim(tm, px, trend_min, trend_v, orb_a, orb_b, ende, tf_ms, max_n, tmin, sl_mode, sl_pkt, tp_mode, tp_v, tr_start, tr_off):
    # sl_mode 0 = feste Punkte, 1 = andere Box-Seite; tp_mode 0 = keins, 1 = feste Punkte, 2 = R-Vielfaches; tr_start <= 0 = kein Trailing
    n = len(tm); res = []
    oH = -1e18; oL = 1e18; hat = False
    for i in range(n):
        if tm[i] >= orb_a and tm[i] < orb_b:
            hat = True; oH = max(oH, px[i]); oL = min(oL, px[i])
    if not hat: return res
    pos = 0; e = 0.0; best = 0.0; aktiv = False; t_e = 0; anz = 0; stp0 = 0.0; ziel = 0.0; risk = 0.0
    i = 0; k = 0
    while i < n and tm[i] < orb_b: i += 1
    while i < n:
        t = tm[i]; p = px[i]
        if t >= ende:
            if pos != 0: res.append((t_e, t, pos, e, p - pos * TICK, 3.0, risk)); pos = 0
            break
        if pos != 0:
            if tp_mode > 0 and pos * (p - ziel) >= TICK:
                res.append((t_e, t, pos, e, ziel, 0.0, risk)); pos = 0
            else:
                if tr_start > 0:
                    if not aktiv and pos * (p - e) >= tr_start: aktiv = True; best = p
                    elif aktiv:
                        if pos == 1: best = max(best, p)
                        else: best = min(best, p)
                stp = stp0
                if aktiv:
                    if pos == 1: stp = max(stp, best - tr_off)
                    else: stp = min(stp, best + tr_off)
                if pos * (p - stp) <= 0:
                    res.append((t_e, t, pos, e, p - pos * TICK, 2.0 if (aktiv and stp != stp0) else 1.0, risk)); pos = 0
        if pos == 0 and anz < max_n and i + 1 < n and (tm[i + 1] // tf_ms) != (t // tf_ms) and tm[i + 1] < ende:
            d = 0
            if p > oH: d = 1
            elif p < oL: d = -1
            if d != 0 and tmin > 0:
                while k + 1 < len(trend_min) and trend_min[k + 1] <= t // 60000: k += 1
                if d * trend_v[k] < tmin: d = 0
            if d != 0:
                e = px[i + 1] + d * TICK
                if sl_mode == 1: stp0 = (oL - TICK) if d == 1 else (oH + TICK)
                else: stp0 = e - d * sl_pkt
                risk = d * (e - stp0)
                if risk >= 2.0:
                    if tp_mode == 1: ziel = e + d * tp_v
                    elif tp_mode == 2: ziel = e + d * tp_v * risk
                    pos = d; best = e; aktiv = False; t_e = tm[i + 1]; anz += 1
        i += 1
    return res

def lade():
    import bib
    d, S, ctx = bib.signale("MNQ"); R, B, r60, tt = bib.filter_minute("MNQ", d, S, ctx)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["m"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
    tr = {k: (g.m.to_numpy(np.int64), g.tt.to_numpy(float)) for k, g in d[d.tag >= "2026-01-01"].groupby("tag")}
    tage = []
    for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
        tag = f[-18:-8]
        if tag not in tr: continue
        x = pd.read_parquet(f, columns=["t", "price"])
        ny = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
        ms = ((ny.dt.hour * 60 + ny.dt.minute) * 60 + ny.dt.second) * 1000 + (x.t % 1000)
        tage.append((tag, ms.to_numpy(np.int64), x.price.to_numpy(float), tr[tag][0], tr[tag][1]))
    return tage

def lauf(tage, orb, tf, max_n, tmin, sl_mode, sl_pkt, tp_mode, tp_v, tr_start, tr_off):
    rows = []
    for tag, tm, px, trm, trv in tage:
        for r in tag_sim(tm, px, trm, trv, orb * 60000, (orb + 15) * 60000, 719 * 60000, tf * 60000, max_n, tmin, sl_mode, sl_pkt, tp_mode, tp_v, tr_start, tr_off):
            rows.append((tag,) + tuple(r))
    T = pd.DataFrame(rows, columns=["tag", "t_ein", "t_aus", "dir", "ein", "aus", "grund", "risk"])
    T["pkt"] = (T.aus - T.ein) * T.dir; T["usd"] = T.pkt * PV - 2 * FEE; return T

def kennz(T):
    if len(T) == 0: return dict(n=0, pf=np.nan, usd=0.0, treffer=np.nan)
    u = T.usd.to_numpy(); v = -u[u < 0].sum()
    return dict(n=len(T), pf=(u[u > 0].sum() / v) if v > 0 else np.inf, usd=u.sum(), treffer=float(np.mean(u > 0)))

if __name__ == "__main__":
    tage = lade(); print("Tage:", len(tage), tage[0][0], "-", tage[-1][0], flush=True)
    STOPS = [(0, 20.0), (0, 40.0), (1, 0.0)]
    ZIELE = {0: [(0, 0.0), (1, 20.0), (1, 40.0)], 1: [(0, 0.0), (2, 1.0), (2, 2.0), (2, 3.0)]}
    TRAIL = [(0.0, 0.0), (5.0, 5.0), (10.0, 5.0), (10.0, 10.0), (20.0, 10.0)]
    rows = []
    for orb, tf, max_n, tmin, (slm, slp), (trs, tro) in itertools.product((555, 570), (1, 3, 5), (1, 3), (0, 2, 3), STOPS, TRAIL):
        for tpm, tpv in ZIELE[slm]:
            T = lauf(tage, orb, tf, max_n, tmin, slm, slp, tpm, tpv, trs, tro)
            a = kennz(T[T.tag < "2026-06-01"]); b = kennz(T[T.tag >= "2026-06-01"])
            rows.append(dict(box=f"{orb // 60:02d}:{orb % 60:02d}", tf=tf, max_n=max_n, trend=tmin, stop="Box" if slm else f"{slp:.0f}", ziel=("-" if tpm == 0 else (f"{tpv:.0f}P" if tpm == 1 else f"{tpv:.0f}R")),
                             trail=("-" if trs == 0 else f"{trs:.0f}/{tro:.0f}"), n_ein=a["n"], pf_ein=a["pf"], usd_ein=a["usd"], n_aus=b["n"], pf_aus=b["pf"], usd_aus=b["usd"], treffer_aus=b["treffer"]))
        print(orb, tf, max_n, tmin, slm, slp, trs, len(rows), flush=True)
    E = pd.DataFrame(rows); E.to_pickle("nacht/r129.pkl")
    pd.set_option("display.width", 250); F = lambda v: f"{v:.2f}"
    ok = E[(E.n_ein >= 40)]
    print("\n== Top 20 nach PF Jan-Mai (Lernzeit, >= 40 Trades) und ihr Ergebnis Jun-Sep (ungesehen):")
    print(ok.sort_values("pf_ein", ascending=False).head(20).to_string(index=False, float_format=F))
    print("\n== Anteil Varianten mit PF > 1 in Jun-Sep, je nachdem ob Jan-Mai PF > 1,2:", round((ok[ok.pf_ein > 1.2].pf_aus > 1).mean(), 2), "vs alle:", round((ok.pf_aus > 1).mean(), 2))
    print("\n== Die ChatGPT-Einstellung (Stop 20, Ziel 20P, Trail 1,5/1) zum Vergleich: siehe r128.")
