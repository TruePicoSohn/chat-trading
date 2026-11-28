# r700: Absorptions-Muster (r697) an den VWAP-Baendern 1-3 Sigma (Vorab nacht/r700_vorab.json, Commit 3a1a7fa). MNQ-Ticks 11/2024-11/2026.
# VWAP-Anker: RTH 09:30 NY oder Tages-Sitzung 18:00 NY (Vortag). Fade am aeussersten beruehrten Band zurueck nach innen.
import sys, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
_m = {"__name__": "modul"}; exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, bigtrades, TAGE, START, ENDE, J1_ENDE = _m["lade"], _m["bigtrades"], _m["TAGE"], _m["START"], _m["ENDE"], _m["J1_ENDE"]
TICK = 0.25; SLIP = TICK; MIN = 60_000_000_000
TFS = (1, 2, 3, 5); ANKER = ("RTH", "Tag"); BAENDER = ("1", "2", "3", "2-3", "jedes"); BEDS = ("Haupt", "alle drei", "BT"); THRS = (100, 168); EXT = (0, 1)
AUS = ("inneres Band", "VWAP", "Haelfte Band + Runner VWAP", "3R")
SETUPS = [dict(art="Band+Abs", anker=a, band=b, bed=c, thr=t, ext=e) for a, b, c, t, e in itertools.product(ANKER, BAENDER, BEDS, THRS, EXT)]
SETUPS += [dict(art="Band ohne Abs", anker=a, band=b, bed="-", thr=0, ext=e) for a, b, e in itertools.product(ANKER, BAENDER, EXT)]
SETUPS += [dict(art="Abs nicht am Band", anker=a, band="-", bed="Haupt", thr=168, ext=1) for a in ANKER]
NUTZER = SETUPS.index(dict(art="Band+Abs", anker="RTH", band="jedes", bed="Haupt", thr=168, ext=0))
FENSTER = {"RTH": (570, 390, 15, 360, 388), "Tag": (1080, 1380, 30, 1365, 1378)}   # Anker (NY-Min), Laenge, erste Signal-Min, letzte Signal-Ende-Min, Zwangsausstieg-Min (relativ zum Anker)


def ausstiege(p, i0, d, stop, cut_i, z_in, z_vw, kmax):
    e = p[i0] + d * SLIP; R = d * (e - stop)
    if R <= 0: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); n = len(seg); INF = n
    def erst(mask):
        i = np.flatnonzero(mask); return int(i[0]) if len(i) else INF
    js = erst(fav <= -R)
    def fest(z):
        jz = erst(fav >= z + TICK)
        if jz < js: return (z, R, jz)
        if js < INF: return (-R - SLIP, R, js)
        return (fav[-1], R, n - 1)
    a, b = d * (z_in - e), d * (z_vw - e); out = {"3R": fest(3 * R)}
    out["inneres Band"] = fest(a) if a > 0 else None
    out["VWAP"] = fest(b) if b > 0 else None
    if kmax == 1: out["Haelfte Band + Runner VWAP"] = out["VWAP"]
    elif a > 0 and b > a:
        jp = erst(fav >= a + TICK)
        if js < jp: out["Haelfte Band + Runner VWAP"] = (-R - SLIP, R, js)
        elif jp == INF: out["Haelfte Band + Runner VWAP"] = (fav[-1], R, n - 1)
        else:
            rest = fav[jp + 1:]
            if len(rest) == 0: out["Haelfte Band + Runner VWAP"] = (0.5 * a + 0.5 * fav[-1], R, n - 1)
            else:
                jb = np.flatnonzero(rest <= 0); jz = np.flatnonzero(rest >= b + TICK); jb = jb[0] if len(jb) else len(rest); jz = jz[0] if len(jz) else len(rest)
                if jz < jb: x, j = b, jp + 1 + jz
                elif jb < len(rest): x, j = -SLIP, jp + 1 + jb
                else: x, j = rest[-1], n - 1
                out["Haelfte Band + Runner VWAP"] = (0.5 * a + 0.5 * x, R, j)
    else: out["Haelfte Band + Runner VWAP"] = None
    return out


