# r803: ICT-Bausteine auf den Kern-Bot V2 - Vorab nacht/r803_vorab.json (Commit f8daef5). Start im Ordner backtest/.
# Basis = r667-Code (r602 + aRange-Patch); eigener Kandidaten-Generator mit Merkmalen und Einstiegs-/Ziel-/Zeit-Varianten,
# Selbsttest gegen r667 kandidaten(). Regeln (1 Position, Tagessperre 600 $, max. 3) in numba fuer Zufallsfilter.
import sys, json, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from ict_bausteine import zickzack_mss
G = {"__name__": "modul"}; exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], G)
g = G["g"]; pfad = g["pfad"]; ausstieg = g["ausstieg"]; lade = G["lade"]
LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
VAR = json.load(open("nacht/r803_vorab.json"))["varianten"]
NAN = np.nan; TK0 = 0.25

# ------------------------------------------------------------------ Struktur (Zickzack-MSS) vorab rechnen
def zustand(mss):
    s = np.zeros(len(mss), np.int64); z = 0
    for i in range(len(mss)):
        if mss[i] != 0: z = int(mss[i])
        s[i] = z
    return s

def vorbereiten(D):
    O, H, L, C, MI, TAG = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG"))
    LM = TAG.astype(np.int64) * 1440 + MI; key = LM // 5
    st5 = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); en5 = np.r_[st5[1:], len(key)] - 1
    h5 = np.maximum.reduceat(H, st5); l5 = np.minimum.reduceat(L, st5); c5 = C[en5]
    mss5, _, _, _ = zickzack_mss(h5, l5, c5, 5); z5 = zustand(mss5)
    bid = np.cumsum(np.r_[True, key[1:] != key[:-1]]) - 1
    # Stand der letzten ABGESCHLOSSENEN 5-Min-Kerze vor Minute j: Kerze von j-1, wenn sie bei j-1 endet, sonst die davor
    jm1 = np.r_[0, np.arange(len(key) - 1)]; b = bid[jm1]; b = np.where(en5[b] == jm1, b, b - 1)
    D["S5"] = np.where(b >= 0, z5[np.maximum(b, 0)], 0)
    # Tagesstruktur aus RTH-Tageskerzen
    rth = (MI >= 570) & (MI < 960); tg = TAG[rth]
    dfr = pd.DataFrame({"t": tg, "h": H[rth], "l": L[rth], "c": C[rth]}).groupby("t").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    mssD, _, _, _ = zickzack_mss(dfr.h.to_numpy(), dfr.l.to_numpy(), dfr.c.to_numpy(), 2); zD = zustand(mssD)
    D["SD"] = dict(zip(dfr.index.to_numpy()[1:], zD[:-1]))            # Stand bis einschliesslich Vortag
    return D

# ------------------------------------------------------------------ Kandidaten V2 + Merkmale + Varianten
BASIS = dict(aEin="markt", aZiel="2R", bEin="stop", bZiel="2R", aAus=955, bAus=955, bBis=720)

def limit_fill(k_von, k_bis, lim, d, O, H, L, C):
    """Limit (long: Kauf bei lim) von Kerze k_von bis k_bis (einschl.). Rueckgabe (k, e, pfad_ab_fuellung) oder None. Fuellung erst 1 Tick durch."""
    for k in range(k_von, k_bis + 1):
        pp = pfad(O[k], H[k], L[k], C[k])
        if (d == 1 and O[k] <= lim) or (d == -1 and O[k] >= lim): return k, O[k], list(pp)
        if (d == 1 and L[k] <= lim - TK0) or (d == -1 and H[k] >= lim + TK0):
            q = next(q for q in range(1, 4) if (d == 1 and pp[q] <= lim - TK0) or (d == -1 and pp[q] >= lim + TK0))
            return k, lim, [lim] + list(pp[q:])
    return None

def handeln(k0, e, d, sl, tp, ende, pe):
    if k0 >= ende: return None
    if (d == 1 and e <= sl) or (d == -1 and e >= sl): return 0.0, k0             # Fuellung schon jenseits des Stops -> sofort raus
    return ausstieg(k0, e, d, sl, tp, ende, pfad_ein=pe)

