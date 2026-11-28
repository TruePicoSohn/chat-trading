# r699: Value-Area-Rotation (Robbins-Cup-Idee des Nutzers) + Absorptions-Logik (r697) auf echten MNQ-Ticks (Vorab nacht/r699_vorab.json, Commit 5df5c85).
# RTH 09:30-16:00 NY. Profil: Vortags-RTH bis 10:00, danach laufendes RTH-Profil. Einstieg: Docht beruehrt VAH (Short) / VAL (Long), Schluss zurueck,
# Big Trade komplett im Docht + POC aussen / UB. Ausstiege: POC / Haelfte POC + Runner (Einstand) bis Gegenkante / Gegenkante / 3R.
import sys, glob, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
_m = {"__name__": "modul"}; exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, bigtrades, TAGE, START, ENDE, J1_ENDE = _m["lade"], _m["bigtrades"], _m["TAGE"], _m["START"], _m["ENDE"], _m["J1_ENDE"]
TICK = 0.25; SLIP = TICK; MIN = 60_000_000_000
TFS = (1, 2, 3, 5); PROF = ("Nutzer", "Vortag", "laufend"); BEDS = ("Haupt", "alle drei", "BT"); THRS = (100, 168); TOLS = (0, 4); EXT = (0, 1)
AUS = ("POC", "Haelfte POC + Runner", "Gegenkante", "3R")
SETUPS = [dict(art="VA+Abs", prof=pr, bed=b, thr=t, tol=to, ext=e) for pr, b, t, to, e in itertools.product(PROF, BEDS, THRS, TOLS, EXT)]
SETUPS += [dict(art="VA ohne Abs", prof=pr, bed="-", thr=0, tol=to, ext=e) for pr, to, e in itertools.product(PROF, TOLS, EXT)]
SETUPS += [dict(art="Abs nicht an VA", prof="Nutzer", bed="Haupt", thr=168, tol=4, ext=1)]
NUTZER = SETUPS.index(dict(art="VA+Abs", prof="Nutzer", bed="Haupt", thr=168, tol=0, ext=0))


def va(h, off):
    """h = Volumen je Stufe (Index + off = Preis/Tick). -> (POC, VAH, VAL) in Preisen; 70 %, Stufe fuer Stufe zur staerkeren Seite."""
    nz = np.flatnonzero(h)
    if len(nz) == 0: return None
    a, b = nz[0], nz[-1]; x = h[a:b + 1]; i = int(np.argmax(x)); lo = hi = i; acc = x[i]; ziel = 0.7 * x.sum(); n = len(x)
    while acc < ziel:
        up = x[hi + 1] if hi + 1 < n else -1; dn = x[lo - 1] if lo > 0 else -1
        if up < 0 and dn < 0: break
        if up >= dn: hi += 1; acc += up
        else: lo -= 1; acc += dn
    return ((a + i + off) * TICK, (a + hi + off) * TICK, (a + lo + off) * TICK)


def rth_grenzen(tag):
    d = pd.Timestamp(tag, tz="America/New_York")
    return int((d + pd.Timedelta(minutes=570)).tz_convert("UTC").value), int((d + pd.Timedelta(minutes=960)).tz_convert("UTC").value)


def ausstiege(p, i0, d, stop, cut_i, poc, gk):
    """Ergebnisse fuer alle 4 Ausstiege: (pts je Kontrakt, R, Index-Ende)."""
    e = p[i0] + d * SLIP; R = d * (e - stop); z1 = d * (poc - e); z2 = d * (gk - e)
    if R <= 0 or z1 <= 0 or z2 <= z1: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); n = len(seg); INF = n
    def erst(mask):
        i = np.flatnonzero(mask); return int(i[0]) if len(i) else INF
    js = erst(fav <= -R)
    def fest(z):
        jz = erst(fav >= z + TICK)
        if jz < js: return z, jz
        if js < INF: return -R - SLIP, js
        return fav[-1], n - 1
    out = {"POC": fest(z1), "Gegenkante": fest(z2), "3R": fest(3 * R)}
    jp = erst(fav >= z1 + TICK)
    if js < jp: out["Haelfte POC + Runner"] = (-R - SLIP, js)
    elif jp == INF: out["Haelfte POC + Runner"] = (fav[-1], n - 1)
    else:
        rest = fav[jp + 1:]
        if len(rest) == 0: out["Haelfte POC + Runner"] = (0.5 * z1 + 0.5 * fav[-1], n - 1)
        else:
            jb = np.flatnonzero(rest <= 0); jz = np.flatnonzero(rest >= z2 + TICK); jb = jb[0] if len(jb) else len(rest); jz = jz[0] if len(jz) else len(rest)
            if jz < jb: x, j = z2, jp + 1 + jz
            elif jb < len(rest): x, j = -SLIP, jp + 1 + jb
            else: x, j = rest[-1], n - 1
            out["Haelfte POC + Runner"] = (0.5 * z1 + 0.5 * x, j)
    return {k: (v[0], R, v[1]) for k, v in out.items()}


