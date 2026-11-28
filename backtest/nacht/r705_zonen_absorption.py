# r705: Absorption 1:1 an allen Key-Level-Zonen (Vorab nacht/r705_vorab.json, Commit f3b807c). MNQ-Ticks 11/2024-11/2026, Sitzung 18:00-17:00 NY.
# Zonen: VWAP Tag/Woche/Monat; Volumenprofil POC/VAH/VAL von Vortag, heute laufend, Vorwoche, Monat bis gestern, Vormonat; PDH/PDL, PWH/PWL, letzte 4h-Kerze H/L.
import sys, itertools, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
_m = {"__name__": "modul"}; exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, bigtrades, TAGE, START, ENDE, J1_ENDE = _m["lade"], _m["bigtrades"], _m["TAGE"], _m["START"], _m["ENDE"], _m["J1_ENDE"]
_v = {"__name__": "modul"}; exec(open("nacht/r699_va_absorption.py").read().split('\nif __name__ == "__main__":')[0], _v); va = _v["va"]
TICK = 0.25; SLIP = TICK; MIN = 60_000_000_000
TYPEN = ["VWAP_T", "VWAP_W", "VWAP_M", "pd_POC", "pd_VAH", "pd_VAL", "td_POC", "td_VAH", "td_VAL", "pw_POC", "pw_VAH", "pw_VAL",
         "tm_POC", "tm_VAH", "tm_VAL", "pm_POC", "pm_VAH", "pm_VAL", "PDH", "PDL", "PWH", "PWL", "4h_H", "4h_L"]
RRS = (1, 2, 3)
SETUPS = [dict(art="Zone+Abs", tol=t, bed=b, ext=e) for t, b, e in itertools.product((0, 4), ("Haupt", "alle drei"), (0, 1))]
SETUPS += [dict(art="Abs ohne Zone", tol=4, bed="Haupt", ext=0), dict(art="Zone ohne Abs", tol=4, bed="-", ext=0)]
NUTZER = SETUPS.index(dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0))


def sitzung(tag):
    """Ticks der Sitzung tag (Vortag 18:00 bis tag 17:00 NY) + Front-Kontrakt."""
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    Dv, _ = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    A = pd.concat([x for x in (Dv, D) if x is not None]).sort_values("t", kind="stable")
    ny0 = pd.Timestamp(tag, tz="America/New_York"); s0 = int((ny0 - pd.Timedelta(hours=6)).tz_convert("UTC").value); s1 = int((ny0 + pd.Timedelta(hours=17)).tz_convert("UTC").value)
    return A, inst, s0, s1


def stufe_a(tag):
    r = sitzung(tag)
    if r is None: return None
    A, inst, s0, s1 = r; X = A[(A.t >= s0) & (A.t < s1)]
    if X["size"].sum() < 20000: return None
    pt = np.round(X.price.values / TICK).astype(np.int64); off = int(pt.min()); h = np.bincount(pt - off, weights=X["size"].values).astype(np.float32)
    mrel = (X.t.values - s0) // MIN; blk = mrel // 240; last = blk == blk.max()
    return dict(tag=tag, inst=inst, off=off, h=h, H=float(X.price.max()), L=float(X.price.min()), V=float(X["size"].sum()), PV=float((X.price * X["size"]).sum()),
                h4=float(X.price.values[last].max()), l4=float(X.price.values[last].min()))


def profil(liste):
    if not liste: return None
    off = min(x["off"] for x in liste); n = max(x["off"] + len(x["h"]) for x in liste) - off; h = np.zeros(n)
    for x in liste: h[x["off"] - off:x["off"] - off + len(x["h"])] += x["h"]
    return va(h, off)


def ausstiege(p, i0, d, stop, cut_i):
    e = p[i0] + d * SLIP; R = d * (e - stop)
    if R <= 0: return None
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); hs = np.flatnonzero(fav <= -R); js = hs[0] if len(hs) else len(seg); out = {}
    for rr in RRS:
        hz = np.flatnonzero(fav >= rr * R + TICK); jz = hz[0] if len(hz) else len(seg)
        if jz < js: out[rr] = (rr * R, R, jz)
        elif js < len(seg): out[rr] = (-R - SLIP, R, js)
        else: out[rr] = (fav[-1], R, len(seg) - 1)
    return out