def ende_idx(ii, MI, r, aus):
    if aus == 955:
        ex = ii[(MI[ii] < 955) & (MI[ii] + 1 >= 955)]; return int(ex[0]) + 1 if len(ex) and ex[0] + 1 < ii[-1] + 1 else int(r[-1])
    ex = ii[MI[ii] >= aus]; return int(ex[0]) if len(ex) else int(r[-1])

def liq_ziel(e, d, R, kand, tp0):
    c = [x for x in kand if np.isfinite(x) and (x - e) * d >= R]
    if not c: return tp0
    x = min(c, key=lambda x: (x - e) * d)
    return x if (x - e) * d <= 4 * R else tp0

def kand(D, P, skal):
    O, H, L, C, MI, TAG, WT, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT", "JAHR"))
    g.update(O=O, H=H, L=L, C=C, MI=MI, TAG=TAG, WT=WT); g["TK"] = 0.0; g["KOM"] = 0.0
    kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    tr = []; spannen = []; schluss = []; vor = None; vorpos = NAN
    wo = NAN; wh = -np.inf; wl = np.inf; pwh = NAN; pwl = NAN; abend = (NAN, NAN, -1)
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b)
        if WT[a] == 6:                                                          # Sonntag: neue Woche
            pwh, pwl = (wh, wl) if np.isfinite(wh) else (NAN, NAN); wh = -np.inf; wl = np.inf
            s = ii[MI[ii] >= 1080]; wo = O[s[0]] if len(s) else NAN
        r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else NAN
        f = kurs[JAHR[a]] / 20000.0 if skal else 1.0; rMax = 150.0 * f
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None:
            # ---- Merkmale des Tages
            mo = O[a] if MI[a] <= 5 else NAN
            x = ii[MI[ii] == 510]; o830 = O[x[0]] if len(x) else NAN
            nacht = ii[MI[ii] < 570]
            nh = [H[nacht].max()] if len(nacht) else []; nl = [L[nacht].min()] if len(nacht) else []
            if abend[2] == tag - 1 and np.isfinite(abend[0]): nh.append(abend[0]); nl.append(abend[1])
            onh = max(nh) if nh else NAN; onl = min(nl) if nl else NAN; onm = (onh + onl) / 2
            lon = ii[(MI[ii] >= 120) & (MI[ii] < 300)]; lonh = H[lon].max() if len(lon) else NAN; lonl = L[lon].min() if len(lon) else NAN
            o930 = O[r[0]]; pc = schluss[-1]; gap = o930 - pc
            sd = D["SD"].get(tag, 0)
            ex = ii[(MI[ii] < 955) & (MI[ii] + 1 >= 955)]; ende955 = int(ex[0]) + 1 if len(ex) and ex[0] + 1 < b else int(r[-1])
            def ende(aus): return ende955 if aus == 955 else (int(ii[MI[ii] >= aus][0]) if (MI[ii] >= aus).any() else int(r[-1]))
            def merk(bot, d, j_sig, pe_kurs, R, extra):
                vorab = ii[ii < j_sig]
                tief = L[vorab].min() if len(vorab) else NAN; hoch = H[vorab].max() if len(vorab) else NAN
                return dict(tag=tag, bot=bot, d=d, mi=int(MI[j_sig]), wt=int(WT[a]), kurs=pe_kurs, R=R, atr=atr, mo=mo, o830=o830, wo=wo, vorpos=vorpos,
                            vh=vor[0], vl=vor[1], onh=onh, onl=onl, onm=onm, lonh=lonh, lonl=lonl, o930=o930, gap=gap, s5=int(D["S5"][j_sig]), sd=int(sd),
                            tief00=tief, hoch00=hoch, f=f, **extra)
            # ---- A: Eroeffnungsimpuls
            ja = ii[MI[ii] == 584]
            if len(ja) and MI[r[0]] == 570 and ja[0] + 1 < b:
                j = int(ja[0]); mv = C[j] - o930
                if abs(mv) > 0.15 * atr:
                    d = int(np.sign(mv)); pr = ii[(MI[ii] >= 555) & (MI[ii] < 570)]
                    R = (d * (C[j] - (L[pr].min() if d == 1 else H[pr].max()))) if len(pr) >= 5 else NAN
                    if 4 <= R <= rMax:
                        sl = C[j] - d * R; imp = np.arange(r[0], j + 1)
                        # offene 1-Min-FVG im Impuls (juengste)
                        fvg = NAN
                        for k in range(j, r[0] + 1, -1):
                            if d == 1 and L[k] > H[k - 2] and (k == j or L[k + 1:j + 1].min() > H[k - 2]): fvg = (L[k] + H[k - 2]) / 2; break
                            if d == -1 and H[k] < L[k - 2] and (k == j or H[k + 1:j + 1].max() < L[k - 2]): fvg = (H[k] + L[k - 2]) / 2; break
                        ext = H[imp].max() if d == 1 else L[imp].min()
                        lsw = (L[ii[(MI[ii] >= 300) & (ii <= j)]].min() < lonl) if d == 1 else (H[ii[(MI[ii] >= 300) & (ii <= j)]].max() > lonh)
                        res = None; k0 = j + 1; e = O[j + 1]; pe = None; tp = C[j] + d * 2 * R
                        bis630 = ii[(ii > j) & (MI[ii] < 630)]
                        if P["aEin"] == "markt" or (P["aEin"] == "fvg" and not (np.isfinite(fvg) and (C[j] - fvg) * d > TK0)):
                            pass
                        else:
                            lim = fvg if P["aEin"] == "fvg" else ext - d * (0.62 if P["aEin"] == "ote62" else 0.50) * abs(ext - o930)
                            if (lim - sl) * d <= 0 or len(bis630) == 0: k0 = None
                            else:
                                fl = limit_fill(int(bis630[0]), int(bis630[-1]), lim, d, O, H, L, C)
                                if fl is None: k0 = None
                                else: k0, e, pe = fl; tp = e + d * 2 * abs(e - sl)
                        if k0 is not None:
                            if P["aZiel"] == "liq": tp = liq_ziel(e, d, abs(e - sl), (vor[0], onh) if d == 1 else (vor[1], onl), tp)
                            res = handeln(k0, e, d, sl, tp, ende(P["aAus"]), pe)
                        if res is not None and np.isfinite(res[0]):
                            tr.append(dict(merk("A", d, j + 1, C[j], abs(e - sl), dict(fvg=int(np.isfinite(fvg)), lsw=int(lsw))), j_ein=k0, j_aus=res[1], pkt=res[0]))
            # ---- B: Vortages-Ausbruch
            vorher = ii[MI[ii] == 569]; fen = ii[(MI[ii] >= 570) & (MI[ii] < P["bBis"])]
            RB = min(max(0.3 * atr, 4), rMax)
            for lv, d in ((vor[0], 1), (vor[1], -1)):
                if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                if len(hit) == 0: continue
                k = int(hit[0]); pp = pfad(O[k], H[k], L[k], C[k])
                if (d == 1 and O[k] >= lv) or (d == -1 and O[k] <= lv): e = O[k]; pe = list(pp)
                else:
                    q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= lv) or (d == -1 and pp[q] <= lv)); e = lv; pe = [lv] + list(pp[q:])
                sl = lv - d * RB; tp = lv + d * 2 * RB; k0 = k
                if P["bEin"] == "retest":
                    w = fen[(fen > k) & (fen <= k + 60)]
                    fl = limit_fill(int(w[0]), int(w[-1]), lv, d, O, H, L, C) if len(w) else None
                    if fl is None: continue
                    k0, e, pe = fl; tp = lv + d * 2 * RB
                if P["bZiel"] == "liq": tp = liq_ziel(e, d, abs(e - sl), (onh, pwh) if d == 1 else (onl, pwl), tp)
                res = handeln(k0, e, d, sl, tp, ende(P["bAus"]), pe)
                if res is not None and np.isfinite(res[0]):
                    tr.append(dict(merk("B", d, k, lv, abs(e - sl), dict(fvg=0, lsw=0)), j_ein=k0, j_aus=res[1], pkt=res[0]))
        if len(r):
            spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min()); schluss.append(C[r[-1]])
            vorpos = (C[r[-1]] - vor[1]) / (vor[0] - vor[1]) if vor[0] > vor[1] else 0.5
        if len(ii):
            wh = max(wh, H[ii].max()); wl = min(wl, L[ii].min())
            s = ii[MI[ii] >= 1080]; abend = (H[s].max(), L[s].min(), tag) if len(s) else (NAN, NAN, -1)
    T = pd.DataFrame(tr)
    T["usd1"] = (T.pkt - 1.74 * T.f) / T.f * 2.0                                # 1 MNQ, nach Kosten, normiert
    return T.sort_values(["tag", "j_ein"], kind="stable").reset_index(drop=True)

