# r698: CRV / Ausstiege / Stops / Kerzenlaenge fuer das Nutzer-Orderflow-Setup (Vorab nacht/r698_vorab.json, Commit dfb12d1).
# Setup wie r697 (Big Trade komplett im Docht + POC aussen / Unfinished Business, Docht am Extrem des Rueckblicks), Kerzen 1/2/3/5 Minuten,
# Stop: 3 Ticks hinter Kugel/POC oder hinter dem Dochtende; Ausstiege: fest, Einstand ab 1R, Teilziel + Rest, Nachziehen, Zeitstopp.
import sys, os, glob, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.argv = sys.argv[:1] + [a for a in sys.argv[1:]]
_m = {"__name__": "modul"}; exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, bigtrades, TAGE, START, ENDE, J1_ENDE = _m["lade"], _m["bigtrades"], _m["TAGE"], _m["START"], _m["ENDE"], _m["J1_ENDE"]
TICK = 0.25; SLIP = TICK; MIN_NS = 60_000_000_000
TFS = (1, 2, 3, 5); BEDS = ("Haupt", "alle drei", "BT+UB"); THRS = (100, 168); RUECK = (15, 30); STOPS = ("Kugel", "Docht")
AUS = [("fest", 1.5), ("fest", 2), ("fest", 3), ("fest", 4), ("fest", 5), ("einstand", 2), ("einstand", 3), ("einstand", 4), ("einstand", 5),
       ("teil", (1.5, 3)), ("teil", (2, 5)), ("nachziehen", 1), ("nachziehen", 2), ("zeitstopp", 3)]
VAR = [dict(bed=b, thr=t, L=L, stop=s, aus=a) for b, t, L, s, a in itertools.product(BEDS, THRS, RUECK, STOPS, range(len(AUS)))]


def erstes(mask):
    i = np.flatnonzero(mask); return int(i[0]) if len(i) else None


def ausstieg(p, i0, d, stop, cut_i, art, par, tz_i):
    e = p[i0] + d * SLIP; R = d * (e - stop)
    if R <= 0: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); n = len(seg); INF = n
    js = erstes(fav <= -R); js = INF if js is None else js
    if art in ("fest", "zeitstopp"):
        rr = par; jz = erstes(fav >= rr * R + TICK); jz = INF if jz is None else jz
        if art == "zeitstopp" and tz_i is not None:
            jt = tz_i - (i0 + 1)
            if 0 < jt < n and min(js, jz) >= jt and fav[jt - 1] <= 0: return fav[jt] - SLIP, R, jt
        if jz < js: return rr * R, R, jz
        if js < INF: return -R - SLIP, R, js
        return fav[-1], R, n - 1
    if art == "einstand":
        rr = par; j1 = erstes(fav >= R); j1 = INF if j1 is None else j1
        if js < j1: return -R - SLIP, R, js
        if j1 == INF: return fav[-1], R, n - 1
        rest = fav[j1:]; jb = erstes(rest <= 0); jz = erstes(rest >= rr * R + TICK)
        jb = INF if jb is None else jb; jz = INF if jz is None else jz
        if jz < jb: return rr * R, R, j1 + jz
        if jb < INF: return -SLIP, R, j1 + jb
        return fav[-1], R, n - 1
    if art == "teil":
        r1, r2 = par; jp = erstes(fav >= r1 * R + TICK); jp = INF if jp is None else jp
        if js < jp: return -R - SLIP, R, js
        if jp == INF: return fav[-1], R, n - 1
        rest = fav[jp + 1:]
        if len(rest) == 0: return 0.5 * r1 * R + 0.5 * fav[-1], R, n - 1
        jb = erstes(rest <= 0); jz = erstes(rest >= r2 * R + TICK); jb = INF if jb is None else jb; jz = INF if jz is None else jz
        if jz < jb: x, j = r2 * R, jp + 1 + jz
        elif jb < INF: x, j = -SLIP, jp + 1 + jb
        else: x, j = rest[-1], n - 1
        return 0.5 * r1 * R + 0.5 * x, R, j
    if art == "nachziehen":
        D = par * R; best = np.maximum.accumulate(fav); lvl = np.where(best >= D, best - D, -R); lp = np.r_[-R, lvl[:-1]]
        j = erstes(fav <= lp)
        if j is None: return fav[-1], R, n - 1
        return lp[j] - SLIP, R, j


def kerzen_tf(t, p, s, sd, N):
    b = t // (N * MIN_NS); u, st = np.unique(b, return_index=True); en = np.r_[st[1:], len(b)]
    o, c = p[st], p[en - 1]; h = np.maximum.reduceat(p, st); l = np.minimum.reduceat(p, st)
    pt = np.round(p / TICK).astype(np.int64)
    F = pd.DataFrame({"b": b, "pt": pt, "ask": np.where(sd == 1, s, 0), "bid": np.where(sd == -1, s, 0), "v": s}).groupby(["b", "pt"], sort=True).sum().reset_index()
    F["k"] = np.searchsorted(u, F.b.values); tot = F.groupby("k").v.transform("max"); poc = F[F.v == tot].groupby("k").pt.first()
    POC = np.full(len(u), np.nan); POC[poc.index.values] = poc.values * TICK
    hpt, lpt = np.round(h / TICK).astype(np.int64), np.round(l / TICK).astype(np.int64)
    Fh = F[F.pt.values == hpt[F.k.values]]; Fl = F[F.pt.values == lpt[F.k.values]]
    UBH = np.zeros(len(u), bool); UBH[Fh.k.values] = (Fh.ask.values > 0) & (Fh.bid.values > 0)
    UBL = np.zeros(len(u), bool); UBL[Fl.k.values] = (Fl.ask.values > 0) & (Fl.bid.values > 0)
    return dict(b=u, st=st, en=en, o=o, h=h, l=l, c=c, poc=POC, ubh=UBH, ubl=UBL)


