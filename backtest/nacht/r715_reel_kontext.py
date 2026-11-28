# r715: Regel aus dem Instagram-Reel (Kontext + Level + Orderflow) auf echten MNQ-Ticks (Vorab nacht/r715_vorab.json, Commit 96202a9).
# Kontext: Value wandert (Vortags-POC ueber Vorvortags-VAH bzw. heutiger POC ueber Vortags-VAH). Ort: Ruecksetzer an P1/P2-VAH/VAL oder
# Naked POC. Ausloeser: gefangene Gegenseite (Big Trade komplett jenseits des Koerpers) + Delta. Stop hinter der Order, 2R, Einstand ab 1R.
import sys, itertools, pickle, os, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from multiprocessing import Pool
_m = {"__name__": "modul"}; exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, bigtrades, TAGE, START, ENDE, J1_ENDE, lies, DIR = _m["lade"], _m["bigtrades"], _m["TAGE"], _m["START"], _m["ENDE"], _m["J1_ENDE"], _m["lies"], _m["DIR"]
TICK = 0.25; SLIP = TICK; KOST = 0.62; MIN = 60_000_000_000
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
KONTEXT = ("Vortag oder heute", "Vortag", "heute", "aus")
LEVEL = ("alle", "P1-VA", "Naked POC")
AUSL = ("BT100", "BT168", "BT250", "FP100", "FP168", "FP250", "Kerze")
DELTA = (1, 0); ZIEL = (1.5, 2.0, 3.0); BE = (1, 0)
VAR = [dict(k=k, l=l, a=a, dl=dl, z=z, be=be) for k, l, a, dl, z, be in itertools.product(KONTEXT, LEVEL, AUSL, DELTA, ZIEL, BE)]
HAUPT = VAR.index(dict(k="Vortag oder heute", l="alle", a="BT168", dl=1, z=2.0, be=1))
S1 = None


def va(h, off):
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


def profil_tag(tag):
    """Pass 1: RTH-Profil je Kontrakt mit genug Volumen -> {(tag, inst): (poc, vah, val, hoch, tief)}."""
    import glob
    f = glob.glob(DIR + f"{tag[:4]}/{tag}.parquet")
    if not f: return {}
    D = lies(f[0]); r0, r1 = rth_grenzen(tag); D = D[(D.t >= r0) & (D.t < r1)]; out = {}
    for inst, X in D.groupby("inst"):
        if X["size"].sum() < 20000: continue
        pt = np.round(X.price.values / TICK).astype(np.int64); off = pt.min(); v = va(np.bincount(pt - off, weights=X["size"].values), off)
        if v: out[(tag, inst)] = (v[0], v[1], v[2], X.price.max(), X.price.min())
    return out


def sim(p, i0, d, e, R, z, be, cut_i):
    seg = p[i0 + 1:cut_i + 1]
    if len(seg) == 0: return None
    fav = d * (seg - e); n = len(seg); INF = n
    def erst(mask, ab=0):
        i = np.flatnonzero(mask[ab:]); return int(i[0]) + ab if len(i) else INF
    js = erst(fav <= -R); jz = erst(fav >= z * R + TICK)
    if be:
        jb = erst(fav >= R)
        if jb < js:
            j0 = erst(fav <= 0, jb + 1); js = INF
            if j0 < jz: return -SLIP, j0
    if jz < js: return z * R, jz
    if js < INF: return -R - SLIP, js
    return fav[-1], n - 1


