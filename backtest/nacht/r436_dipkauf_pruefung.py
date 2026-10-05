# Runde 436: PRUEFUNG des GP-Fundes aus r435 ("LONG NY: 15-Min-Trend hoch -> Limit 1,5 ATR unter Schluss, 5 Min halten, Stop 4 ATR").
#   A) Nachbarschaft (Limit-Abstand, Gueltigkeit, Haltezeit, Stop, Ziel, Trendfilter, Zeitfenster) + SPIEGEL (Short im Abwaertstrend, Limit darueber), 3-Teil-Pruefung.
#   B) Monatsweise PF der Kernregel. C) Nutzer-Standard: Lernen 2/3 / Test 1/3, IS-Permutation (Kerzen je Tag gemischt) p < 0,01 fuer bestes-aus-Raster;
#      Walk-Forward (3 Monate Training, monatlich) + WF-Permutation p < 0,05. Echte Fuellung (Limit 1 Tick durch), 0,5 Pkt Gebuehr, Stop +1 Tick, Zeit-Ausstieg Markt -1 Tick.
import sys, itertools; _s = open("nacht/r432_ki_entscheidet.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s2 = open("nacht/r429_limit_fabrik.py").read(); exec(_s2[_s2.index("@numba.njit\ndef sim_limit"):_s2.index("def kontexte")])
import multiprocessing as mp
def basis(B):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    R = {}
    for k in (5, 15, 30, 60):
        r = C - np.r_[np.full(k, np.nan), C[:-k]]; r[np.r_[np.ones(k, bool), tag[k:] != tag[:-k]]] = np.nan; R[k] = np.nan_to_num(r)
    return O, H, L, C, tod, tag, atr, R
def regel(Bb, d, k, V, T, S, Z, tr, fe):
    O, H, L, C, tod, tag, atr, R = Bb; a, b = fe
    m = (tod >= a) & (tod < b) & (atr > 0)
    if tr: m &= (R[tr] * d > 0)
    sig = np.where(m, d, 0).astype(np.int64)
    r, t = sim_limit(O, H, L, C, tag, sig, np.where(m, C - d * k * atr, 0.0), V, atr * Z, atr * S, T); return r * 2.0, t
FE = {"09:30-16:00": (570, 960), "09:30-12:30": (570, 750), "09:30-14:00": (570, 840), "alle Zeiten": (-360, 1020), "Asien+London": (-360, 570)}
RASTER = list(itertools.product((1, -1), (0.75, 1.0, 1.25, 1.5, 2.0), (3, 10), (3, 5, 10, 15), (2.0, 4.0), (2.0, 5.0), (0, 15, 30, 60), FE))
def raster_auswertung(Bb, tage, nur_lang=False, lo=None, hi=None):
    out = []
    for c in RASTER:
        d, k, V, T, S, Z, tr, fe = c
        if nur_lang and d != 1: continue
        v, t = regel(Bb, d, k, V, T, S, Z, tr, FE[fe]); out.append((c, v, t))
    return out
def pf_sel(v, t, lo, hi): x = v[(t >= lo) & (t < hi)]; return pf(x), len(x)
WF_RASTER = [c for c in RASTER if c[0] == 1 and c[7] in ("09:30-16:00", "09:30-12:30") and c[4] == 4.0]
def wf(Bb, monat_tag, mon):
    # je Testmonat: beste Variante aus WF_RASTER auf den 3 Vormonaten (>= 1 Trade/Tag), handeln im Testmonat
    erg = [(c, *regel(Bb, *c[:7], FE[c[7]])) for c in WF_RASTER]; v_all = []; wahl = []
    for mi in range(3, len(mon)):
        tr_t = np.flatnonzero(np.isin(monat_tag, mon[mi - 3:mi])); te_t = np.flatnonzero(monat_tag == mon[mi]); best = None
        for c, v, t in erg:
            x = v[np.isin(t, tr_t)]
            if len(x) < len(tr_t): continue
            p = pf(x)
            if best is None or p > best[0]: best = (p, c, v, t)
        if best is None: continue
        v_all.append(best[2][np.isin(best[3], te_t)]); wahl.append(best[1])
    return np.concatenate(v_all) if v_all else np.zeros(0), wahl
PERM = {}
def perm_job(seed):
    B = mischen(PERM["B"], np.random.default_rng(1000 + seed)); Bb = basis(B); tage = PERM["tage"]; gL = PERM["gL"]
    bestL = max(pf(regel(Bb, *c[:7], FE[c[7]])[0][regel(Bb, *c[:7], FE[c[7]])[1] < gL]) for c in WF_RASTER)
    v, _ = wf(Bb, PERM["monat_tag"], PERM["mon"]); return [bestL, pf(v)]
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken(); Bb = basis(B); tag = Bb[5]; tage = np.unique(tag); nT = len(tage)
    g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1, n2, n3 = np.sum(tage < g1), np.sum((tage >= g1) & (tage < g2)), np.sum(tage >= g2)
    print(f"Teil 1 Uhrzeit-Q80 (GP-Grenze): {np.quantile(B['tod'][tag < g1], 0.8):.0f} Min = {int(np.quantile(B['tod'][tag < g1], 0.8)) // 60:02d}:{int(np.quantile(B['tod'][tag < g1], 0.8)) % 60:02d} NY", flush=True)
    rows = []
    for c in RASTER:
        v, t = regel(Bb, *c[:7], FE[c[7]]); a1 = v[t < g1]; a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
        rows.append((*c, len(v) / nT, (v > 0).mean() if len(v) else 0, pf(a1), pf(a2), pf(a3), v.sum() / nT))
    R = pd.DataFrame(rows, columns=["Richt", "Limit_ATR", "gueltig", "Halten", "Stop", "Ziel", "Trend_Min", "Fenster", "T_Tag", "WR", "PF1", "PF2", "PF3", "USD_Tag"]); R.to_csv("nacht/r436_nachbarschaft.csv", index=False)
    R["alle3>1,2"] = (R.PF1 > 1.2) & (R.PF2 > 1.2) & (R.PF3 > 1.2); R["alle3>1"] = (R.PF1 > 1) & (R.PF2 > 1) & (R.PF3 > 1)
    print("\n=== A) Nachbarschaft: Anteil Varianten mit PF > 1 bzw. > 1,2 in ALLEN drei Teilen ===")
    print(R.groupby(["Richt", "Fenster"])[["alle3>1", "alle3>1,2", "PF1", "PF2", "PF3", "T_Tag"]].agg({"alle3>1": "mean", "alle3>1,2": "mean", "PF1": "median", "PF2": "median", "PF3": "median", "T_Tag": "median"}).round(2).to_string())
    print(R[R.Fenster == "09:30-16:00"].groupby(["Richt", "Trend_Min"])[["PF1", "PF2", "PF3"]].median().round(2).to_string())
    print(R[(R.Richt == 1) & (R.Fenster == "09:30-16:00")].groupby(["Limit_ATR"])[["PF1", "PF2", "PF3", "T_Tag"]].median().round(2).to_string())
    print(R[(R.Richt == 1) & (R.Fenster == "09:30-16:00")].groupby(["Halten"])[["PF1", "PF2", "PF3", "T_Tag"]].median().round(2).to_string(), flush=True)
    kern = (1, 1.5, 3, 5, 4.0, 5.0, 15, "09:30-16:00"); v, t = regel(Bb, *kern[:7], FE[kern[7]])
    monat_tag = np.array([os.path.basename(DATEN[k])[:7] for k in range(len(DATEN))]); mon = sorted(set(monat_tag[tage]))
    print(f"\n=== B) Kernregel {kern}: gesamt {len(v) / nT:.1f}/Tag, WR {(v > 0).mean():.0%}, PF {pf(v):.2f}, {v.sum() / nT:+.1f} $/Tag (1 MNQ) ===")
    for mo in mon:
        x = v[monat_tag[t] == mo]; print(f"  {mo}: {len(x):4d} Trades, PF {pf(x):5.2f}, {x.sum():+8.0f} $")
    gL = tage[int(nT * 2 / 3)]; vL = v[t < gL]; vT = v[t >= gL]
    from metriken import kennzahlen
    print(pd.DataFrame([kennzahlen(list(v), [os.path.basename(DATEN[k])[:10] for k in t], [os.path.basename(DATEN[k])[:10] for k in tage], "Kernregel Dip-Kauf NY")]).to_string(index=False), flush=True)
    bestL = max((pf(x[0][x[1] < gL]), c) for c in WF_RASTER for x in [regel(Bb, *c[:7], FE[c[7]])]); vw, wahl = wf(Bb, monat_tag, mon)
    print(f"\n=== C) Nutzer-Standard ===\n  Lernen 2/3 bis {os.path.basename(DATEN[gL])[:10]}: bestes aus {len(WF_RASTER)} -> PF {bestL[0]:.3f} {bestL[1]}\n  Walk-Forward {mon[3]}..{mon[-1]}: {len(vw)} Trades, PF {pf(vw):.3f}, {vw.sum() / len(np.unique(t[monat_tag[t] >= mon[3]])):+.1f} $/Tag | gewaehlt: {wahl}", flush=True)
    PERM.update(B=B, tage=tage, gL=gL, monat_tag=monat_tag, mon=mon); os.makedirs("nacht/r436_perm", exist_ok=True)
    offen = [k for k in range(100) if not os.path.exists(f"nacht/r436_perm/{k}.npy")]
    with mp.Pool(3) as pool:
        for k, r in zip(offen, pool.imap(perm_job, offen)): np.save(f"nacht/r436_perm/{k}.npy", np.array(r))
    PP = np.array([np.load(f"nacht/r436_perm/{k}.npy") for k in range(100)])
    print(f"  IS-Permutation (bestes aus Raster, Lernteil): echt {bestL[0]:.3f} vs Zufall Median {np.median(PP[:, 0]):.3f}, 95 % {np.quantile(PP[:, 0], 0.95):.3f} -> p = {(np.sum(PP[:, 0] >= bestL[0]) + 1) / 101:.3f}")
    print(f"  WF-Permutation: echt {pf(vw):.3f} vs Zufall Median {np.median(PP[:, 1]):.3f}, 95 % {np.quantile(PP[:, 1], 0.95):.3f} -> p = {(np.sum(PP[:, 1] >= pf(vw)) + 1) / 101:.3f}", flush=True)
