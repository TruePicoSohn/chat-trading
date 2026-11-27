# r668 Gold: Vorab nacht/r668_vorab.json (Commit c0f49bc). KORRIGIERTE Zeiten. A Eroeffnungsimpuls (03:00/08:20/09:30), B Fenster->Fenster (1.980), C FOMC. NUR TICKS.
import sys, io, contextlib, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
KOST = 0.42; NPL = 50
tsr = lambda s: 0 if s is None else (s - 64800) % 86400
TA_O = {"03:00": 10800, "08:20": 30000, "09:30": 34200}; TA_W = (300, 600, 900, 1800); TA_K = (0.10, 0.15, 0.25); TA_S = (0.25, 0.5)
TB = [None, 72000, 0, 10800, 21600, 30000, 34200, 39600, 48600, 54000, 59100]
nm_ = lambda s: "18:00" if s is None else f"{s // 3600:02d}:{s % 3600 // 60:02d}"
FOMC_Z = (45000, 45900, 50400, 51300, 52200, 55800)

def bewertung(net, jahr, Lsel, Ssel, rng, min_n):
    bl = blk(jahr, net); p = pf_(net)
    plc = np.array([pf_(np.where(rng.random(len(net)) < 0.5, Lsel, Ssel)) for _ in range(NPL)]); p95 = float(np.quantile(plc, 0.95))
    cn = np.where(rng.random(len(net)) < 0.5, Lsel, Ssel); cbl = blk(jahr, cn)
    rob = bool(len(net) >= min_n and p >= 1.15 and sum(b > 0 for b in bl) >= 4 and p > p95)
    coin = bool(len(net) >= min_n and pf_(cn) >= 1.15 and sum(b > 0 for b in cbl) >= 4 and pf_(cn) > p95)
    return dict(N=len(net), PF=round(p, 3), Bl_pos=sum(b > 0 for b in bl), Bl=[round(b) for b in bl], P95=round(p95, 3), robust=rob, muenze=coin,
                min_bl_pf=round(min(pf_(net[(jahr >= j0) & (jahr <= j1)]) for _, j0, j1 in BLOECKE), 3))

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
    zs = {s for s in TB if s is not None} | set(TA_O.values()) | {o + w for o in TA_O.values() for w in TA_W} | {o + 7200 for o in TA_O.values()} | {29700} | set(FOMC_Z)
    zs.discard(60900); zeiten = sorted(zs, key=lambda s: (s - 64800) % 86400) + [60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; atrv = T.ATRv.values; a = T.a.values; nT = len(T); rng = np.random.default_rng(668)
    kcol = lambda s: a if s is None else T[f"k{s}"].values
    print(f"Handelstage {nT} ({jahr.min()}-{jahr.max()})", flush=True)
    LS = {}
    def ls(e_s, x_s, st):
        key = (e_s, x_s, st)
        if key not in LS:
            e = kcol(e_s).astype(np.int64); x = kcol(x_s).astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv); i = np.flatnonzero(ok)
            sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
            L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST; S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) - KOST
            LS[key] = (L, S, ok)
        return LS[key]
    # GNF-0,75 als Referenz (Tagesreihe)
    L, S, ok = ls(30000, 59100, 0.5); k20 = kcol(72000); kE = kcol(30000)
    rG = np.where((k20 >= a) & (kE > k20), MC[np.maximum(kE - 1, 0)] - MO[np.maximum(k20, 0)], np.nan); selG = ok & np.isfinite(rG) & (np.abs(rG) > 0.75 * atrv)
    GNF = np.zeros(nT); GNF[selG] = np.where(rG[selG] > 0, L[selG], S[selG])
    print(f"GNF-0,75 Referenz: N {selG.sum()}, PF {pf_(GNF[selG]):.2f}", flush=True)
    def tagesreihe(sel, net): z = np.zeros(nT); z[np.flatnonzero(sel)] = net; return z
    # ---------------- A ----------------
    zA = []
    for (on, o), w, k, st in itertools.product(TA_O.items(), TA_W, TA_K, TA_S):
        for xn, xs in (("+2h", o + 7200), ("Sitzungsende", 29700 if o == 10800 else 59100)):
            L, S, ok = ls(o + w, xs, st); kO, kW = kcol(o), kcol(o + w)
            r = np.where((kO > a) & (kW > kO), MC[np.maximum(kW - 1, 0)] - MO[np.maximum(kO, 0)], np.nan)
            sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv); net = np.where(r[sel] > 0, L[sel], S[sel])
            if len(net) < 20: continue
            B_ = bewertung(net, jahr[sel], L[sel], S[sel], rng, 100)
            zA.append(dict(Eroeffnung=on, Fenster=w // 60, k=k, Stop=st, Aus=xn, **B_, je_Jahr=round(len(net) / 17.7, 1), usd_mgc=round(10 * net.sum()),
                           korr_GNF=round(np.corrcoef(tagesreihe(sel, net), GNF)[0, 1], 2)))
    A = pd.DataFrame(zA); A.to_csv("nacht/r668_gold_A.csv", index=False)
    print(f"\nA Eroeffnungsimpuls: {len(A)} Varianten, robust {A.robust.sum()} ({100 * A.robust.mean():.1f} %), Muenze {100 * A.muenze.mean():.1f} %")
    for dim in ("Eroeffnung", "Fenster", "k", "Stop", "Aus"):
        G = A.groupby(dim).agg(rob=("robust", "mean"), pf=("PF", "median")); print(f"  je {dim}: " + " | ".join(f"{i}: {100 * r.rob:.0f} % (PF {r.pf:.2f})" for i, r in G.iterrows()))
    print(A.sort_values("min_bl_pf", ascending=False).head(15).to_string(index=False), flush=True)
    # ---------------- B ----------------
    zB = []
    for i_, j_, l_ in itertools.combinations(range(len(TB)), 3):
        s0, s1, x = TB[i_], TB[j_], TB[l_]; lang = (tsr(s1) - tsr(s0)) / 82800.0; k0, k1 = kcol(s0), kcol(s1)
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            L, S, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                if sel.sum() < 20: continue
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    net = np.where(sg * r[sel] > 0, L[sel], S[sel]); B_ = bewertung(net, jahr[sel], L[sel], S[sel], rng, 100)
                    zB.append(dict(Signal=f"{nm_(s0)}-{nm_(s1)}", Handel=f"{nm_(s1)}-{nm_(x)}", Richtung=rich, k=k, Stop=st, **B_, je_Jahr=round(len(net) / 17.7, 1),
                                   usd_mgc=round(10 * net.sum()), korr_GNF=round(np.corrcoef(tagesreihe(sel, net), GNF)[0, 1], 2)))
    B = pd.DataFrame(zB); B.to_csv("nacht/r668_gold_B.csv", index=False)
    print(f"\nB Fenster->Fenster: {len(B)} Varianten, robust {B.robust.sum()} ({100 * B.robust.mean():.1f} %), Muenze {100 * B.muenze.mean():.1f} %")
    for dim in ("Richtung", "k", "Stop"):
        G = B.groupby(dim).agg(rob=("robust", "mean"), pf=("PF", "median")); print(f"  je {dim}: " + " | ".join(f"{i}: {100 * r.rob:.1f} % (PF {r.pf:.2f})" for i, r in G.iterrows()))
    print("  Robust-Anteil je Handelsfenster (%):", (100 * B.groupby("Handel").robust.mean()).round(0).sort_values(ascending=False).head(15).to_dict())
    print("  Robust-Anteil je Signalfenster (%):", (100 * B.groupby("Signal").robust.mean()).round(0).sort_values(ascending=False).head(15).to_dict())
    print("\n  robust, aber KAUM korreliert mit GNF (|r| < 0,3), >= 10 Trades/Jahr:")
    neu = B[B.robust & (B.korr_GNF.abs() < 0.3) & (B.je_Jahr >= 10)].sort_values("min_bl_pf", ascending=False)
    print(neu.head(30).to_string(index=False), flush=True)
    # ---------------- C ----------------
    fomc = sorted({pd.Timestamp(x.strip()) for x in open("nacht/fomc_termine.txt") if x.strip() and not x.startswith("#")})
    PK = {pd.Timestamp(x) for x in ("2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13", "2012-12-12")}
    zeit = lambda f: 45000 if f in PK else (51300 if f < pd.Timestamp("2013-03-01") else 50400)
    tagabs = T.d.values + d0; fd = {(f - pd.Timestamp("2000-01-01")).days: f for f in fomc}; zc = []
    for n_ in range(nT):
        f = fd.get(int(tagabs[n_])); z0 = zeit(f) if f is not None else 50400
        k0, k15, kx = int(T.loc[n_, f"k{z0}"]), int(T.loc[n_, f"k{z0 + 900}"]), int(T.loc[n_, "k55800"])
        if k0 <= a[n_] or k15 <= k0 or kx <= k15: continue
        rr = MC[k15 - 1] - MC[k0 - 1]
        if rr == 0: continue
        sd = 1 if rr > 0 else -1; zc.append((f is not None, jahr[n_], sd * float(MO[kx] - MO[k15])))
    Cd = pd.DataFrame(zc, columns=["fomc", "jahr", "mitte"]); F = Cd[Cd.fomc]; P = Cd[~Cd.fomc]
    for kost in (0.42, 0.22):
        x = F.mitte.values - kost; bl = blk(F.jahr.values, x); ok_ = pf_(x) >= 1.3 and sum(b > 0 for b in bl) >= 3 and pf_(P.mitte.values - kost) <= 1.05
        srt = np.sort(x)[::-1]
        print(f"\nC FOMC (korrigierte Zeiten, Kosten {kost}): {len(F)} Termine, PF {pf_(x):.2f}, Summe {x.sum():+.0f} $/oz, Bloecke {[round(b) for b in bl]}, "
              f"Nicht-FOMC PF {pf_(P.mitte.values - kost):.2f} -> {'BESTANDEN' if ok_ else 'nicht bestanden'} | ohne beste 3: PF {pf_(srt[3:]):.2f}, ohne 5: {pf_(srt[5:]):.2f}")
    # Familienurteil
    print("\nFAMILIEN:")
    for nm, X in (("A Eroeffnungsimpuls", A), ("B Fenster->Fenster", B)):
        r_, c_ = X.robust.mean(), X.muenze.mean(); print(f"  {nm}: robust {100 * r_:.1f} % vs. Muenze {100 * c_:.1f} % -> {'TRAEGT' if r_ >= max(2 * c_, 0.05) else 'traegt nicht'}")
    kand = pd.concat([A.assign(Familie="A"), B.assign(Familie="B")])
    kand = kand[kand.robust & (kand.korr_GNF.abs() < 0.3) & (kand.je_Jahr >= 10)].sort_values("min_bl_pf", ascending=False)
    kand.to_csv("nacht/r668_gold_kandidaten.csv", index=False); print(f"\nNEUE-BAUSTEIN-Kandidaten Gold (vor Familienurteil): {len(kand)}"); print(kand.head(10).to_string(index=False))
