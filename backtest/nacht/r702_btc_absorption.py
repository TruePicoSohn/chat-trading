# r702: Absorptions-Muster (r697) auf BTCUSDT Spot aggTrades (Vorab nacht/r702_vorab.json, Commit 4783e7e). Unabhaengiger Markt.
# Big Trade = aggTrades gleicher ms + Seite, Summe >= Schwelle BTC, komplett im Docht; POC aussen / UB (Zeilen 1 $ bzw. 5 $); Docht = 15/30-min-Extrem;
# Einstieg erster Trade nach Kerzenschluss (+1 Zeile), Stop 3 Zeilen hinter Kugel/POC (+1 Zeile Schlupf), Ziele 1 Zeile durch, max. 240 Min.
import sys, glob, os, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, "/home/user/btc"); from lesen import lies
DIR = "/home/user/btc/binance/BTCUSDT_spot_ticks/"; MS = 60_000
TAGE = sorted(os.path.basename(f)[:10] for f in glob.glob(DIR + "*.parquet"))
BEDS = ("Haupt", "alle drei", "BT+UB", "BT"); THRS = (5.0, 10.0, 20.0); ZEILEN = (1.0, 5.0); RUECK = (15, 30); TFS = (1, 5)
AUS = (("fest", 2), ("fest", 3), ("fest", 5), ("teil", (1.5, 3)))
VAR = [dict(bed=b, thr=t, zeile=z, L=L, tf=tf, aus=a) for b, t, z, L, tf, a in itertools.product(BEDS, THRS, ZEILEN, RUECK, TFS, range(len(AUS)))]
VAR += [dict(bed="ohneBT", thr=0.0, zeile=z, L=L, tf=tf, aus=a) for z, L, tf, a in itertools.product(ZEILEN, RUECK, TFS, range(len(AUS)))]
HAUPT = VAR.index(dict(bed="Haupt", thr=10.0, zeile=1.0, L=15, tf=1, aus=1))


def lade(tag):
    p = DIR + tag + ".parquet"
    return lies(p) if os.path.exists(p) else None


def ausstieg(p, i0, d, stop, cut_i, art, par, zeile):
    e = p[i0] + d * zeile; R = d * (e - stop)
    if R <= 0: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); n = len(seg); INF = n
    def erst(m):
        i = np.flatnonzero(m); return int(i[0]) if len(i) else INF
    js = erst(fav <= -R)
    if art == "fest":
        jz = erst(fav >= par * R + zeile)
        if jz < js: return par * R, R, jz, e
        if js < INF: return -R - zeile, R, js, e
        return fav[-1], R, n - 1, e
    r1, r2 = par; jp = erst(fav >= r1 * R + zeile)
    if js < jp: return -R - zeile, R, js, e
    if jp == INF: return fav[-1], R, n - 1, e
    rest = fav[jp + 1:]
    if len(rest) == 0: return 0.5 * r1 * R + 0.5 * fav[-1], R, n - 1, e
    jb = np.flatnonzero(rest <= 0); jz = np.flatnonzero(rest >= r2 * R + zeile); jb = jb[0] if len(jb) else len(rest); jz = jz[0] if len(jz) else len(rest)
    if jz < jb: x, j = r2 * R, jp + 1 + jz
    elif jb < len(rest): x, j = -zeile, jp + 1 + jb
    else: x, j = rest[-1], n - 1
    return 0.5 * r1 * R + 0.5 * x, R, j, e