def tag_lauf(tag):
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    Dv, _ = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    A = pd.concat([x for x in (Dv, D) if x is not None]).sort_values("t", kind="stable")
    t = A.t.values.astype(np.int64); p = A.price.values.astype(np.float64); s = A["size"].values.astype(np.int64)
    sd = np.select([A.side.values == "B", A.side.values == "A"], [1, -1], 0); pt = np.round(p / TICK).astype(np.int64)
    mi_all = t // MIN; um, smi = np.unique(mi_all, return_index=True)
    hmin = pd.Series(np.maximum.reduceat(p, smi), index=um); lmin_ = pd.Series(np.minimum.reduceat(p, smi), index=um)
    luecke = np.flatnonzero(np.diff(t) > 30 * MIN); ny0 = pd.Timestamp(tag, tz="America/New_York")
    res = {}
    for anker in ANKER:
        a_min, laenge, sig0, sig_ende, cut_rel = FENSTER[anker]
        a_ts = ny0 + pd.Timedelta(minutes=a_min) - (pd.Timedelta(days=1) if anker == "Tag" else pd.Timedelta(0))
        r0 = int(a_ts.tz_convert("UTC").value); r1 = r0 + laenge * MIN
        ir = np.flatnonzero((t >= r0) & (t < r1))
        if len(ir) < 5000 or s[ir].sum() < 20000: continue
        Bt = bigtrades(t[ir], p[ir], s[ir], sd[ir], 0)
        mrel = (t[ir] - r0) // MIN
        V = np.zeros(laenge + 1); VP = np.zeros(laenge + 1); VP2 = np.zeros(laenge + 1)
        np.add.at(V, mrel + 1, s[ir]); np.add.at(VP, mrel + 1, s[ir] * p[ir]); np.add.at(VP2, mrel + 1, s[ir] * p[ir] ** 2)
        V, VP, VP2 = np.cumsum(V), np.cumsum(VP), np.cumsum(VP2)
        with np.errstate(invalid="ignore", divide="ignore"):
            VW = VP / V; SG = np.sqrt(np.maximum(VP2 / V - VW ** 2, 0))
        cut_t = r0 + cut_rel * MIN; cut_g = min(int(np.searchsorted(t, cut_t)), len(t) - 1)
        def cut_index(i0):
            lg = luecke[luecke >= i0]; return min(cut_g, int(lg[0]) if len(lg) else len(t) - 1)
        for N in TFS:
            bk = (t[ir] - r0) // (N * MIN); u, st = np.unique(bk, return_index=True); en = np.r_[st[1:], len(bk)]
            P, S, SD, PT = p[ir], s[ir], sd[ir], pt[ir]
            o, c = P[st], P[en - 1]; hh = np.maximum.reduceat(P, st); ll = np.minimum.reduceat(P, st)
            F = pd.DataFrame({"k": np.repeat(np.arange(len(u)), en - st), "pt": PT, "ask": np.where(SD == 1, S, 0), "bid": np.where(SD == -1, S, 0), "v": S}).groupby(["k", "pt"]).sum().reset_index()
            tot = F.groupby("k").v.transform("max"); pc = F[F.v == tot].groupby("k").pt.first(); POC = np.full(len(u), np.nan); POC[pc.index.values] = pc.values * TICK
            hp, lp = np.round(hh / TICK).astype(np.int64), np.round(ll / TICK).astype(np.int64)
            Fh = F[F.pt.values == hp[F.k.values]]; Fl = F[F.pt.values == lp[F.k.values]]
            UBH = np.zeros(len(u), bool); UBH[Fh.k.values] = (Fh.ask.values > 0) & (Fh.bid.values > 0)
            UBL = np.zeros(len(u), bool); UBL[Fl.k.values] = (Fl.ask.values > 0) & (Fl.bid.values > 0)
            Bt["k"] = (Bt.t - r0) // (N * MIN); Bk = {x: g for x, g in Bt.groupby("k")}
            kand = []
            for k in range(len(u)):
                sm_ = int(u[k]) * N; em = sm_ + N
                if sm_ < sig0 or em > sig_ende: continue
                vw, sg = VW[sm_], SG[sm_]; vw2, sg2 = VW[min(em, laenge)], SG[min(em, laenge)]
                if not (np.isfinite(vw) and sg > 0 and np.isfinite(vw2)): continue
                i0 = int(ir[en[k] - 1]) + 1
                if i0 >= len(t): continue
                ko, ku = max(o[k], c[k]), min(o[k], c[k]); g = Bk.get(u[k]); t_beg = r0 + sm_ * MIN
                w = hmin.loc[t_beg // MIN - 15:t_beg // MIN - 1]; wl = lmin_.loc[t_beg // MIN - 15:t_beg // MIN - 1]
                for d in (-1, 1):
                    if not ((hh[k] > ko) if d < 0 else (ll[k] < ku)): continue
                    ex = hh[k] if d < 0 else ll[k]
                    kmax = 0
                    for kk in (1, 2, 3):
                        if (ex >= vw + kk * sg) if d < 0 else (ex <= vw - kk * sg): kmax = kk
                    if kmax and not ((c[k] < vw + kmax * sg) if d < 0 else (c[k] > vw - kmax * sg)): kmax = -1   # Schluss nicht zurueck -> kein Fade
                    ext = bool(len(w) and ((hh[k] > w.max()) if d < 0 else (ll[k] < wl.min())))
                    bt = {}
                    if g is not None:
                        q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku))]
                        for thr in THRS:
                            qq = q[q.s >= thr]
                            if len(qq): bt[thr] = qq.pmax.max() if d < 0 else qq.pmin.min()
                    z_in = (vw2 - d * (kmax - 1) * sg2) if kmax >= 1 else np.nan                 # naechstinneres Band (Short: vw + (k-1) sg)
                    kand.append(dict(d=d, i0=i0, kmax=kmax, ext=ext, bt=bt, pocA=bool((POC[k] > ko) if d < 0 else (POC[k] < ku)), ub=bool(UBH[k] if d < 0 else UBL[k]),
                                     poc=POC[k], extrem=ex, z_in=z_in, z_vw=vw2))
            cache = {}
            for si, S_ in enumerate(SETUPS):
                if S_["anker"] != anker: continue
                for aus in (AUS if S_["art"] != "Abs nicht am Band" else ("3R",)):
                    frei = 0; tr = []
                    for kd in kand:
                        d, km = kd["d"], kd["kmax"]
                        if S_["ext"] and not kd["ext"]: continue
                        if S_["art"] == "Abs nicht am Band":
                            if km != 0: continue
                        else:
                            b_ = S_["band"]
                            if km < 1 or not (b_ == "jedes" or (b_ == "2-3" and km >= 2) or b_ == str(km)): continue
                        if S_["art"] == "Band ohne Abs": ref = kd["extrem"]
                        else:
                            if S_["thr"] not in kd["bt"]: continue
                            bb_ = S_["bed"]; ok = (kd["pocA"] or kd["ub"]) if bb_ == "Haupt" else (kd["pocA"] and kd["ub"]) if bb_ == "alle drei" else True
                            if not ok: continue
                            ref = kd["bt"][S_["thr"]]
                            if np.isfinite(kd["poc"]) and ((kd["poc"] > ref) if d < 0 else (kd["poc"] < ref)): ref = kd["poc"]
                        stop = ref - d * 3 * TICK; i0 = kd["i0"]
                        if t[i0] < frei: continue
                        zi, zv = (kd["z_in"], kd["z_vw"]) if km >= 1 else (p[i0] + d * 1000.0, p[i0] + d * 2000.0)
                        key = (i0, d, stop, zi, zv, km == 1)
                        if key not in cache: cache[key] = ausstiege(p, i0, d, stop, cut_index(i0), zi, zv, km if km >= 1 else 2)
                        r = cache[key]
                        if r is None or r.get(aus) is None: continue
                        pts, R, j = r[aus]; gg = np.nan
                        if si == NUTZER:
                            e = p[i0] + d * SLIP; ge = p[i0] - d * SLIP; m1, m2 = ge - d * (d * (zi - e)), ge - d * (d * (zv - e))
                            gkey = ("g", i0, -d, ge + d * R, m1, m2, km)
                            if gkey not in cache: cache[gkey] = ausstiege(p, i0, -d, ge + d * R, cut_index(i0), m1, m2, km)
                            gr = cache[gkey]; gg = gr[aus][0] if gr and gr.get(aus) else np.nan
                        tr.append((t[i0], d, pts, R, gg, km)); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
                    if tr: res[(N, si, aus)] = np.array(tr, dtype=np.float64)
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE and pd.Timestamp(x).weekday() < 5]
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[80:83]
    print(f"{len(tage)} Tage, {len(SETUPS)} Setups x {len(AUS)} Ausstiege x {len(TFS)} Kerzenlaengen", flush=True)
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r700_roh.pkl", "wb"))
    print("Tage mit Ergebnis", len(out), flush=True)
