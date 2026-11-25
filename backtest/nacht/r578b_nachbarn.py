# r578b: VORAB festgelegte Nachbarschafts-Pruefung der r578-Familie "A1: Limit an der nahen FVG-Kante, Ziel = naechstes Level in Trade-Richtung"
# (r578: 15 "mit" bestanden, 0 "gegen", 11 mit Nachbar-Zeitebene).
# Gitter: Zeitebene {5, 10, 15, 30} x Level-Satz {MSNR-Tag, MSNR-4h, VP-Tag, VP-Woche, VP-Monat} x Stop-Puffer {0; 0,1; 0,25 ATR} x Gueltigkeit {6, 12, 24 Kerzen} = 180.
# VORAB-URTEIL (wie r573b/r574b/r576b): robust, wenn >= 50 % der Varianten PF >= 1,05 in allen drei Zeitraeumen haben UND Median des schwaechsten Zeitraums >= 1,05.
# Beschreibend: Long-/Short-Seite getrennt (Nasdaq-Drift!), Jahr fuer Jahr fuer den Vertreter (10m, MSNR-Tag, Puffer 0,1, 12 Kerzen), Trades/Tag.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r578_fvg_msnr.py").read().split('if __name__ == "__main__":')[0])
TFS = (5, 10, 15, 30); SAETZE = ("MSNR-Tag", "MSNR-4h", "VP-Tag", "VP-Woche", "VP-Monat")

def lauf_jahre(D, X, jahre, skal):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); E, Y = [], []
    X = X[np.argsort(X[:, 0], kind="stable")]; P = X[:, 0].astype(np.int64)
    for y in range(jahre[0], jahre[1] + 1):
        m = J[np.minimum(P, len(J) - 1)] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(P[m], X[m, 1].astype(np.int64), X[m, 2].astype(np.int64), X[m, 3], X[m, 4], X[m, 5], X[m, 6].astype(np.int64),
                            D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        ok = (fi >= 0) & ~np.isnan(out[:, 0]); E.append(out[ok, 0] / f); Y.append(np.full(ok.sum(), y))
    return (np.concatenate(E), np.concatenate(Y)) if E else (np.array([]), np.array([]))

if __name__ == "__main__":
    t0 = time.time(); DS = {}
    for key, pfad in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet")): DS[key] = laden(pfad)
    zeilen = []; vertreter = None
    for puffer, gueltig in itertools.product((0.0, 0.1, 0.25), (6, 12, 24)):
        SU = {key: setups_alle(D, LV, puffer, gueltig) for key, (D, LV) in DS.items()}
        for tf, satz in itertools.product(TFS, SAETZE):
            nm = f"A1 FVG {tf}m Kante Ziel {satz}"; z = {"tf": tf, "Satz": satz, "Puffer": puffer, "Gueltig": gueltig}
            for zr, key, jahre, skal in ZR:
                D = DS[key][0]; X = SU[key].get(nm)
                if X is None: z[f"PF {zr}"] = np.nan; continue
                e, y = lauf_jahre(D, X, jahre, skal); z[f"PF {zr}"] = pf(e); z[f"N {zr}"] = len(e)
                for dn, dv in (("long", 1), ("short", -1)):
                    e2, _ = lauf_jahre(D, X[X[:, 1] == dv], jahre, skal); z[f"PF {dn} {zr}"] = pf(e2)
                if (tf, satz, puffer, gueltig) == (10, "MSNR-Tag", 0.1, 12): vertreter = (vertreter or []) + [(zr, e, y)]
            zeilen.append(z)
        print(f"  Puffer {puffer} / Gueltig {gueltig} fertig ({time.time() - t0:.0f}s)", flush=True)
    R = pd.DataFrame(zeilen).round(3); R.to_csv("nacht/r578b_nachbarn.csv", index=False); pd.set_option("display.width", 250)
    pfc = [f"PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1)
    robust = ((m >= 1.05).mean() >= 0.5) and (m.median() >= 1.05)
    print(f"\n{len(R)} Varianten | alle 3 >= 1,05: {100 * (m >= 1.05).mean():.0f} % | >= 1,10: {100 * (m >= 1.10).mean():.0f} % | Median schwaechster {m.median():.2f} | "
          f"Median je Zeitraum {R[pfc].median().round(2).to_dict()}\nVORAB-URTEIL Familie A1 (FVG-Kante, Ziel naechstes Level): {'ROBUST' if robust else 'NICHT robust'}")
    print("Median LONG:", R[[f"PF long {zr}" for zr, *_ in ZR]].median().round(2).to_dict(), "| Median SHORT:", R[[f"PF short {zr}" for zr, *_ in ZR]].median().round(2).to_dict())
    for g_ in ("tf", "Satz", "Puffer", "Gueltig"):
        G = R.assign(minPF=m).groupby(g_)[pfc + ["minPF"]].median().round(2); G["Anteil>=1,05"] = R.assign(minPF=m).groupby(g_).minPF.apply(lambda v: round((v >= 1.05).mean(), 2))
        print(f"  je {g_}:"); print(G.to_string())
    if vertreter:
        zz = []; nt = 0
        for zr, e, y in vertreter: zz += [f"{yy}:{pf(e[y == yy]):.2f}" for yy in sorted(set(y))]; nt += len(e)
        print(f"\nVertreter 10m MSNR-Tag Puffer 0,1 / 12 Kerzen: {sum(float(v.split(':')[1]) > 1 for v in zz)}/{len(zz)} Jahre PF > 1 | " + " ".join(zz))
    print(f"Laufzeit {time.time() - t0:.0f}s")