def tag_lauf(tag):
    global S1
    if S1 is None: S1 = pickle.load(open(SP + "r715_profile.pkl", "rb"))
    D, inst = lade(tag)
    if D is None or len(D) < 20000: return None
    r0, r1 = rth_grenzen(tag)
    t = D.t.values.astype(np.int64); p = D.price.values.astype(np.float64); s = D["size"].values.astype(np.int64)
    sd = np.select([D.side.values == "B", D.side.values == "A"], [1, -1], 0)
    rth = (t >= r0) & (t < r1)
    if s[rth].sum() < 20000: return None
    vor = [S1[(x, inst)] for x in TAGE if x < tag and (x, inst) in S1][-6:]          # gleiche Kontrakt-Serie, aelteste zuerst
    if len(vor) < 2: return None
    P1, P2 = vor[-1], vor[-2]
    nak = []                                                                      # Naked POCs der letzten 5 Sitzungen
    for j in range(max(0, len(vor) - 5), len(vor)):
        pc = vor[j][0]
        if not any(vor[q][4] <= pc <= vor[q][3] for q in range(j + 1, len(vor))): nak.append(pc)
    ir = np.flatnonzero(rth); P, S, SD = p[ir], s[ir], sd[ir]; PT = np.round(P / TICK).astype(np.int64)
    bk = (t[ir] - r0) // MIN; u, st = np.unique(bk, return_index=True); en = np.r_[st[1:], len(bk)]
    o, c = P[st], P[en - 1]; hh = np.maximum.reduceat(P, st); ll = np.minimum.reduceat(P, st)
    dl = np.add.reduceat(np.where(SD == 1, S, 0) - np.where(SD == -1, S, 0), st)
    off = PT.min() - 2; nlev = PT.max() - off + 3
    H = np.zeros((391, nlev)); np.add.at(H, (bk + 1, PT - off), S); H = np.cumsum(H, axis=0)
    hpoc = np.full(391, np.nan); ok_ = H.sum(axis=1) > 0; hpoc[ok_] = (np.argmax(H[ok_], axis=1) + off) * TICK
    F = pd.DataFrame({"k": np.repeat(np.arange(len(u)), en - st), "pt": PT, "ask": np.where(SD == 1, S, 0), "bid": np.where(SD == -1, S, 0)}).groupby(["k", "pt"]).sum().reset_index()
    B = bigtrades(t[ir], P, S, SD, 0); B["k"] = np.searchsorted(u, (B.t.values - r0) // MIN)
    Fk = {x: g for x, g in F.groupby("k")}; Bk = {x: g for x, g in B.groupby("k")}
    nakT = {pc: next((k for k in range(len(u)) if ll[k] <= pc <= hh[k]), 10 ** 9) for pc in nak}   # erste beruehrende Kerze
    cut_t = int((pd.Timestamp(tag, tz="America/New_York") + pd.Timedelta(minutes=958)).tz_convert("UTC").value)
    cut_global = min(int(np.searchsorted(t, cut_t)), len(t) - 1); luecke = np.flatnonzero(np.diff(t) > 30 * MIN)
    def cut_index(i0):
        lg = luecke[luecke >= i0]; return min(cut_global, int(lg[0]) if len(lg) else len(t) - 1)
    vBull, vBear = P1[0] > P2[1], P1[0] < P2[2]
    kand = []
    for k in range(len(u)):
        sm = int(u[k])
        if sm < 5 or sm + 1 > 360: continue
        i0 = int(ir[en[k] - 1]) + 1
        if i0 >= len(t): continue
        hb = sm >= 30 and np.isfinite(hpoc[sm]) and hpoc[sm] > P1[1]; hs = sm >= 30 and np.isfinite(hpoc[sm]) and hpoc[sm] < P1[2]
        ctx = {}
        for kx in KONTEXT:
            if kx == "aus": ctx[kx] = (True, True)
            else:
                b0 = vBull if kx == "Vortag" else hb if kx == "heute" else (vBull or hb); s0 = vBear if kx == "Vortag" else hs if kx == "heute" else (vBear or hs)
                ctx[kx] = (b0 and not s0, s0 and not b0)
        nk = [pc for pc in nak if k <= nakT[pc]]
        sets = {"alle": [P1[1], P1[2], P2[1], P2[2]] + nk, "P1-VA": [P1[1], P1[2]], "Naked POC": nk}
        ko, ku = max(o[k], c[k]), min(o[k], c[k]); g = Fk.get(k); b = Bk.get(k)
        for d in (1, -1):
            lev = {}
            for ln, L_ in sets.items():
                lev[ln] = any((ll[k] <= L + 2 * TICK and c[k] > L) if d > 0 else (hh[k] >= L - 2 * TICK and c[k] < L) for L in L_)
            if not any(lev.values()): continue
            gef = {}
            for thr in (100, 168, 250):
                if b is not None:
                    q = b[(b.sd == -d) & (b.s >= thr) & ((b.pmax < ku) if d > 0 else (b.pmin > ko))]
                    if len(q): gef[f"BT{thr}"] = q.pmin.min() if d > 0 else q.pmax.max()
                if g is not None:
                    q = g[((g.pt * TICK < ku) & (g.bid >= thr)) if d > 0 else ((g.pt * TICK > ko) & (g.ask >= thr))]
                    if len(q): gef[f"FP{thr}"] = q.pt.min() * TICK if d > 0 else q.pt.max() * TICK
            sp_ = hh[k] - ll[k]
            if sp_ > 0 and ((ku - ll[k] >= 0.5 * sp_ and c[k] > o[k]) if d > 0 else (hh[k] - ko >= 0.5 * sp_ and c[k] < o[k])):
                gef["Kerze"] = ll[k] if d > 0 else hh[k]
            if not gef: continue
            kand.append(dict(d=d, i0=i0, ctx=ctx, lev=lev, gef=gef, dok=(dl[k] >= 1) if d > 0 else (dl[k] <= -1)))
    res = {}; cache = {}
    for vi, V in enumerate(VAR):
        frei = 0; tr = []
        for kd in kand:
            if len(tr) >= 3: break
            d = kd["d"]
            if not kd["ctx"][V["k"]][0 if d > 0 else 1] or not kd["lev"][V["l"]] or V["a"] not in kd["gef"]: continue
            if V["dl"] and not kd["dok"]: continue
            i0 = kd["i0"]
            if t[i0] < frei: continue
            e = p[i0] + d * SLIP; stop = kd["gef"][V["a"]] - d * 2 * TICK; R = d * (e - stop)
            if R < 4 * TICK - 1e-9 or R > 80 * TICK + 1e-9: continue
            key = (i0, d, stop, V["z"], V["be"])
            if key not in cache: cache[key] = sim(p, i0, d, e, R, V["z"], V["be"], cut_index(i0))
            r = cache[key]
            if r is None: continue
            pts, j = r; gg = np.nan
            if vi == HAUPT:
                ge = p[i0] - d * SLIP; rg = sim(p, i0, -d, ge, R, V["z"], V["be"], cut_index(i0)); gg = rg[0] - KOST if rg else np.nan
            tr.append((t[i0], d, pts - KOST, R, gg)); frei = int(t[min(i0 + 1 + j, len(t) - 1)])
        if tr: res[vi] = np.array(tr, dtype=np.float64)
    return tag, res


def kennz(X):
    if X is None or len(X) == 0: return dict(n=0, PF=np.nan, R=np.nan, Treffer=np.nan, USD_Monat=np.nan)
    pts, R = X[:, 2], X[:, 3]; gw, gl = pts[pts > 0].sum(), -pts[pts < 0].sum()
    return dict(n=len(X), PF=round(gw / gl, 2) if gl > 0 else np.inf, R=round(float(np.mean(pts / R)), 3), Treffer=round(100 * np.mean(pts > 0), 1), USD_Monat=round(pts.sum() * 2 / 12, 0))


if __name__ == "__main__":
    tage = [x for x in TAGE if START <= x <= ENDE and pd.Timestamp(x).weekday() < 5]
    if not os.path.exists(SP + "r715_profile.pkl"):
        with Pool(4) as pool: P = {}; [P.update(x) for x in pool.imap_unordered(profil_tag, [x for x in TAGE if pd.Timestamp(x).weekday() < 5], chunksize=4)]
        pickle.dump(P, open(SP + "r715_profile.pkl", "wb")); print("Profile", len(P), flush=True)
    if len(sys.argv) > 1 and sys.argv[1] == "probe": tage = tage[100:104]
    print(f"{len(tage)} Tage, {len(VAR)} Varianten", flush=True)
    with Pool(4) as pool: out = [x for x in pool.imap_unordered(tag_lauf, tage, chunksize=2) if x]
    pickle.dump(out, open(SP + "r715_roh.pkl", "wb"))
    J1 = pd.Timestamp(J1_ENDE + " 23:59", tz="America/New_York").value
    zeilen = []
    for vi, V in enumerate(VAR):
        X = [r[vi] for _, r in out if vi in r]; X = np.vstack(X) if X else np.zeros((0, 5))
        a, b = X[X[:, 0] <= J1], X[X[:, 0] > J1]; k1, k2 = kennz(a), kennz(b)
        zeilen.append(dict(**V, n1=k1["n"], PF1=k1["PF"], R1=k1["R"], n2=k2["n"], PF2=k2["PF"], R2=k2["R"], Treffer2=k2["Treffer"], USD_Monat2=k2["USD_Monat"]))
    T = pd.DataFrame(zeilen); T.to_csv("nacht/r715_varianten.csv", index=False)
    pd.set_option("display.width", 220)
    h = T.iloc[HAUPT]; print("\n=== HAUPT-REGEL (= NorthTrader-Bot Standard) ===\n", h.to_string())
    X = [r[HAUPT] for _, r in out if HAUPT in r]; X = np.vstack(X) if X else np.zeros((0, 5)); g1, g2 = X[X[:, 0] <= J1], X[X[:, 0] > J1]
    for nm, G in (("Jahr 1", g1), ("Jahr 2", g2)):
        gg = G[np.isfinite(G[:, 4])]; print(f"  Gegenrichtung {nm}: n {len(gg)}, Summe {gg[:, 4].sum():.1f} Pkt, R je Trade {np.mean(gg[:, 4] / gg[:, 3]) if len(gg) else np.nan:.3f} | Regel Summe {G[:, 2].sum():.1f} Pkt")
    aus = T[(T.k == "aus") & (T.l == "alle") & (T.a == "BT168") & (T.dl == 1) & (T.z == 2.0) & (T.be == 1)].iloc[0]
    print("\n=== KONTEXT AUS (sonst gleich) ===\n", aus[["n1", "PF1", "R1", "n2", "PF2", "R2"]].to_string())
    kz = T[(T.k == "Vortag oder heute") & (T.l == "alle") & (T.a == "Kerze") & (T.dl == 1) & (T.z == 2.0) & (T.be == 1)].iloc[0]
    print("\n=== KERZEN-ERSATZ (was NorthTrader ohne Orderflow handelt) ===\n", kz[["n1", "PF1", "R1", "n2", "PF2", "R2"]].to_string())
    W = T[(T.n1 >= 50) & (T.PF1 > 1)].sort_values("R1", ascending=False)
    print("\n=== BESTE VARIANTEN JAHR 1 (>= 50 Trades, PF > 1) ===\n", W.head(15).to_string(index=False))
    if len(W): bv = W.iloc[0]; print(f"\nVORAB-AUSWAHL: {dict(bv[['k','l','a','dl','z','be']])} -> Jahr 2 PF {bv.PF2}, R {bv.R2}, n {bv.n2}")
    m = T[(T.n1 >= 30) & (T.n2 >= 30)]; print(f"\nFAMILIE: {len(m)} Varianten mit >= 30 Trades je Jahr, PF > 1 in beiden {100 * np.mean((m.PF1 > 1) & (m.PF2 > 1)):.1f} %, PF > 1,2 & R > 0 in beiden {100 * np.mean((m.PF1 > 1.2) & (m.PF2 > 1.2) & (m.R1 > 0) & (m.R2 > 0)):.1f} %, Median PF {m.PF1.median():.2f} / {m.PF2.median():.2f}")
    for a_ in AUSL:
        mm = m[m.a == a_]; print(f"  {a_:6s}: {len(mm)} Var., PF>1 beide {100 * np.mean((mm.PF1 > 1) & (mm.PF2 > 1)) if len(mm) else np.nan:.1f} %, Median PF {mm.PF1.median():.2f} / {mm.PF2.median():.2f}")
    for k_ in KONTEXT:
        mm = m[m.k == k_]; print(f"  Kontext {k_:18s}: {len(mm)} Var., Median R {mm.R1.median():.3f} / {mm.R2.median():.3f}, Median PF {mm.PF1.median():.2f} / {mm.PF2.median():.2f}")