# ------------------------------------------------------------------ Regeln (numba) und Kennzahlen
@numba.njit(cache=True)
def regeln_nb(tag, jein, jaus, usd, limit, maxT):
    n = len(tag); out = np.zeros(n); acc = np.zeros(n, np.bool_); i = 0
    while i < n:
        j = i
        while j < n and tag[j] == tag[i]: j += 1
        cnt = 0
        for k in range(i, j):
            offen = False; geschl = 0.0
            for m in range(i, k):
                if acc[m]:
                    if jaus[m] > jein[k]: offen = True
                    else: geschl += out[m]
            if (limit > 0 and geschl <= -limit) or cnt >= maxT or offen: continue
            out[k] = usd[k]; acc[k] = True; cnt += 1
        i = j
    return out

def tagesreihe(T, kal, qty=None, maske=None):
    X = T if maske is None else T[maske]
    q = 3.0 if qty is None else (qty if maske is None else qty[maske])
    out = regeln_nb(X.tag.to_numpy(np.int64), X.j_ein.to_numpy(np.int64), X.j_aus.to_numpy(np.int64), X.usd1.to_numpy() * q, 600.0, 3)
    y = pd.Series(out).groupby(X.tag.to_numpy()).sum().reindex(kal, fill_value=0.0)
    return y, out

