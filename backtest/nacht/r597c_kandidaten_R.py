# r597c: Tick-Kandidaten aus r597 (nur 2 Jahre Ticks) zusaetzlich IN R (festes $-Risiko je Trade, wie ein Prop-Konto handelt; Lektion 166) und Tages-Korrelationen.
# Gleiche Tick-Ausfuehrung wie r597 (tag_lauf), zusaetzlich wird je Trade das echte R (Abstand Fuellung-Stop) mitgeschrieben.
import sys, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from lesen import lies
g97 = {"__name__": "modul"}; exec(open("nacht/r597_tickbank.py").read().rsplit('if __name__ == "__main__":', 1)[0], g97)
pf, halbjahr, ausstieg = g97["pf"], g97["halbjahr"], g97["ausstieg"]

@numba.njit
def tag_lauf_R(t, p, ts_pl, ts_abl, dr, typ, ent, stp, rr, t_ende, seite):
    """wie r597.tag_lauf, aber nur eine Seite (seite = +1 mit / -1 gegen) und mit echtem R je Trade."""
    n = len(ts_pl); res = np.full(n, np.nan); RR = np.full(n, np.nan); frei = 0; anz = 0
    for s in range(n):
        if anz >= 3 or ts_pl[s] < frei or ts_pl[s] >= t_ende: continue
        k0 = np.searchsorted(t, ts_pl[s])
        if k0 >= len(t): continue
        d = dr[s]; j = -1; e = 0.0
        if typ[s] == 1:
            j = k0; e = p[k0] + d * 0.25
        else:
            lim = ent[s]
            for k in range(k0, len(t)):
                if t[k] >= ts_abl[s] or t[k] >= t_ende: break
                if (d == 1 and p[k] <= lim - 0.25) or (d == -1 and p[k] >= lim + 0.25):
                    j = k; e = p[k] if k == k0 else lim; break
        if j < 0: continue
        R = (e - stp[s]) * d
        if R < 4.0 or R > 150.0: continue
        tp = e + d * rr[s] * R if rr[s] > 0 else 0.0
        r_m, kx = ausstieg(t, p, j, d, e, stp[s], tp, t_ende)
        if kx < 0: continue
        if seite == 1: res[s] = r_m
        else:
            r_g, _ = ausstieg(t, p, j, -d, e, e + d * R, (e - d * rr[s] * R) if rr[s] > 0 else 0.0, t_ende); res[s] = r_g
        RR[s] = R; frei = t[kx] + 1; anz += 1
    return res, RR

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    K2 = pd.read_csv("nacht/r597_stufe2_tick.csv"); K2 = K2[K2.Kandidat]; SX, D = g97["alle_setups"]()
    Tmin = pd.read_parquet(g97["PFAD"], columns=["t"]).t.to_numpy(np.int64) * 10**9
    OFF = (pd.read_parquet(g97["PFAD"], columns=["c_adj"]).c_adj - pd.read_parquet(g97["PFAD"], columns=["c"]).c).to_numpy(); TAG = D["TAG"]
    wahl = [((r.Familie, r.Variante), 1 if r.Seite == "mit" else -1) for r in K2.itertuples()]; je_tag = {}
    for key, s_ in wahl:
        pl = SX[key][0]; ia = np.flatnonzero(pl < len(Tmin)); tg = TAG[pl[ia]]; u, st = np.unique(tg, return_index=True); en = np.r_[st[1:], len(tg)]
        for tag, a, b in zip(u, st, en): je_tag.setdefault(int(tag), []).append((key, s_, ia[a:b]))
    erg = {(k, s_): {"pkt": [], "R": [], "tag": []} for k, s_ in wahl}
    for tag in sorted(je_tag):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag)).strftime("%Y-%m-%d"); f = g97["TICKS"].get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64); t_ende = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value)
        for key, s_, idx in je_tag[tag]:
            pl, dr, typ, ent, stp, rr, abl = SX[key]; pi = pl[idx]; off = OFF[pi]
            res, RR = tag_lauf_R(t, p, Tmin[pi], Tmin[np.minimum(abl[idx], len(Tmin) - 1)], dr[idx].astype(np.int64), typ[idx].astype(np.int64),
                                 (ent[idx] - off).astype(np.float64), (stp[idx] - off).astype(np.float64), rr[idx].astype(np.float64), t_ende, s_)
            g = ~np.isnan(res); erg[(key, s_)]["pkt"] += list(res[g] - g97["KOM"]); erg[(key, s_)]["R"] += list(RR[g]); erg[(key, s_)]["tag"] += [tag] * int(g.sum())
    zeilen = []; tage_alle = sorted(je_tag); P = {}
    for (key, s_), r in erg.items():
        x = np.array(r["pkt"]); R = np.array(r["R"]); xr = x / R; hj = halbjahr(np.array(r["tag"], np.int64)); nm = f"{key[0]} {key[1]} [{'mit' if s_ == 1 else 'gegen'}]"
        zeilen.append({"Kandidat": nm, "N": len(x), "PF Pkt": round(pf(x), 2), "PF in R": round(pf(xr), 2), "mittleres R": round(xr.mean(), 3), "Stop-Median Pkt": round(np.median(R), 1),
                       **{f"PF-R H{h + 1}": round(pf(xr[hj == h]), 2) for h in range(4)}})
        P[nm] = pd.Series(xr).groupby(np.array(r["tag"])).sum().reindex(tage_alle, fill_value=0.0)
    Z = pd.DataFrame(zeilen).sort_values("PF in R", ascending=False); print(Z.to_string(index=False)); Z.to_csv("nacht/r597c_kandidaten_R.csv", index=False)
    C = pd.DataFrame(P).corr().round(2); C.to_csv("nacht/r597c_korrelation.csv"); print("\nTages-Korrelation (R) - Mittel je Kandidat:"); print(C.mean().round(2).sort_values().to_string())
    print(f"Laufzeit {time.time() - t0:.0f}s")
