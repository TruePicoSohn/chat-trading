# Runde 137: ORB + Trend + Trailing auf BITCOIN mit ECHTEN TICKS (CME Micro Bitcoin MBT, Databento-Trades, 2025-01 bis 2026-09).
# MBT: 0,1 BTC, Tick 5 $, 0,50 $ je Tick; Gebuehr 2,00 $ je Kontrakt und Seite (Annahme). Trend aus BTC-1m (Binance) wie im bisherigen BTC-Test.
# Raster: Box-Start (NY) 03:00/08:00/08:30/09:15/09:30/10:00, Box-Laenge 15/30, Signal-Kerze 1/3/5/15, Trend 0/2/3, max. Trades/Tag 1/3,
# Trailing aus+Ziel 2R / 100/50 / 200/100 / 400/200 / 800/400 (Punkte = $ BTC-Kurs). Stop 1 Tick hinter der anderen Box-Seite, max. Stop 3000.
# Einstieg bis 4 h nach Box-Ende, flat 15:59 NY. Lernzeit 2025, Pruefzeit 2026 (ungesehen).
import sys, glob, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV, FEE = 5.0, 0.1, 2.0

@numba.njit(cache=True)
def tag_sim(tm, px, trend_min, trend_v, orb_a, orb_b, ein_ende, ende, tf_ms, max_n, tmin, crv, tr_start, tr_off, max_risk, tick):
    n = len(tm); res = []
    oH = -1e18; oL = 1e18; hat = False
    for i in range(n):
        if tm[i] >= orb_a and tm[i] < orb_b:
            hat = True; oH = max(oH, px[i]); oL = min(oL, px[i])
    if not hat: return res
    pos = 0; e = 0.0; best = 0.0; aktiv = False; t_e = 0; anz = 0; stp0 = 0.0; ziel = 0.0
    i = 0; k = 0
    while i < n and tm[i] < orb_b: i += 1
    while i < n:
        t = tm[i]; p = px[i]
        if t >= ende:
            if pos != 0: res.append((t_e, t, pos, e, p - pos * tick)); pos = 0
            break
        if pos != 0:
            if crv > 0 and pos * (p - ziel) >= tick:
                res.append((t_e, t, pos, e, ziel)); pos = 0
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
                    res.append((t_e, t, pos, e, p - pos * tick)); pos = 0
        if pos == 0 and anz < max_n and t < ein_ende and i + 1 < n and (tm[i + 1] // tf_ms) != (t // tf_ms) and tm[i + 1] < ende:
            d = 0
            if p > oH: d = 1
            elif p < oL: d = -1
            if d != 0 and tmin > 0:
                while k + 1 < len(trend_min) and trend_min[k + 1] <= t // 60000: k += 1
                if d * trend_v[k] < tmin: d = 0
            if d != 0:
                e = px[i + 1] + d * tick
                stp0 = (oL - tick) if d == 1 else (oH + tick)
                risk = d * (e - stp0)
                if risk <= max_risk:
                    ziel = e + d * crv * risk
                    pos = d; best = e; aktiv = False; t_e = tm[i + 1]
                anz += 1
        i += 1
    return res

TAGE = None
def lade():
    import bib
    d, S, ctx = bib.signale("BTC"); R, B, r60, tt = bib.filter_minute("BTC", d, S, ctx)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["m"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
    tr = {k: (g.m.to_numpy(np.int64), g.tt.to_numpy(float)) for k, g in d[d.tag >= "2025-01-01"].groupby("tag")}
    tage = []
    for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
        tag = f[-18:-8]
        if tag not in tr: continue
        x = pd.read_parquet(f, columns=["t", "price"])
        ny = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
        x = x[ny.dt.strftime("%Y-%m-%d") == tag]; ny = ny[ny.dt.strftime("%Y-%m-%d") == tag]
        ms = ((ny.dt.hour * 60 + ny.dt.minute) * 60 + ny.dt.second) * 1000 + (x.t % 1000)
        o = np.argsort(ms.to_numpy(np.int64), kind="stable")
        tage.append((tag, ms.to_numpy(np.int64)[o], x.price.to_numpy(float)[o], tr[tag][0], tr[tag][1]))
    return tage
def init():
    global TAGE; TAGE = lade()

def eval_(par):
    bv, bl, tf, tmin, mx, (crv, trs, tro) = par
    rows = []
    for tag, tm, px, trm, trv in TAGE:
        for r in tag_sim(tm, px, trm, trv, bv * 60000, (bv + bl) * 60000, (bv + bl + 240) * 60000, 959 * 60000, tf * 60000, mx, tmin, crv, trs, tro, 3000.0, TICK):
            rows.append((tag, (r[4] - r[3]) * r[2] * PV - 2 * FEE))
    if not rows: return None
    T = pd.DataFrame(rows, columns=["tag", "usd"])
    out = dict(box=f"{bv // 60:02d}:{bv % 60:02d}+{bl}", sig=tf, trend=tmin, max_tag=mx, exit=(f"Trail {trs:.0f}/{tro:.0f}" if trs else f"Ziel {crv:.0f}R"))
    for nm, x in (("25", T[T.tag < "2026-01-01"]), ("26", T[T.tag >= "2026-01-01"])):
        u = x.usd.to_numpy(); v = -u[u < 0].sum(); t = x.groupby("tag").usd.sum(); eq = t.cumsum()
        out.update({f"n_{nm}": len(u), f"treffer_{nm}": float(np.mean(u > 0)) if len(u) else np.nan, f"pf_{nm}": (u[u > 0].sum() / v) if v > 0 else np.inf, f"usd_{nm}": u.sum(), f"dd_{nm}": (eq - eq.cummax()).min() if len(t) else 0.0})
    return out

if __name__ == "__main__":
    grid = list(itertools.product((180, 480, 510, 555, 570, 600), (15, 30), (1, 3, 5, 15), (0, 2, 3), (1, 3),
                                  [(2.0, 0.0, 0.0), (0.0, 100.0, 50.0), (0.0, 200.0, 100.0), (0.0, 400.0, 200.0), (0.0, 800.0, 400.0)]))
    print("Varianten:", len(grid), flush=True)
    with Pool(4, initializer=init) as p:
        res = [r for r in p.imap_unordered(eval_, grid, chunksize=8) if r]
    E = pd.DataFrame(res); E.to_pickle("nacht/r137.pkl"); pd.set_option("display.width", 260); F = lambda v: f"{v:.2f}"
    ok = E[(E.n_25 >= 40) & (E.n_26 >= 25)]
    print(f"\n== Varianten mit genug Trades: {len(ok)} | PF > 1 in 2025: {(ok.pf_25 > 1).mean():.0%} | in 2026: {(ok.pf_26 > 1).mean():.0%} | beide: {((ok.pf_25 > 1) & (ok.pf_26 > 1)).mean():.0%}")
    print("\n== Top 15 nach PF 2025 (Lernzeit) und ihr Ergebnis 2026 (ungesehen):")
    print(ok.sort_values("pf_25", ascending=False).head(15).to_string(index=False, float_format=F))
    ok = ok.assign(beide=np.minimum(ok.pf_25, ok.pf_26))
    print("\n== Top 15 nach dem SCHLECHTEREN PF der beiden Jahre:")
    print(ok.sort_values("beide", ascending=False).head(15).to_string(index=False, float_format=F))
    print("\n== Median PF 2026 je Einstellung (Lernzeit 2025 in Klammern):")
    for k in ("box", "sig", "trend", "max_tag", "exit"):
        print("  ", k, {a: f"{b:.2f} ({c:.2f})" for (a, b), c in zip(ok.groupby(k).pf_26.median().items(), ok.groupby(k).pf_25.median().values)})
