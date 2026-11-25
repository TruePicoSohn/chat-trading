# r574b: VORAB festgelegte Robustheitspruefung der in r574 auffaelligen Familie "Intraday-Momentum" (Tagesrichtung bis Uhrzeit t folgen).
# Regel: um t (Schluss der Minute t-1) Abstand Kurs - Referenz > k x Tages-ATR -> in diese Richtung, Markt zur naechsten Minute, Stop s x Tages-ATR, Ziel 2R oder 15:55.
# Gitter: t in 14 Uhrzeiten 09:45-15:00, k in {0,1..0,5}, s in {0,25; 0,5}, Ziel {2R, 15:55}, Referenz {Eroeffnung 09:30, Vortagesschluss} = 560 Varianten.
# VORAB-URTEIL (wie r573b): Familie robust, wenn >= 50 % der Varianten PF >= 1,05 in allen drei Zeitraeumen haben UND der Median des schwaechsten Zeitraums >= 1,05.
# VORAB zusaetzlich (Drift-Kontrolle, Nasdaq stieg 2010-2026 stark): Long- und Short-Seite getrennt; "Momentum" gilt nur dann als mehr als Aufwaertsdrift,
# wenn bei den Varianten die SHORT-Seite allein im Median in allen drei Zeitraeumen PF >= 1,0 hat. Dazu Vergleich "immer long / immer short ab t".
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r574_strategien_100.py").read().split("ZR = (")[0])
ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
ZEITEN = (585, 600, 615, 630, 645, 660, 690, 720, 750, 780, 810, 840, 870, 900)

def lauf2(D, P, d, sd, rr, jahre, skal):
    """wie lauf, aber gibt je Trade Ergebnis (mit), Richtung und Jahr zurueck."""
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); E, R_, Y = [], [], []
    o_ = np.argsort(P, kind="stable"); P, d, sd = P[o_], d[o_], sd[o_]; ok = P < len(D["O"]); P, d, sd = P[ok], d[ok], sd[ok]; ref = D["C"][P - 1]
    for y in range(jahre[0], jahre[1] + 1):
        m = J[P] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(P[m], d[m], np.ones(m.sum(), np.int64), np.zeros(m.sum()), ref[m] - d[m] * sd[m], np.full(m.sum(), rr), P[m] + 1,
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        g = (fi >= 0) & ~np.isnan(out[:, 0]); E.append(out[g, 0] / f); R_.append(d[m][g]); Y.append(np.full(g.sum(), y))
    return np.concatenate(E), np.concatenate(R_), np.concatenate(Y)

def setups(D, tage, T, t, k, s, refart, immer=0):
    C, MI = D["C"], D["MI"]; P, d, sd = [], [], []
    for kk in range(15, len(tage)):
        _, ii = tage[kk]; a = T.atr.iat[kk]
        if not np.isfinite(a) or a <= 0: continue
        j = ii[MI[ii] == t - 1]
        if len(j) == 0: continue
        j = int(j[0]); ref = T.o.iat[kk] if refart == "Eroeffnung" else T.c.iat[kk - 1]; mv = C[j] - ref
        if immer: P.append(j + 1); d.append(immer); sd.append(s * a); continue
        if abs(mv) > k * a: P.append(j + 1); d.append(int(np.sign(mv))); sd.append(s * a)
    return np.array(P, np.int64), np.array(d, np.int64), np.array(sd, np.float64)

if __name__ == "__main__":
    t0 = time.time(); DS = {}
    for key, pfad in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet")):
        D, tage, T, TF = vorbereiten(pfad); DS[key] = (D, tage, T)
    zeilen = []
    for (t, k, s, rr, refart) in itertools.product(ZEITEN, (0.1, 0.2, 0.3, 0.4, 0.5), (0.25, 0.5), (2.0, 0.0), ("Eroeffnung", "Vortagesschluss")):
        z = dict(t=f"{t // 60}:{t % 60:02d}", k=k, s=s, Ziel=f"{rr:g}R" if rr else "15:55", Ref=refart)
        for zr, key, jahre, skal in ZR:
            D, tage, T = DS[key]; e, dd, y = lauf2(D, *setups(D, tage, T, t, k, s, refart), rr, jahre, skal)
            z[f"PF {zr}"] = pf(e); z[f"N {zr}"] = len(e); z[f"PF long {zr}"] = pf(e[dd == 1]); z[f"PF short {zr}"] = pf(e[dd == -1])
        zeilen.append(z)
    R = pd.DataFrame(zeilen).round(3); R.to_csv("nacht/r574b_momentum_nachbarn.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    pfc = [f"PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1)
    print(f"{len(R)} Varianten ({time.time() - t0:.0f}s) | alle 3 Zeitraeume >= 1,05: {100 * (m >= 1.05).mean():.0f} % | >= 1,10: {100 * (m >= 1.10).mean():.0f} % | "
          f"Median schwaechster Zeitraum {m.median():.2f} | Median je Zeitraum {R[pfc].median().round(2).to_dict()}")
    robust = ((m >= 1.05).mean() >= 0.5) and (m.median() >= 1.05)
    sh = R[[f"PF short {zr}" for zr, *_ in ZR]].median(); lg = R[[f"PF long {zr}" for zr, *_ in ZR]].median()
    print("Median LONG-Seite:", lg.round(2).to_dict()); print("Median SHORT-Seite:", sh.round(2).to_dict())
    print(f"\nVORAB-URTEIL Familie 'Intraday-Momentum': {'ROBUST' if robust else 'NICHT robust'} | mehr als Drift (Short-Median >= 1,0 ueberall): {'JA' if (sh >= 1.0).all() else 'NEIN'}")
    for nm, g in (("je Uhrzeit", "t"), ("je Schwelle k", "k"), ("je Stop s", "s"), ("je Ziel", "Ziel"), ("je Referenz", "Ref")):
        X = R.assign(minPF=m).groupby(g, sort=False).agg(**{"Anteil>=1,05": ("minPF", lambda v: round((v >= 1.05).mean(), 2)), "Median minPF": ("minPF", "median")},
                                                         **{f"Med {zr}": (f"PF {zr}", "median") for zr, *_ in ZR}, **{f"Short {zr}": (f"PF short {zr}", "median") for zr, *_ in ZR})
        print(f"\n{nm}:"); print(X.round(2).to_string())
    # Drift-Vergleich: immer long / immer short ab t (Stop 0,25 ATR, 15:55)
    print("\nDrift-Basis (immer long / immer short ab t, Stop 0,25 ATR, 15:55):")
    for t in (600, 630, 780):
        zz = []
        for zr, key, jahre, skal in ZR:
            D, tage, T = DS[key]
            el = lauf2(D, *setups(D, tage, T, t, 0, 0.25, "Eroeffnung", immer=1), 0.0, jahre, skal)[0]
            es = lauf2(D, *setups(D, tage, T, t, 0, 0.25, "Eroeffnung", immer=-1), 0.0, jahre, skal)[0]
            zz.append(f"{zr}: long {pf(el):.2f} / short {pf(es):.2f}")
        print(f"  ab {t // 60}:{t % 60:02d}  " + " | ".join(zz))
    # Jahr fuer Jahr fuer zwei Vertreter
    for (t, k, refart) in ((600, 0.2, "Eroeffnung"), (630, 0.2, "Eroeffnung"), (585, 0.1, "Vortagesschluss")):
        zz = []
        for zr, key, jahre, skal in ZR:
            D, tage, T = DS[key]; e, dd, y = lauf2(D, *setups(D, tage, T, t, k, 0.25, refart), 0.0, jahre, skal)
            zz += [f"{yy}:{pf(e[y == yy]):.2f}" for yy in range(jahre[0], jahre[1] + 1) if (y == yy).sum()]
        pos = sum(float(v.split(":")[1]) > 1 for v in zz)
        print(f"\nJahre t={t // 60}:{t % 60:02d} k={k} Ref={refart} s=0,25 15:55 -> {pos}/{len(zz)} Jahre PF>1: " + " ".join(zz))
