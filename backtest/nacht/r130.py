# Runde 130: Nur die EINSTELLUNGEN des Pine-Skripts "MNQ ORB Trend Trail" optimieren, auf ECHTEN MNQ-Ticks 2026 (09:14-12:00 NY).
# Stellschrauben wie im Pine: Box (von/bis), Signal-Kerze, Trendfilter, Trailing-Start/-Abstand, CRV-Ziel, max. Trades/Tag, Einstieg bis, max. Stop-Weite.
# Stop immer 1 Tick hinter der anderen Box-Seite (wie im Pine). Flat 11:59 (Datenende). 1 MNQ, 1,24 $ je Seite, 1 Tick Schlupf bei Market/Stop.
# Lernzeit Jan-Apr, Pruefzeit ab Mai (ungesehen). Aufruf: python nacht/r130.py
import sys, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import r129
TICK, PV, FEE = 0.25, 2.0, 1.24

@numba.njit(cache=True)
def tag_sim(tm, px, trend_min, trend_v, orb_a, orb_b, ein_ende, ende, tf_ms, max_n, tmin, crv, tr_start, tr_off, max_risk):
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
            if pos != 0: res.append((t_e, t, pos, e, p - pos * TICK)); pos = 0
            break
        if pos != 0:
            if crv > 0 and pos * (p - ziel) >= TICK:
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
                    res.append((t_e, t, pos, e, p - pos * TICK)); pos = 0
        if pos == 0 and anz < max_n and t < ein_ende and i + 1 < n and (tm[i + 1] // tf_ms) != (t // tf_ms) and tm[i + 1] < ende:
            d = 0
            if p > oH: d = 1
            elif p < oL: d = -1
            if d != 0 and tmin > 0:
                while k + 1 < len(trend_min) and trend_min[k + 1] <= t // 60000: k += 1
                if d * trend_v[k] < tmin: d = 0
            if d != 0:
                e = px[i + 1] + d * TICK
                stp0 = (oL - TICK) if d == 1 else (oH + TICK)
                risk = d * (e - stp0)
                if risk <= max_risk:                 # wie Pine: Trade auslassen, wenn Stop zu weit; zaehlt trotzdem als Trade des Tages
                    ziel = e + d * crv * risk
                    pos = d; best = e; aktiv = False; t_e = tm[i + 1]
                anz += 1
        i += 1
    return res

TAGE = None
def init():
    global TAGE; TAGE = r129.lade()

def eval_(par):
    (bv, bb), tf, tmin, max_n, (trs, tro), crv, ein, mr = par
    rows = []
    for tag, tm, px, trm, trv in TAGE:
        for r in tag_sim(tm, px, trm, trv, bv * 60000, bb * 60000, ein * 60000, 719 * 60000, tf * 60000, max_n, tmin, crv, trs, tro, mr):
            rows.append((tag, (r[4] - r[3]) * r[2] * PV - 2 * FEE))
    if not rows: return None
    T = pd.DataFrame(rows, columns=["tag", "usd"])
    out = dict(box=f"{bv // 60:02d}:{bv % 60:02d}-{bb // 60:02d}:{bb % 60:02d}", sig=tf, trend=tmin, max_tag=max_n, trail=("aus" if trs == 0 else f"{trs:.0f}/{tro:.0f}"), crv=crv,
               ein_bis=f"{ein // 60:02d}:{ein % 60:02d}", max_stop=mr)
    for nm, x in (("lern", T[T.tag < "2026-05-01"]), ("pruef", T[T.tag >= "2026-05-01"])):
        u = x.usd.to_numpy(); v = -u[u < 0].sum(); t = x.groupby("tag").usd.sum(); eq = t.cumsum()
        out.update({f"n_{nm}": len(u), f"pf_{nm}": (u[u > 0].sum() / v) if v > 0 else np.inf, f"usd_{nm}": u.sum(), f"dd_{nm}": (eq - eq.cummax()).min() if len(t) else 0.0})
    return out

if __name__ == "__main__":
    BOX = [(555, 570), (570, 585), (570, 600)]
    grid = list(itertools.product(BOX, (1, 3, 5), (2, 3), (1, 3), [(0.0, 0.0), (10.0, 5.0), (20.0, 10.0), (30.0, 15.0), (40.0, 20.0)], (0.0, 2.0, 3.0), (630, 690), (80.0, 120.0)))
    print("Varianten:", len(grid), flush=True)
    with Pool(4, initializer=init) as p:
        res = [r for r in p.imap_unordered(eval_, grid, chunksize=4) if r]
    E = pd.DataFrame(res); E.to_pickle("nacht/r130.pkl")
    tage = sorted({t[0] for t in r129.lade()}) if False else None
    pd.set_option("display.width", 260); F = lambda v: f"{v:.2f}"
    ok = E[(E.n_lern >= 30) & (E.n_pruef >= 10)]
    print(f"\n== Varianten mit genug Trades: {len(ok)} | PF > 1 in Lernzeit: {(ok.pf_lern > 1).mean():.0%} | PF > 1 in Pruefzeit: {(ok.pf_pruef > 1).mean():.0%}")
    print("\n== Top 15 nach PF in der LERNZEIT (Jan-Apr) und ihr Ergebnis in der PRUEFZEIT (ab Mai, ungesehen):")
    print(ok.sort_values("pf_lern", ascending=False).head(15).to_string(index=False, float_format=F))
    print("\n== Top 15 nach Gewinn in der Lernzeit:")
    print(ok.sort_values("usd_lern", ascending=False).head(15).to_string(index=False, float_format=F))
    print("\n== Median PF Pruefzeit je Einstellung (robuste Richtung):")
    for k in ("box", "sig", "trend", "max_tag", "trail", "crv", "ein_bis", "max_stop"):
        print("  ", k, ok.groupby(k).pf_pruef.median().round(2).to_dict(), "| Lernzeit", ok.groupby(k).pf_lern.median().round(2).to_dict())
    ok = ok.assign(beide=np.minimum(ok.pf_lern, ok.pf_pruef))
    print("\n== Top 10 nach dem SCHLECHTEREN der beiden PF (stabil in beiden Zeiten):")
    print(ok.sort_values("beide", ascending=False).head(10).to_string(index=False, float_format=F))