sh = lambda y: float(y.mean() / y.std() * np.sqrt(252)) if np.std(y) > 0 else NAN
def kennz(y, out):
    v = out[out != 0]; eq = np.cumsum(y)
    return dict(sharpe=round(sh(y), 3), mon=round(float(y.sum() / (len(y) / 21.0))), pf=round(v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9), 2),
                n=int((out != 0).sum()), dd=round(float((np.maximum.accumulate(eq) - eq).max())), schlecht=round(float(np.min(y))))

RNG = np.random.default_rng(803)
def boot_p(yb, yv, reps=2000, blk=10):
    a = yb.to_numpy(); b = yv.to_numpy(); n = len(a); nb = n // blk + 1
    st = RNG.integers(0, n - blk, size=(reps, nb)); idx = (st[:, :, None] + np.arange(blk)).reshape(reps, -1)[:, :n]
    A = a[idx]; B = b[idx]
    sa = A.mean(1) / A.std(1); sb = B.mean(1) / B.std(1)
    return float((sb - sa <= 0).mean())

# ------------------------------------------------------------------ Filter / Score
def bedingungen(T):
    d = T.d.to_numpy(); k = T.kurs.to_numpy(); A = (T.bot == "A").to_numpy(); B = ~A
    c = {}
    c["F01"] = (d * (k - T.mo.to_numpy()) > 0)
    c["F02"] = (d * (k - T.o830.to_numpy()) > 0)
    c["F03"] = (d * (k - T.wo.to_numpy()) > 0)
    bias = np.where(T.vorpos > 2 / 3, 1, np.where(T.vorpos < 1 / 3, -1, 0))
    c["F04"] = (bias == 0) | (bias == d); c["_bias"] = bias == d
    pd_ = np.where(T.o930 < T.onm, -1, 1)                                   # -1 = Discount, +1 = Premium
    c["F05"] = B | (pd_ == -d); c["F06"] = B | (pd_ == d)
    c["F07"] = A | ~(((d == 1) & (T.onh >= T.vh)) | ((d == -1) & (T.onl <= T.vl))).to_numpy()
    po3l = (T.tief00 < T.mo - 0.1 * T.atr) & (T.kurs > T.mo); po3s = (T.hoch00 > T.mo + 0.1 * T.atr) & (T.kurs < T.mo)
    c["F08"] = np.where(d == 1, po3l, po3s)
    c["F09"] = B | np.where(d == 1, T.vh - k >= T.R, k - T.vl >= T.R)
    gr = (T.gap.abs() >= 0.1 * T.atr).to_numpy(); sg = np.sign(T.gap.to_numpy())
    c["F10"] = B | ~gr | (sg == -d); c["F11"] = B | ~gr | (sg == d)
    c["F12"] = A | (T.mi.to_numpy() < 660)
    c["F13"] = np.isin(T.wt.to_numpy(), [1, 2, 3])
    c["F14"] = B | (T.fvg.to_numpy() == 1)
    c["F15"] = T.s5.to_numpy() == d
    c["F16"] = T.sd.to_numpy() == d
    c["F17"] = B | (T.lsw.to_numpy() == 1)
    score = c["F01"].astype(int) + c["F02"] + c["F03"] + c["_bias"] + c["F15"] + c["F16"]
    c["S02"] = score >= 3
    teil = {kk: ("A" if kk in ("F05", "F06", "F09", "F10", "F11", "F14", "F17") else "B" if kk in ("F07", "F12") else "AB") for kk in c}
    return c, score, teil

