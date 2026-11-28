# r697: Nutzer-Orderflow-Setup auf echten MNQ-Ticks (Vorab nacht/r697_vorab.json, Commit 92dac96).
# Gefangene Aggressoren: Big Trade (aggressive Order >= Schwelle, gleicher ns-Zeitstempel + Seite) komplett im Docht, POC aussen und/oder
# Unfinished Business am Extrem, Docht = neues Hoch/Tief der letzten L Minuten -> Einstieg Markt nach Kerzenschluss, Stop 3 Ticks hinter
# Kugel (bzw. POC, wenn weiter draussen), Ziel R-Vielfaches. Jahr 1 = Entwicklung, Jahr 2 = Test. Kontrollen: Zufallsrichtung, ohne Big Trade.
import sys, os, glob, itertools, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, "/home/user/btc"); from lesen import lies
TICK = 0.25; SLIP = TICK; KOST = 0.62; KOST_VORSICHT = 1.24
DIR = "/home/user/btc/databento/MNQ_trades/"
TAGE = sorted(os.path.basename(f)[:10] for f in glob.glob(DIR + "*/*.parquet"))
START, ENDE, J1_ENDE = "2024-11-24", "2026-11-23", "2025-11-23"
SCHWELLEN = (100, 168, 250, 400); RUECK = (15, 30, 60, 0); RRS = (2, 3, 4, 5)
BED = ("Haupt", "BT+POC", "BT+UB", "BT+POC+UB", "BT", "ohneBT")
VAR = [dict(bed=b, thr=t, L=L, sref=s, conf=c, doji=dj) for b, t, L, s, c, dj in itertools.product(BED, SCHWELLEN, RUECK, ("ext", "vwap"), (0, 1), (0, 1))
       if not (b == "ohneBT" and (t != 168 or s != "ext" or dj == 1))]
HAUPT = next(i for i, v in enumerate(VAR) if v == dict(bed="Haupt", thr=168, L=15, sref="ext", conf=0, doji=0))


def lade(tag, inst=None):
    p = glob.glob(DIR + f"{tag[:4]}/{tag}.parquet")
    if not p: return None, inst
    D = lies(p[0])
    if len(D) == 0: return None, inst
    if inst is None: inst = D.groupby("inst")["size"].sum().idxmax()
    D = D[D.inst == inst]
    return D, inst


def kerzen(t, p, s, sd):
    mi = t // 60_000_000_000
    u, st = np.unique(mi, return_index=True); en = np.r_[st[1:], len(mi)]
    o, c = p[st], p[en - 1]; h = np.maximum.reduceat(p, st); l = np.minimum.reduceat(p, st)
    pt = np.round(p / TICK).astype(np.int64)
    F = pd.DataFrame({"mi": mi, "pt": pt, "ask": np.where(sd == 1, s, 0), "bid": np.where(sd == -1, s, 0), "v": s}).groupby(["mi", "pt"], sort=True).sum()
    F = F.reset_index(); F["k"] = np.searchsorted(u, F.mi.values)
    tot = F.groupby("k").v.transform("max"); poc = F[F.v == tot].groupby("k").pt.first()           # bei Gleichstand: tiefster Preis
    POC = np.full(len(u), np.nan); POC[poc.index.values] = poc.values * TICK
    hpt, lpt = np.round(h / TICK).astype(np.int64), np.round(l / TICK).astype(np.int64)
    Fh = F[F.pt.values == hpt[F.k.values]]; Fl = F[F.pt.values == lpt[F.k.values]]
    UBH = np.zeros(len(u), bool); UBH[Fh.k.values] = (Fh.ask.values > 0) & (Fh.bid.values > 0)
    UBL = np.zeros(len(u), bool); UBL[Fl.k.values] = (Fl.ask.values > 0) & (Fl.bid.values > 0)
    dl = np.add.reduceat(np.where(sd == 1, s, 0) - np.where(sd == -1, s, 0), st)
    return dict(m=u, st=st, en=en, o=o, h=h, l=l, c=c, poc=POC, ubh=UBH, ubl=UBL, delta=dl)


def bigtrades(t, p, s, sd, mi0):
    B = pd.DataFrame({"t": t, "sd": sd, "s": s, "pv": p * s, "p": p})
    B = B[B.sd != 0].groupby(["t", "sd"]).agg(s=("s", "sum"), pv=("pv", "sum"), pmin=("p", "min"), pmax=("p", "max")).reset_index()
    B = B[B.s >= min(SCHWELLEN)].copy(); B["vwap"] = np.round(B.pv / B.s / TICK) * TICK; B["mi"] = B.t // 60_000_000_000
    return B