def tag_lauf(tag):
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    Dv, _ = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    Dn, _ = lade((pd.Timestamp(tag) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    t0 = int(pd.Timestamp(tag, tz="UTC").value); t1 = t0 + 86_400_000_000_000
    A = pd.concat([x for x in (Dv[Dv.t >= t0 - 70 * MIN_NS] if Dv is not None else None, D, Dn) if x is not None]).sort_values("t", kind="stable")
    t = A.t.values.astype(np.int64); p = A.price.values.astype(np.float64); s = A["size"].values.astype(np.int64)
    sd = np.select([A.side.values == "B", A.side.values == "A"], [1, -1], 0)
    B = bigtrades(t, p, s, sd, 0)
    luecke = np.flatnonzero(np.diff(t) > 30 * MIN_NS); cutc = {}
    def cut_index(i0):
        if i0 in cutc: return cutc[i0]
        ny = pd.Timestamp(int(t[i0]), tz="UTC").tz_convert("America/New_York"); z = ny.normalize() + pd.Timedelta(minutes=1018)
        if ny >= z: z = z + pd.Timedelta(days=1)
        c1 = int(np.searchsorted(t, z.tz_convert("UTC").value)); lg = luecke[luecke >= i0]
        cutc[i0] = min(c1, int(lg[0]) if len(lg) else len(t) - 1, len(t) - 1); return cutc[i0]
    res = {}
    for N in TFS:
        K = kerzen_tf(t, p, s, sd, N); bb = K["b"]
        ende_ny = pd.to_datetime((bb + 1) * N * 60, unit="s", utc=True).tz_convert("America/New_York"); nye = (ende_ny.hour * 60 + ende_ny.minute).values
        sitz = np.where((nye >= 570) & (nye < 960), "NY", np.where((nye >= 180) & (nye < 570), "London", "Asien"))
        voll = np.arange(bb[0], bb[-1] + 1); hs = pd.Series(K["h"], index=bb).reindex(voll); ls = pd.Series(K["l"], index=bb).reindex(voll)
        hmax = {L: hs.rolling(int(np.ceil(L / N)), min_periods=1).max().shift(1).reindex(bb).values for L in RUECK}
        lmin = {L: ls.rolling(int(np.ceil(L / N)), min_periods=1).min().shift(1).reindex(bb).values for L in RUECK}
        B["bk"] = B.t // (N * MIN_NS); Bk = {x: g for x, g in B.groupby("bk")}
        kand = []
        for k in np.flatnonzero((bb * N * MIN_NS >= t0) & (bb * N * MIN_NS < t1)):
            if 1005 <= nye[k] < 1080: continue
            g = Bk.get(bb[k])
            if g is None: continue
            o, h, l, c, poc = K["o"][k], K["h"][k], K["l"][k], K["c"][k], K["poc"][k]; ko, ku = max(o, c), min(o, c)
            for d in (-1, 1):
                if not ((h > ko) if d < 0 else (l < ku)): continue
                q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku))]
                if len(q) == 0: continue
                ext = {L: bool((h > hmax[L][k]) if d < 0 else (l < lmin[L][k])) for L in RUECK}
                bt = {}
                for thr in THRS:
                    qq = q[q.s >= thr]
                    if len(qq): bt[thr] = qq.pmax.max() if d < 0 else qq.pmin.min()
                if not bt: continue
                kand.append(dict(k=k, d=d, ext=ext, pocA=bool((poc > ko) if d < 0 else (poc < ku)), ub=bool(K["ubh"][k] if d < 0 else K["ubl"][k]),
                                 bt=bt, poc=poc, extrem=(h if d < 0 else l)))
        cache = {}
        for vi, V in enumerate(VAR):
            art, par = AUS[V["aus"]]; frei = 0; tr = []
            for kd in kand:
                if V["thr"] not in kd["bt"] or not kd["ext"][V["L"]]: continue
                ok = (kd["pocA"] or kd["ub"]) if V["bed"] == "Haupt" else (kd["pocA"] and kd["ub"]) if V["bed"] == "alle drei" else kd["ub"]
                if not ok: continue
                d, k = kd["d"], kd["k"]
                if V["stop"] == "Docht": ref = kd["extrem"]
                else:
                    ref = kd["bt"][V["thr"]]
                    if np.isfinite(kd["poc"]) and ((kd["poc"] > ref) if d < 0 else (kd["poc"] < ref)): ref = kd["poc"]
                stop = ref - d * 3 * TICK; i0 = int(K["en"][k])
                if i0 >= len(t) or t[i0] < frei: continue
                tz_i = int(K["en"][k + 1]) if k + 1 < len(bb) else None
                key = (i0, d, stop, V["aus"])
                if key not in cache: cache[key] = ausstieg(p, i0, d, stop, cut_index(i0), art, par, tz_i)
                r = cache[key]
                if r is None: continue
                pts, R, j = r; tr.append((int(t[i0]), d, str(sitz[k]), float(pts), float(R))); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
            if tr: res[(N, vi)] = np.array([(x[0], x[1], {"Asien": 0, "London": 1, "NY": 2}[x[2]], x[3], x[4]) for x in tr], dtype=np.float64)
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE]
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[100:103]
    print(f"{len(tage)} Tage, {len(VAR)} Varianten x {len(TFS)} Kerzenlaengen", flush=True)
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r698_roh.pkl", "wb"))
    print("Tage mit Ergebnis", len(out), flush=True)