def tag_lauf(tag):
    D = lade(tag)
    if D is None or len(D) < 50000: return None
    Dv = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")); Dn = lade((pd.Timestamp(tag) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"))
    t0 = int(pd.Timestamp(tag, tz="UTC").value // 1_000_000); t1 = t0 + 86_400_000
    teile = [x for x in (Dv[Dv.t >= t0 - 70 * MS] if Dv is not None else None, D, Dn[Dn.t < t1 + 300 * MS] if Dn is not None else None) if x is not None]
    A = pd.concat(teile).sort_values("t", kind="stable")
    t = A.t.values.astype(np.int64); p = A.price.values.astype(np.float64); s = A["size"].values.astype(np.float64); sd = np.where(A.side.values == "B", 1, -1)
    Bo = pd.DataFrame({"t": t, "sd": sd, "s": s, "p": p}).groupby(["t", "sd"]).agg(s=("s", "sum"), pmin=("p", "min"), pmax=("p", "max")).reset_index()
    Bo = Bo[Bo.s >= min(THRS)]
    mi_all = t // MS; um, smi = np.unique(mi_all, return_index=True); hmin = pd.Series(np.maximum.reduceat(p, smi), index=um); lmin_ = pd.Series(np.minimum.reduceat(p, smi), index=um)
    res = {}; cutc = {}
    def cut_index(i0):
        if i0 not in cutc: cutc[i0] = min(int(np.searchsorted(t, t[i0] + 240 * MS)), len(t) - 1)
        return cutc[i0]
    for tf in TFS:
        b = t // (tf * MS); u, st = np.unique(b, return_index=True); en = np.r_[st[1:], len(b)]
        o, c = p[st], p[en - 1]; hh = np.maximum.reduceat(p, st); ll = np.minimum.reduceat(p, st)
        kidx = np.repeat(np.arange(len(u)), en - st)
        FP = {}
        for z in ZEILEN:
            row = np.floor(p / z).astype(np.int64)
            F = pd.DataFrame({"k": kidx, "r": row, "ask": np.where(sd == 1, s, 0.0), "bid": np.where(sd == -1, s, 0.0), "v": s}).groupby(["k", "r"]).sum().reset_index()
            tot = F.groupby("k").v.transform("max"); pc = F[F.v == tot].groupby("k").r.first(); POC = np.full(len(u), -1, dtype=np.int64); POC[pc.index.values] = pc.values
            hr, lr = np.floor(hh / z).astype(np.int64), np.floor(ll / z).astype(np.int64)
            Fh = F[F.r.values == hr[F.k.values]]; Fl = F[F.r.values == lr[F.k.values]]
            UBH = np.zeros(len(u), bool); UBH[Fh.k.values] = (Fh.ask.values > 0) & (Fh.bid.values > 0)
            UBL = np.zeros(len(u), bool); UBL[Fl.k.values] = (Fl.ask.values > 0) & (Fl.bid.values > 0)
            FP[z] = (POC, UBH, UBL)
        Bo["k"] = Bo.t // (tf * MS); Bk = {x: g for x, g in Bo.groupby("k")}
        kand = []
        for k in np.flatnonzero((u * tf * MS >= t0) & (u * tf * MS < t1)):
            i0 = int(en[k])
            if i0 >= len(t): continue
            ko, ku = max(o[k], c[k]), min(o[k], c[k]); g = Bk.get(u[k]); tb = u[k] * tf * MS // MS
            ext = {}
            for L in RUECK:
                w = hmin.loc[tb - L:tb - 1]; wl = lmin_.loc[tb - L:tb - 1]; ext[L] = (len(w) > 0, w.max() if len(w) else np.nan, wl.min() if len(wl) else np.nan)
            for d in (-1, 1):
                if not ((hh[k] > ko) if d < 0 else (ll[k] < ku)): continue
                ex = {L: bool(v[0] and ((hh[k] > v[1]) if d < 0 else (ll[k] < v[2]))) for L, v in ext.items()}
                bt = {}
                if g is not None:
                    q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku))]
                    for thr in THRS:
                        qq = q[q.s >= thr]
                        if len(qq): bt[thr] = qq.pmax.max() if d < 0 else qq.pmin.min()
                info = {}
                for z in ZEILEN:
                    POC, UBH, UBL = FP[z]; pr = POC[k]
                    pocA = (pr > np.floor(ko / z)) if d < 0 else (pr < np.floor(ku / z))
                    poc_aussen_preis = (pr + 1) * z if d < 0 else pr * z              # aeussere Kante der POC-Zeile
                    info[z] = (bool(pocA), bool(UBH[k] if d < 0 else UBL[k]), poc_aussen_preis)
                kand.append(dict(d=d, i0=i0, ex=ex, bt=bt, info=info, extrem=(hh[k] if d < 0 else ll[k])))
        cache = {}
        for vi, V in enumerate(VAR):
            if V["tf"] != tf: continue
            art, par = AUS[V["aus"]]; z = V["zeile"]; frei = -1; tr = []
            for kd in kand:
                if not kd["ex"][V["L"]]: continue
                pocA, ub, poc_px = kd["info"][z]; b_ = V["bed"]; d = kd["d"]
                if b_ == "ohneBT":
                    if not (pocA or ub): continue
                    ref = kd["extrem"]
                else:
                    if V["thr"] not in kd["bt"]: continue
                    ok = (pocA or ub) if b_ == "Haupt" else (pocA and ub) if b_ == "alle drei" else ub if b_ == "BT+UB" else True
                    if not ok: continue
                    ref = kd["bt"][V["thr"]]
                    if (poc_px > ref) if d < 0 else (poc_px < ref): ref = poc_px
                stop = ref - d * 3 * z; i0 = kd["i0"]
                if t[i0] <= frei: continue
                key = (i0, d, stop, V["aus"], z)
                if key not in cache: cache[key] = ausstieg(p, i0, d, stop, cut_index(i0), art, par, z)
                r = cache[key]
                if r is None: continue
                pts, R, j, e = r; gg = np.nan
                if vi == HAUPT:
                    ge = p[i0] - d * z; gstop = ge + d * R; gk = ("g", i0, -d, gstop)
                    if gk not in cache: cache[gk] = ausstieg(p, i0, -d, gstop, cut_index(i0), art, par, z)
                    gg = cache[gk][0] if cache[gk] else np.nan
                tr.append((t[i0], d, pts, R, e, gg)); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
            if tr: res[vi] = np.array(tr, dtype=np.float64)
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if "2026-03-01" <= x <= "2026-11-17"]
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[40:42]
    print(f"{len(tage)} Tage, {len(VAR)} Varianten", flush=True)
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r702_roh.pkl", "wb"))
    print("Tage mit Ergebnis", len(out), flush=True)