def ausstiege(t, p, i0, d, stop, cut_i):
    """Ergebnis fuer alle RR auf einmal: Einstieg Tick i0 (+Schlupf), Stop (Beruehrung, +1 Tick Schlupf), Ziele RR (1 Tick durch)."""
    e = p[i0] + d * SLIP; R = d * (e - stop)
    if R <= 0: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    hs = np.flatnonzero(seg >= stop if d < 0 else seg <= stop); js = hs[0] if len(hs) else len(seg)
    out = {}
    for rr in RRS:
        ziel = e + d * rr * R
        hz = np.flatnonzero(seg <= ziel - TICK if d < 0 else seg >= ziel + TICK); jz = hz[0] if len(hz) else len(seg)
        if jz < js: x, j, art = ziel, jz, "Ziel"
        elif js < len(seg): x, j, art = stop - d * SLIP, js, "Stop"
        else: x, j, art = seg[-1], len(seg) - 1, "Zeit"
        out[rr] = (d * (x - e), R, int(t[i0 + 1 + j]), art)
    return out


def tag_lauf(tag):
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    Dv, _ = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    Dn, _ = lade((pd.Timestamp(tag) + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    t0 = int(pd.Timestamp(tag, tz="UTC").value); t1 = t0 + 86_400_000_000_000
    teile = [x for x in (Dv[Dv.t >= t0 - 70 * 60_000_000_000] if Dv is not None else None, D, Dn) if x is not None]
    A = pd.concat(teile).sort_values("t", kind="stable")
    t = A.t.values.astype(np.int64); p = A.price.values.astype(np.float64); s = A["size"].values.astype(np.int64)
    sd = np.select([A.side.values == "B", A.side.values == "A"], [1, -1], 0)
    K = kerzen(t, p, s, sd); B = bigtrades(t, p, s, sd, K["m"][0])
    m = K["m"]; ny = pd.to_datetime(m * 60, unit="s", utc=True).tz_convert("America/New_York"); nym = (ny.hour * 60 + ny.minute).values
    sitz = np.where((nym >= 570) & (nym < 960), "NY", np.where((nym >= 180) & (nym < 570), "London", "Asien"))
    # Zwangsausstieg: erster Tick ab 16:58 New York nach dem Einstieg
    cut_min = np.flatnonzero(nym == 1018)
    hs = pd.Series(K["h"], index=m).reindex(np.arange(m[0], m[-1] + 1)); ls = pd.Series(K["l"], index=m).reindex(np.arange(m[0], m[-1] + 1))
    hmax = {L: hs.rolling(L, min_periods=1).max().shift(1).reindex(m).values for L in RUECK if L}
    lmin = {L: ls.rolling(L, min_periods=1).min().shift(1).reindex(m).values for L in RUECK if L}
    Bk = {mm: g for mm, g in B.groupby("mi")}
    kand = []                                                                   # alle Kandidaten (Obermenge), je Kerze im Tag
    for k in np.flatnonzero((m * 60_000_000_000 >= t0) & (m * 60_000_000_000 < t1)):
        if (nym[k] >= 1005) or (nym[k] < 1080 and nym[k] >= 1020): continue    # keine neuen Einstiege 16:45-18:00 NY
        o, h, l, c, poc = K["o"][k], K["h"][k], K["l"][k], K["c"][k], K["poc"][k]
        ko, ku = max(o, c), min(o, c); g = Bk.get(m[k])
        doji = (h - l) > 0 and (ko - ku) <= 0.2 * (h - l)
        for d in (-1, 1):                                                       # -1 Short (oberer Docht), +1 Long (unterer Docht)
            docht = (h > ko) if d < 0 else (l < ku)
            if not docht: continue
            ext = {L: (h > hmax[L][k]) if d < 0 else (l < lmin[L][k]) for L in hmax}; ext[0] = True
            pocA = (poc > ko) if d < 0 else (poc < ku); ub = K["ubh"][k] if d < 0 else K["ubl"][k]
            bt = {}
            if g is not None:
                q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku))]   # Short: Kaeufer im oberen Docht, Long: Verkaeufer im unteren
                for thr in SCHWELLEN:
                    qq = q[q.s >= thr]
                    if len(qq):
                        i = qq.pmax.values.argmax() if d < 0 else qq.pmin.values.argmin()
                        bt[thr] = (qq.pmax.values[i] if d < 0 else qq.pmin.values[i], qq.vwap.values[i])
            kand.append(dict(k=k, d=d, ext=ext, pocA=bool(pocA), ub=bool(ub), bt=bt, doji=False, poc=poc, extrem=(h if d < 0 else l)))
        if doji and g is not None and np.isfinite(poc):                            # Doji-Ausnahme: POC im Docht -> weg vom POC
            d = -1 if poc > ko else (1 if poc < ku else 0)
            if d:
                ext = {L: (h > hmax[L][k]) if d < 0 else (l < lmin[L][k]) for L in hmax}; ext[0] = True
                bt = {thr: (poc, poc) for thr in SCHWELLEN if (g.s >= thr).any()}
                kand.append(dict(k=k, d=d, ext=ext, pocA=True, ub=False, bt=bt, doji=True, poc=poc, extrem=(h if d < 0 else l)))
    cache = {}; res = {}
    luecke = np.flatnonzero(np.diff(t) > 30 * 60_000_000_000)                   # Handelspause/Fruehschluss: vorher raus
    def cut_index(i0):
        cm = cut_min[cut_min > np.searchsorted(m, t[i0] // 60_000_000_000) - 1]
        c1 = int(K["st"][cm[0]]) if len(cm) else len(t) - 1
        lg = luecke[luecke >= i0]
        return min(c1, int(lg[0]) if len(lg) else len(t) - 1, len(t) - 1)
    for (vi, V), rr in itertools.product(enumerate(VAR), RRS):
        frei_ab = 0; tr = []
        for kd in kand:
            if kd["doji"] and not V["doji"]: continue
            if not kd["ext"][V["L"]]: continue
            b = V["bed"]; hatbt = V["thr"] in kd["bt"]
            if kd["doji"]: ok = hatbt
            elif b == "Haupt": ok = hatbt and (kd["pocA"] or kd["ub"])
            elif b == "BT+POC": ok = hatbt and kd["pocA"]
            elif b == "BT+UB": ok = hatbt and kd["ub"]
            elif b == "BT+POC+UB": ok = hatbt and kd["pocA"] and kd["ub"]
            elif b == "BT": ok = hatbt
            else: ok = kd["pocA"] or kd["ub"]
            if not ok: continue
            d, k = kd["d"], kd["k"]
            if b == "ohneBT" and not kd["doji"]: ref = kd["extrem"]
            else:
                ref = kd["bt"][V["thr"]][0 if V["sref"] == "ext" else 1]
                if np.isfinite(kd["poc"]) and ((kd["poc"] > ref) if d < 0 else (kd["poc"] < ref)): ref = kd["poc"]
            stop = ref - d * 3 * TICK
            ke = k
            if V["conf"]:
                if k + 1 >= len(m) or (K["delta"][k + 1] * d) <= 0: continue
                ke = k + 1
            i0 = int(K["en"][ke])                                                # erster Trade nach Kerzenschluss
            if i0 >= len(t) or t[i0] < frei_ab: continue
            key = (i0, d, stop)
            if key not in cache: cache[key] = ausstiege(t, p, i0, d, stop, cut_index(i0))
            r = cache[key]
            if r is None: continue
            gg = None                                                            # Gegenrichtung fuer die Zufallskontrolle (gleiche Stopweite)
            if vi == HAUPT:
                gstop = (p[i0] - d * SLIP) + d * r[rr][1]; gkey = (i0, -d, gstop)
                if gkey not in cache: cache[gkey] = ausstiege(t, p, i0, -d, gstop, cut_index(i0))
                gg = cache[gkey][rr][0] if cache[gkey] else None
            pts, R, tx, art = r[rr]
            tr.append((int(t[i0]), d, str(sitz[k]), pts, R, art, gg, bool(kd["doji"])))
            frei_ab = tx
        if tr: res[(vi, rr)] = tr
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE]
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[100:104]
    print(f"{len(tage)} Tage, {len(VAR)} Varianten", flush=True)
    with Pool(4) as pool:
        out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    import pickle
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r697_roh.pkl", "wb"))
    print("Tage mit Ergebnis", len(out), flush=True)
