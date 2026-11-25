# r587: VORAB festgelegte Robustheitspruefung von V3 Noise-Area (Zarattini/Aziz/Barbon, Nutzer-Skript 3in1), das in r585 alle drei Zeitraeume bestand (PF 1,30-1,34).
# Nachbarn: Lookback {10, 14, 20} Tage x Band-Multiplikator {0,8; 1,0; 1,2} x Trailing {max(Band,VWAP), nur Band} x Pruef-Takt {15, 30, 60 Min} = 54 Varianten.
# 16 Jahre Minutenmodell (NQ 2010-18 kursproportional, MNQ 2019-22, MNQ 2023-26), TV-Kosten und streng (1,74 Pkt).
# VORAB-URTEIL (wie r573b/r574b/r576b/r578b): robust, wenn >= 50 % der Varianten PF (streng) >= 1,05 in allen drei Zeitraeumen UND Median des schwaechsten Zeitraums >= 1,05.
# Beschreibend: Long-/Short-Seite der Original-Variante je Zeitraum, Jahr fuer Jahr, Trades/Jahr.
import sys, time, itertools, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0])

def v3_var(D, X, jahre, tage_lb=14, mult=1.0, vwap_trail=True, takt=30):
    MI, C, H, L, V, J, CR = D["MI"], D["C"], D["H"], D["L"], D["V"], D["JAHR"], D["CROH"]; erg = []; hist = []; letzter_rth = np.nan
    checks = list(range(570 + takt, 960, takt))
    for tag, ii in tage_index(D):
        rth = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(rth) == 0 or MI[rth[0]] != 570: continue                                 # wie r585-Fix
        vc = letzter_rth; letzter_rth = C[rth[-1]]; d_open = D["O"][rth[0]]; d_open_r = d_open - D["ADJ"][rth[0]]
        aktiv = (jahre[0] <= J[ii[0]] <= jahre[1]) and D["WT"][ii[0]] < 5 and not feiertag(pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag))
        heute = {}; pos = 0; offen = None; ende = minute_ab(D, tag, 960, ii)
        if ende is None: ende = int(ii[-1])
        hlc3 = (H[rth] + L[rth] + C[rth]) / 3; cpv = np.cumsum(hlc3 * V[rth]); cv = np.cumsum(V[rth])
        for kidx, mi_end in enumerate(checks):
            jj = np.flatnonzero(MI[rth] == mi_end - 1)
            if len(jj) == 0: continue
            q = jj[0]; jm = int(rth[q]); cl = C[jm]; cl_r = CR[jm]
            werte = [h_[kidx] for h_ in hist[-tage_lb:] if kidx in h_]; sigma = np.mean(werte) if len(werte) >= 5 else np.nan
            heute[kidx] = abs(cl_r / d_open_r - 1)
            if not aktiv or not np.isfinite(sigma) or not np.isfinite(vc) or ende is None: continue
            up = max(d_open, vc) * (1 + mult * sigma); lo = min(d_open, vc) * (1 - mult * sigma); vw = cpv[q] / cv[q] if cv[q] > 0 else np.nan
            stopL = max(up, vw) if (vwap_trail and np.isfinite(vw)) else up; stopS = min(lo, vw) if (vwap_trail and np.isfinite(vw)) else lo
            goL, goS = cl > up, cl < lo; j_next = jm + 1
            def schliessen(jx):
                nonlocal offen, pos
                d_, j_ein = offen; r = X.handel(j_ein, d_, ende=jx)
                if r: r["tag"] = tag; r["d"] = d_; erg.append(r)
                offen = None; pos = 0
            if pos == 1 and cl < stopL:
                schliessen(j_next)
                if goS: offen = (-1, j_next); pos = -1
            elif pos == -1 and cl > stopS:
                schliessen(j_next)
                if goL: offen = (1, j_next); pos = 1
            elif pos == 0:
                if goL: offen = (1, j_next); pos = 1
                elif goS: offen = (-1, j_next); pos = -1
        if offen is not None and ende is not None: schliessen(ende)
        hist.append(heute)
    return erg

ZR = (("NQ 2010-18", "nq", (2010, 2018)), ("MNQ 2019-22", "mnq", (2019, 2022)), ("MNQ 2023-26", "mnq", (2023, 2026)))
if __name__ == "__main__":
    t0 = time.time(); DS = {k: laden(p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}; zeilen = []; orig = {}
    for lb, mult, vt, takt in itertools.product((10, 14, 20), (0.8, 1.0, 1.2), (True, False), (15, 30, 60)):
        z = {"Lookback": lb, "Mult": mult, "VWAP-Trail": vt, "Takt": takt}
        for zr, key, jahre in ZR:
            D = DS[key]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); E = []
            for y in range(jahre[0], jahre[1] + 1):
                f = kurs[y] / 20000.0 if key == "nq" else 1.0
                E += [dict(e, pnl_tv=e["pnl_tv"] / f, pnl_streng=e["pnl_streng"] / f, jahr=y) for e in v3_var(D, Ausfuehrung(D, "min", f), (y, y), lb, mult, vt, takt)]
            st = np.array([e["pnl_streng"] for e in E]); z[f"PF {zr}"] = pf(st); z[f"N {zr}"] = len(st); z[f"PF TV {zr}"] = pf(np.array([e["pnl_tv"] for e in E]))
            if (lb, mult, vt, takt) == (14, 1.0, True, 30): orig[zr] = E
        zeilen.append(z)
    R = pd.DataFrame(zeilen).round(3); R.to_csv("nacht/r587_v3_noise_nachbarn.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    pfc = [f"PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1); robust = ((m >= 1.05).mean() >= 0.5) and (m.median() >= 1.05)
    print(R.to_string(index=False))
    print(f"\n54 Varianten | alle 3 >= 1,05 (streng): {100 * (m >= 1.05).mean():.0f} % | >= 1,10: {100 * (m >= 1.10).mean():.0f} % | Median schwaechster {m.median():.2f} | "
          f"Median je Zeitraum {R[pfc].median().round(2).to_dict()}\nVORAB-URTEIL V3 Noise-Area: {'ROBUST' if robust else 'NICHT robust'}")
    for g in ("Lookback", "Mult", "VWAP-Trail", "Takt"): print(f"  je {g}:", R.assign(minPF=m).groupby(g).minPF.median().round(2).to_dict())
    for zr, E in orig.items():
        lg = np.array([e["pnl_streng"] for e in E if e["d"] == 1]); sh = np.array([e["pnl_streng"] for e in E if e["d"] == -1])
        jj = sorted(set(e["jahr"] for e in E)); pj = " ".join(f"{y}:{pf(np.array([e['pnl_streng'] for e in E if e['jahr'] == y])):.2f}" for y in jj)
        print(f"Original {zr}: Long PF {pf(lg):.2f} (N {len(lg)}) | Short PF {pf(sh):.2f} (N {len(sh)}) | Jahre {pj}")
    print(f"Laufzeit {time.time() - t0:.0f}s")
