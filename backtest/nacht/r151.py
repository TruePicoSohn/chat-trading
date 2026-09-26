# Runde 151: Kalender-Effekte (Forschungs-Hypothesen) auf MNQ + ES-Gegenprobe. Long/Short 09:35-15:59 (oder Varianten), Stop x * ATR.
# H11 Vor Feiertag (Tag vor einem Wochentag ohne Handel), H12 Verfallstag (3. Freitag), H13 Wochentag, H9x Monatswechsel-Varianten (Plateau-Pruefung).
# Auswahl nur nach A (bis 2023), dann B (2024-25), C (2026). Vergleich: gleiche Richtung an allen uebrigen Tagen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, r150
from r150 import S_, sim, SP
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
def basis(m):
    d = r150.tagesdaten(m); sm = d.sm.to_numpy(); rth = (sm >= S_(930)) & (sm < S_(1600))
    g = d[rth].groupby("day"); R = pd.DataFrame({"H": g.h.max(), "L": g.l.min()}); R["atr"] = (R.H - R.L).rolling(14).mean().shift()
    first = pd.Series(np.arange(len(d))).groupby(d.day.to_numpy()).first()
    R["dt"] = pd.to_datetime(d.groupby("day").tag.first().reindex(R.index).to_numpy(), unit="D")
    R = R[R.dt.dt.dayofweek < 5].dropna()
    alle = pd.bdate_range(R.dt.min(), R.dt.max()); frei = set(alle) - set(R.dt)
    R["vorFeiertag"] = [(t + pd.offsets.BDay(1)) in frei for t in R.dt]
    R["wd"] = R.dt.dt.dayofweek; R["opex"] = (R.wd == 4) & (R.dt.dt.day >= 15) & (R.dt.dt.day <= 21)
    mon = R.dt.dt.to_period("M"); s = pd.Series(0, index=R.index); R["pos"] = s.groupby(mon.to_numpy()).cumcount().to_numpy(); R["rev"] = s.groupby(mon.to_numpy()).cumcount(ascending=False).to_numpy()
    arr = (d.t.to_numpy(np.int64), *(d[x].to_numpy() for x in "ohlc"), sm.astype(np.int64), d.day.to_numpy(np.int64))
    def jidx(t):   # Signal-Kerze: erste Kerze mit sm >= t (Einstieg naechste Minute)
        k = d[sm == t].groupby("day").apply(lambda x: x.index[0]); return R.index.map(k)
    return d, R, arr, jidx
def lauf(m, R, arr, j, mask, dr, stopf, ex):
    tick, pv, fee = SP[m]; x = R[mask & np.isfinite(j)]; jj = j[mask & np.isfinite(j)].astype(np.int64); n = len(jj)
    r = sim(*arr, jj, np.full(n, dr, np.int64), (stopf * x.atr).to_numpy(float), np.zeros(n), np.full(n, ex, np.int64), tick, pv, fee)
    k = ~np.isnan(r[:, 0]); u = r[k, 0]; y = pd.to_datetime(r[k, 1], unit="s").year.to_numpy()
    pf = lambda z: z[z > 0].sum() / -z[z < 0].sum() if (z < 0).any() else np.nan
    return dict(n_A=int((y <= 2023).sum()), pf_A=pf(u[y <= 2023]), n_B=int(((y >= 2024) & (y <= 2025)).sum()), pf_B=pf(u[(y >= 2024) & (y <= 2025)]),
                n_C=int((y >= 2026).sum()), pf_C=pf(u[y >= 2026]), usd_C=u[y >= 2026].sum(), avg=u.mean() if len(u) else np.nan)
if __name__ == "__main__":
    for m in ("MNQ", "ES"):
        d, R, arr, jidx = basis(m); J = {t: np.asarray(jidx(S_(t)), float) for t in (931, 934, 959)}; rows = []
        E1559, E1129 = S_(1559), S_(1129)
        for dr in (1, -1):
            rn = "Long" if dr == 1 else "Short"
            rows.append(("H11 Vor Feiertag", rn, lauf(m, R, arr, J[934], R.vorFeiertag.to_numpy(), dr, 0.5, E1559)))
            rows.append(("H12 Verfallstag (3. Fr)", rn, lauf(m, R, arr, J[934], R.opex.to_numpy(), dr, 0.5, E1559)))
            for wd, nm in enumerate(("Mo", "Di", "Mi", "Do", "Fr")): rows.append(("H13 Wochentag", f"{nm} {rn}", lauf(m, R, arr, J[934], (R.wd == wd).to_numpy(), dr, 0.5, E1559)))
        for (vl, vn), ein, stp, ex in itertools.product((((1, 2), "letzter+erste 2"), ((1, 3), "letzter+erste 3"), ((0, 3), "erste 3"), ((2, 2), "letzte 2+erste 2"), ((1, 1), "letzter+erster")),
                                                       (931, 934, 959), (0.3, 0.5, 0.8), ("15:59", "11:29")):
            mask = ((R.rev < vl[0]) | (R.pos < vl[1])).to_numpy()
            rows.append(("H9x Monatswechsel", f"{vn} ein {ein} Stop {stp} raus {ex}", lauf(m, R, arr, J[ein], mask, 1, stp, E1559 if ex == "15:59" else E1129)))
        T = pd.DataFrame([dict(hyp=a, var=b, **c) for a, b, c in rows]); T.to_pickle(f"nacht/r151_{m}.pkl")
        print(f"\n######## {m}")
        for hy, g in T.groupby("hyp"):
            if hy == "H9x Monatswechsel":
                print(f"\n== {hy}: {len(g)} Varianten | PF>1 in A {(g.pf_A > 1).mean():.0%}, B {(g.pf_B > 1).mean():.0%}, C {(g.pf_C > 1).mean():.0%} | Median PF A {g.pf_A.median():.2f} B {g.pf_B.median():.2f} C {g.pf_C.median():.2f}")
                print(g.sort_values("pf_A", ascending=False).head(8).round(2).to_string(index=False))
            else:
                print(f"\n== {hy}"); print(g.round(2).to_string(index=False))