def vortag_profil(tag, inst):
    for k in range(1, 6):
        vt = (pd.Timestamp(tag) - pd.Timedelta(days=k)).strftime("%Y-%m-%d")
        D, _ = lade(vt, inst)
        if D is None: continue
        a, b = rth_grenzen(vt); X = D[(D.t >= a) & (D.t < b)]
        if X["size"].sum() < 20000: continue
        pt = np.round(X.price.values / TICK).astype(np.int64); off = pt.min()
        return va(np.bincount(pt - off, weights=X["size"].values), off)
    return None


def tag_lauf(tag):
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    r0, r1 = rth_grenzen(tag)
    t = D.t.values.astype(np.int64); p = D.price.values.astype(np.float64); s = D["size"].values.astype(np.int64)
    sd = np.select([D.side.values == "B", D.side.values == "A"], [1, -1], 0)
    rth = (t >= r0) & (t < r1)
    if s[rth].sum() < 20000: return None
    VT = vortag_profil(tag, inst)
    B = bigtrades(t[rth], p[rth], s[rth], sd[rth], 0)
    pt = np.round(p / TICK).astype(np.int64); off = pt[rth].min() - 2; nlev = pt[rth].max() - off + 3
    mi_all = t // MIN; um, sm = np.unique(mi_all, return_index=True); hmin = pd.Series(np.maximum.reduceat(p, sm), index=um); lmin_ = pd.Series(np.minimum.reduceat(p, sm), index=um)
    # laufendes Profil an jeder Minutengrenze 09:30..16:00 (kumuliert)
    ir = np.flatnonzero(rth); bmin = (t[ir] - r0) // MIN
    H = np.zeros((391, nlev)); np.add.at(H, (bmin + 1, pt[ir] - off), s[ir]); H = np.cumsum(H, axis=0)
    VAm = [None] * 391
    for b in range(30, 391): VAm[b] = va(H[b], off)                              # ab 10:00 (30 Min) genug Profil
    cut_t = int((pd.Timestamp(tag, tz="America/New_York") + pd.Timedelta(minutes=958)).tz_convert("UTC").value)
    cut_global = min(int(np.searchsorted(t, cut_t)), len(t) - 1)
    luecke = np.flatnonzero(np.diff(t) > 30 * MIN)
    def cut_index(i0):
        lg = luecke[luecke >= i0]; return min(cut_global, int(lg[0]) if len(lg) else len(t) - 1)
    res = {}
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
        B["k"] = (B.t - r0) // (N * MIN); Bk = {x: g for x, g in B.groupby("k")}
        kand = []
        for k in range(len(u)):
            sm_ = int(u[k]) * N; em = sm_ + N                                     # Minuten seit 09:30 (Beginn/Ende der Kerze)
            if em > 360: continue                                                  # Signale bis 15:30
            i0 = int(ir[en[k] - 1]) + 1                                            # erster Trade nach Kerzenschluss
            if i0 >= len(t): continue
            ko, ku = max(o[k], c[k]), min(o[k], c[k]); g = Bk.get(u[k]); t_beg = r0 + sm_ * MIN
            w = hmin.loc[t_beg // MIN - 15:t_beg // MIN - 1]; wl = lmin_.loc[t_beg // MIN - 15:t_beg // MIN - 1]
            for d in (-1, 1):
                docht = (hh[k] > ko) if d < 0 else (ll[k] < ku)
                if not docht: continue
                ext = bool(len(w) and ((hh[k] > w.max()) if d < 0 else (ll[k] < wl.min())))
                pocA = bool((POC[k] > ko) if d < 0 else (POC[k] < ku)); ub = bool(UBH[k] if d < 0 else UBL[k])
                bt = {}
                if g is not None:
                    q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku))]
                    for thr in THRS:
                        qq = q[q.s >= thr]
                        if len(qq): bt[thr] = qq.pmax.max() if d < 0 else qq.pmin.min()
                lev = {}
                for pr in PROF:                                                    # (Lage-Profil, Ziel-Profil)
                    if pr == "Vortag" or (pr == "Nutzer" and sm_ < 30): L_ = Z_ = VT
                    elif sm_ < 30: L_ = Z_ = None
                    else: L_, Z_ = VAm[sm_], VAm[min(em, 390)]
                    lev[pr] = (L_, Z_)
                kand.append(dict(k=k, d=d, i0=i0, ext=ext, pocA=pocA, ub=ub, bt=bt, poc=POC[k], extrem=(hh[k] if d < 0 else ll[k]), c=c[k], lev=lev))
        cache = {}
        for si, S_ in enumerate(SETUPS):
            for aus in (AUS if S_["art"] != "Abs nicht an VA" else ("3R",)):
                frei = 0; tr = []
                for kd in kand:
                    d = kd["d"]; L_, Z_ = kd["lev"][S_["prof"]]
                    if L_ is None or Z_ is None: continue
                    if S_["ext"] and not kd["ext"]: continue
                    vah, val = L_[1], L_[2]; tol = S_["tol"] * TICK
                    an_kante = (kd["extrem"] >= vah - tol and kd["c"] < vah) if d < 0 else (kd["extrem"] <= val + tol and kd["c"] > val)
                    if S_["art"] == "Abs nicht an VA":
                        nahe = (kd["extrem"] >= vah - tol) if d < 0 else (kd["extrem"] <= val + tol)
                        if nahe: continue
                    elif not an_kante: continue
                    if S_["art"] == "VA ohne Abs": ref = kd["extrem"]
                    else:
                        if S_["thr"] not in kd["bt"]: continue
                        b_ = S_["bed"]; ok = (kd["pocA"] or kd["ub"]) if b_ == "Haupt" else (kd["pocA"] and kd["ub"]) if b_ == "alle drei" else True
                        if not ok: continue
                        ref = kd["bt"][S_["thr"]]
                        if np.isfinite(kd["poc"]) and ((kd["poc"] > ref) if d < 0 else (kd["poc"] < ref)): ref = kd["poc"]
                    stop = ref - d * 3 * TICK; i0 = kd["i0"]
                    if t[i0] < frei: continue
                    zpoc, zgk = Z_[0], (Z_[2] if d < 0 else Z_[1])
                    if S_["art"] == "Abs nicht an VA": zpoc, zgk = p[i0] + d * 1000.0, p[i0] + d * 2000.0      # Platzhalter, nur 3R wird genutzt
                    key = (i0, d, stop, zpoc, zgk)
                    if key not in cache: cache[key] = ausstiege(p, i0, d, stop, cut_index(i0), zpoc, zgk)
                    r = cache[key]
                    if r is None: continue
                    pts, R, j = r[aus]; gg = np.nan
                    if si == NUTZER:                                               # Gegenrichtung, gleiche Abstaende gespiegelt
                        e = p[i0] + d * SLIP; ge = p[i0] - d * SLIP
                        gkey = ("g", i0, -d, ge + d * R, ge - d * (d * (zpoc - e)), ge - d * (d * (zgk - e)))
                        if gkey not in cache: cache[gkey] = ausstiege(p, i0, -d, ge + d * R, cut_index(i0), ge - d * (d * (zpoc - e)), ge - d * (d * (zgk - e)))
                        gg = cache[gkey][aus][0] if cache[gkey] else np.nan
                    tr.append((t[i0], d, pts, R, gg)); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
                if tr: res[(N, si, aus)] = np.array(tr, dtype=np.float64)
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE and pd.Timestamp(x).weekday() < 5]
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[80:83]
    print(f"{len(tage)} Tage, {len(SETUPS)} Setups x {len(AUS)} Ausstiege x {len(TFS)} Kerzenlaengen", flush=True)
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r699_roh.pkl", "wb"))
    print("Tage mit Ergebnis", len(out), flush=True)