def stufe_b(arg):
    tag, stat, wk, mo, prev4 = arg
    r = sitzung(tag)
    if r is None: return None
    A, inst, s0, s1 = r
    t = A.t.values.astype(np.int64); p = A.price.values.astype(np.float64); s = A["size"].values.astype(np.int64)
    sd = np.select([A.side.values == "B", A.side.values == "A"], [1, -1], 0); pt = np.round(p / TICK).astype(np.int64)
    ir = np.flatnonzero((t >= s0) & (t < s1))
    if len(ir) < 5000: return None
    mi_all = t // MIN; um, smi = np.unique(mi_all, return_index=True); hmin = pd.Series(np.maximum.reduceat(p, smi), index=um); lmin_ = pd.Series(np.minimum.reduceat(p, smi), index=um)
    B = bigtrades(t[ir], p[ir], s[ir], sd[ir], 0)
    mrel = (t[ir] - s0) // MIN; NM = 1380
    off = int(pt[ir].min()) - 2; nlev = int(pt[ir].max()) - off + 3
    Hc = np.zeros((NM + 1, nlev), dtype=np.float32); np.add.at(Hc, (mrel + 1, pt[ir] - off), s[ir]); Hc = np.cumsum(Hc, axis=0)
    V = np.zeros(NM + 1); PV = np.zeros(NM + 1); np.add.at(V, mrel + 1, s[ir]); np.add.at(PV, mrel + 1, s[ir] * p[ir]); V, PV = np.cumsum(V), np.cumsum(PV)
    mh = pd.Series(p[ir]).groupby(mrel).max().reindex(range(NM)); ml = pd.Series(p[ir]).groupby(mrel).min().reindex(range(NM))
    bh = mh.groupby(np.arange(NM) // 240).max(); bl = ml.groupby(np.arange(NM) // 240).min()
    cut_t = s1 - 2 * MIN; cut_g = min(int(np.searchsorted(t, cut_t)), len(t) - 1); luecke = np.flatnonzero(np.diff(t) > 30 * MIN)
    def cut_index(i0):
        lg = luecke[luecke >= i0]; return min(cut_g, int(lg[0]) if len(lg) else len(t) - 1)
    # 1-Min-Kerzen der Sitzung
    u, st = np.unique(mrel, return_index=True); en = np.r_[st[1:], len(mrel)]
    P, S, SD, PT = p[ir], s[ir], sd[ir], pt[ir]
    o, c = P[st], P[en - 1]; hh = np.maximum.reduceat(P, st); ll = np.minimum.reduceat(P, st)
    F = pd.DataFrame({"k": np.repeat(np.arange(len(u)), en - st), "pt": PT, "ask": np.where(SD == 1, S, 0), "bid": np.where(SD == -1, S, 0), "v": S}).groupby(["k", "pt"]).sum().reset_index()
    tot = F.groupby("k").v.transform("max"); pc = F[F.v == tot].groupby("k").pt.first(); POC = np.full(len(u), np.nan); POC[pc.index.values] = pc.values * TICK
    hp, lp = np.round(hh / TICK).astype(np.int64), np.round(ll / TICK).astype(np.int64)
    Fh = F[F.pt.values == hp[F.k.values]]; Fl = F[F.pt.values == lp[F.k.values]]
    UBH = np.zeros(len(u), bool); UBH[Fh.k.values] = (Fh.ask.values > 0) & (Fh.bid.values > 0)
    UBL = np.zeros(len(u), bool); UBL[Fl.k.values] = (Fl.ask.values > 0) & (Fl.bid.values > 0)
    B["k"] = (B.t - s0) // MIN; Bk = {x: g for x, g in B.groupby("k")}
    ny_ende = lambda mm: (1080 + mm) % 1440
    kand = []; vacache = {}
    for k in range(len(u)):
        sm = int(u[k])
        if sm < 30 or not (ny_ende(sm + 1) < 1005 or ny_ende(sm + 1) >= 1110): continue
        i0 = int(ir[en[k] - 1]) + 1
        if i0 >= len(t): continue
        ko, ku = max(o[k], c[k]), min(o[k], c[k])
        # Zonen bei Kerzenbeginn
        lev = np.full(len(TYPEN), np.nan)
        if V[sm] > 0: lev[0] = PV[sm] / V[sm]
        if wk[0] + V[sm] > 0: lev[1] = (wk[1] + PV[sm]) / (wk[0] + V[sm])
        if mo[0] + V[sm] > 0: lev[2] = (mo[1] + PV[sm]) / (mo[0] + V[sm])
        for j, nm in enumerate(("pd", "pw", "tm", "pm")):
            if stat.get(nm): lev[[3, 9, 12, 15][j]:[3, 9, 12, 15][j] + 3] = stat[nm]
        if sm not in vacache: vacache[sm] = va(Hc[sm], off)
        if vacache[sm]: lev[6:9] = vacache[sm]
        for j, nm in enumerate(("PDH", "PDL", "PWH", "PWL")):
            if stat.get(nm) is not None: lev[18 + j] = stat[nm]
        b = sm // 240
        if b == 0: lev[22], lev[23] = prev4 if prev4 else (np.nan, np.nan)
        else: lev[22], lev[23] = bh[b - 1], bl[b - 1]
        g = Bk.get(sm); t_beg = (s0 // MIN) + sm
        w = hmin.loc[t_beg - 15:t_beg - 1]; wl = lmin_.loc[t_beg - 15:t_beg - 1]
        for d in (-1, 1):
            if not ((hh[k] > ko) if d < 0 else (ll[k] < ku)): continue
            ext = bool(len(w) and ((hh[k] > w.max()) if d < 0 else (ll[k] < wl.min())))
            ber = {}
            for tol in (0, 4):
                if d < 0: m_ = (lev > ko) & (lev <= hh[k] + tol * TICK) & (c[k] < lev)
                else: m_ = (lev < ku) & (lev >= ll[k] - tol * TICK) & (c[k] > lev)
                ber[tol] = int(sum(1 << i for i in np.flatnonzero(np.nan_to_num(m_, nan=0).astype(bool))))
            bt = None
            if g is not None:
                q = g[(g.sd == -d) & ((g.pmin > ko) if d < 0 else (g.pmax < ku)) & (g.s >= 168)]
                if len(q): bt = q.pmax.max() if d < 0 else q.pmin.min()
            kand.append(dict(d=d, i0=i0, ext=ext, ber=ber, bt=bt, pocA=bool((POC[k] > ko) if d < 0 else (POC[k] < ku)), ub=bool(UBH[k] if d < 0 else UBL[k]),
                             poc=POC[k], extrem=(hh[k] if d < 0 else ll[k])))
    cache = {}; res = {}
    for si, S_ in enumerate(SETUPS):
        for rr in RRS:
            if S_["art"] == "Zone ohne Abs" and rr != 1: continue
            frei = 0; tr = []
            for kd in kand:
                d = kd["d"]; bm = kd["ber"][S_["tol"]]
                if S_["ext"] and not kd["ext"]: continue
                if S_["art"] == "Zone ohne Abs":
                    if not bm: continue
                    ref = kd["extrem"]
                else:
                    if (S_["art"] == "Zone+Abs" and not bm) or (S_["art"] == "Abs ohne Zone" and bm) or kd["bt"] is None: continue
                    ok = (kd["pocA"] or kd["ub"]) if S_["bed"] == "Haupt" else (kd["pocA"] and kd["ub"])
                    if not ok: continue
                    ref = kd["bt"]
                    if np.isfinite(kd["poc"]) and ((kd["poc"] > ref) if d < 0 else (kd["poc"] < ref)): ref = kd["poc"]
                stop = ref - d * 3 * TICK; i0 = kd["i0"]
                if t[i0] < frei: continue
                key = (i0, d, stop)
                if key not in cache: cache[key] = ausstiege(p, i0, d, stop, cut_index(i0))
                r_ = cache[key]
                if r_ is None: continue
                pts, R, j = r_[rr]; gg = np.nan
                if si == NUTZER:
                    ge = p[i0] - d * SLIP; gstop = ge + d * R; gk = ("g", i0, -d, gstop)
                    if gk not in cache: cache[gk] = ausstiege(p, i0, -d, gstop, cut_index(i0))
                    gg = cache[gk][rr][0] if cache[gk] else np.nan
                tr.append((t[i0], d, pts, R, gg, bm)); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
            if tr: res[(si, rr)] = np.array(tr, dtype=np.float64)
    return tag, res


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE and pd.Timestamp(x).weekday() < 5]
    probe = len(sys.argv) > 1 and sys.argv[1] == "probe"
    if probe: tage = tage[60:100]
    with Pool(4) as pool: A_ = [x for x in pool.imap(stufe_a, tage, chunksize=4) if x]
    print("Stufe A:", len(A_), "Sitzungen", flush=True)
    idx = {x["tag"]: i for i, x in enumerate(A_)}; args = []
    wkey = lambda tg: pd.Timestamp(tg).isocalendar()[:2]; mkey = lambda tg: tg[:7]
    for i, x in enumerate(A_):
        if i == 0: continue
        inst = x["inst"]; vor = [y for y in A_[:i] if y["inst"] == inst]
        if not vor: continue
        pdx = vor[-1] if vor[-1]["tag"] == A_[i - 1]["tag"] else None
        wk_now, mo_now = wkey(x["tag"]), mkey(x["tag"])
        pw = [y for y in vor if wkey(y["tag"]) == (pd.Timestamp(x["tag"]) - pd.Timedelta(days=7)).isocalendar()[:2]]
        tw = [y for y in vor if wkey(y["tag"]) == wk_now]; tm = [y for y in vor if mkey(y["tag"]) == mo_now]
        pmk = (pd.Timestamp(x["tag"][:7] + "-01") - pd.Timedelta(days=1)).strftime("%Y-%m"); pm = [y for y in vor if mkey(y["tag"]) == pmk]
        stat = dict(pd=profil([pdx]) if pdx else None, pw=profil(pw), tm=profil(tm), pm=profil(pm),
                    PDH=pdx["H"] if pdx else None, PDL=pdx["L"] if pdx else None, PWH=max(y["H"] for y in pw) if pw else None, PWL=min(y["L"] for y in pw) if pw else None)
        wk = (sum(y["V"] for y in tw), sum(y["PV"] for y in tw)); mo = (sum(y["V"] for y in tm), sum(y["PV"] for y in tm))
        args.append((x["tag"], stat, wk, mo, (pdx["h4"], pdx["l4"]) if pdx else None))
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(stufe_b, args, chunksize=2) if x]
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r705_roh.pkl", "wb"))
    print("Stufe B:", len(out), "Sitzungen", flush=True)