# ------------------------------------------------------------------ Lauf
if __name__ == "__main__":
    t0 = time.time()
    p("r803 - ICT-Bausteine auf den Kern-Bot V2 | Vorab nacht/r803_vorab.json (Commit f8daef5)")
    PER = {"pruefen": ("daten/mnq_1m_db.parquet", False, (2019, 2026)), "lernen": ("daten/nq_1m_db.parquet", True, (2010, 2018))}
    EV = {"E01": dict(aEin="fvg"), "E02": dict(aEin="ote62"), "E03": dict(aEin="ote50"), "E04": dict(bEin="retest"),
          "X01": dict(aZiel="liq"), "X02": dict(bZiel="liq"), "X03": dict(aAus=720, bAus=720), "X04": dict(aAus=660)}
    ERG = {}; YB = {}
    for per, (pfad_d, skal, (j0, j1)) in PER.items():
        D = lade(pfad_d); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
        jahr_tag = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
        kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jahr_tag.get(t, 0) <= j1))
        T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True)
        if per == "pruefen":                                                       # Selbsttest gegen r667-kandidaten() (V2) auf MNQ 2019-24
            P = dict(g["BASIS"], **G["F5"], aRange=True, aZiel=2.0); g.update({k: D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")}); g["TK"] = 0.0; g["KOM"] = 0.0
            Rf = g["kandidaten"](P); Rf = Rf[Rf.tag.isin(kal)]
            p(f"Selbsttest pruefen: r667 {len(Rf)} Kandidaten / Summe {Rf.pkt.sum():,.1f} Pkt | r803 {len(T)} / {T.pkt.sum():,.1f} Pkt")
        yb, ob = tagesreihe(T, kal); YB[per] = yb; kb = kennz(yb, ob)
        p(f"\n=== {per.upper()} {j0}-{j1}: {len(kal)} Handelstage | Kandidaten {len(T)} (A {int((T.bot=='A').sum())}, B {int((T.bot=='B').sum())})")
        p(f"BASIS V2: Sharpe {kb['sharpe']:.2f} | {kb['mon']:+,} $/Monat | PF {kb['pf']} | Trades {kb['n']} | max. Rueckgang {kb['dd']:,} $ | schlechtester Tag {kb['schlecht']:,} $")
        c, score, teil = bedingungen(T)
        for nm in [k for k in VAR]:
            if nm in c or nm == "S01":
                if nm == "S01":
                    q = np.where(score >= 5, 4.0, np.where(score <= 2, 2.0, 3.0)); y, o = tagesreihe(T, kal, qty=q); kept = len(T)
                else:
                    m = np.asarray(c[nm], bool); y, o = tagesreihe(T, kal, maske=m); kept = int(m.sum())
            else:
                Tv = kand(D, dict(BASIS, **EV[nm]), skal); Tv = Tv[Tv.tag.isin(kal)].reset_index(drop=True); y, o = tagesreihe(Tv, kal); kept = len(Tv)
            k = kennz(y, o); pb = boot_p(yb, y) if per == "pruefen" else NAN; pr = NAN
            if per == "pruefen" and nm in c and nm != "S01":
                m = np.asarray(c[nm], bool); el = np.flatnonzero({"A": (T.bot == "A").to_numpy(), "B": (T.bot == "B").to_numpy(), "AB": np.ones(len(T), bool)}[teil[nm]])
                weg = int((~m).sum()); hits = 0
                for _ in range(500):
                    mm = np.ones(len(T), bool); mm[RNG.choice(el, weg, replace=False)] = False
                    hits += sh(tagesreihe(T, kal, maske=mm)[0]) >= k["sharpe"]
                pr = (hits + 1) / 501
            ERG.setdefault(nm, {})[per] = dict(k, kand=kept, p_boot=pb, p_rand=pr)
            p(f"{nm} Sharpe {k['sharpe']:5.2f} ({k['sharpe']-kb['sharpe']:+.2f}) | {k['mon']:+6,} $/M | PF {k['pf']:.2f} | Trades {k['n']:5d} | DD {k['dd']:6,} | Tag {k['schlecht']:6,}"
              + (f" | p_boot {pb:.3f}" if per == "pruefen" else "") + (f" p_zufall {pr:.3f}" if np.isfinite(pr) else ""))
        ERG.setdefault("BASIS", {})[per] = kb
        p(f"[{time.time()-t0:.0f} s]")
    # ---- Urteil
    rows = []
    for nm in VAR:
        L_, P_ = ERG[nm]["lernen"], ERG[nm]["pruefen"]
        pv = max(P_["p_boot"], P_["p_rand"]) if np.isfinite(P_["p_rand"]) else P_["p_boot"]
        rows.append(dict(id=nm, sh_L=L_["sharpe"], sh_P=P_["sharpe"], mon_P=P_["mon"], pf_P=P_["pf"], n_P=P_["n"], dd_P=P_["dd"], tag_P=P_["schlecht"], p=pv))
    R = pd.DataFrame(rows); bL, bP = ERG["BASIS"]["lernen"], ERG["BASIS"]["pruefen"]
    m = len(R); o = np.argsort(R.p.values); adj = np.empty(m); run = 1.0
    for rank in range(m - 1, -1, -1):
        i = o[rank]; run = min(run, R.p.values[i] * m / (rank + 1)); adj[i] = run
    R["p_bh"] = adj
    R["besser_L"] = R.sh_L > bL["sharpe"]; R["besser_P"] = R.sh_P > bP["sharpe"]; R["geld_ok"] = R.mon_P >= 0.75 * bP["mon"]
    R["bestanden"] = R.besser_L & R.besser_P & R.geld_ok & (R.p_bh <= 0.10)
    R.to_csv("nacht/r803_ergebnisse.csv", index=False)
    p(f"\n=== URTEIL (Basis: Lernen Sharpe {bL['sharpe']:.2f} | Pruefen Sharpe {bP['sharpe']:.2f}, {bP['mon']:+,} $/Monat)")
    p(R.round(3).to_string(index=False))
    gut = list(R.id[R.bestanden]); p("\nBESTANDEN:", gut if gut else "keine")
    open("nacht/r803_log.txt", "w").write("\n".join(LOG) + "\n")
