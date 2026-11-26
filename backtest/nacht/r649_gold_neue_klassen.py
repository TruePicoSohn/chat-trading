# r649: Vorab nacht/r649_vorab.json (Commit 4390ebe). Gold, NUR TICKS (5-s Bid/Ask 2009-03..2026-11, r646-Lader). Hauptkosten MGC (Mitte - 0,22 $/oz), Info Datenspread.
# A Tagestrend intraday, B Nachtbewegung -> NY (Umkehr/Fortsetzung) mit Placebo, C Wochenend-Luecke schliessen, D Crabel NR4/NR7 + COMEX-Eroeffnungsspanne.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
blk = lambda jahr, x: [float(x[(jahr >= j0) & (jahr <= j1)].sum()) for _, j0, j1 in BLOECKE]

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    Z = []
    for a_, b_ in zip(ds, de):
        d = int(DAYR[a_])
        if WT_TAG[d] >= 5: continue
        g = lambda sek: (lambda k: k if k < b_ else -1)(a_ + np.searchsorted(TSR[a_:b_], tsr_(sek)))
        Z.append((d, a_, b_, g(2 * 3600), g(8 * 3600 + 1200), g(8 * 3600 + 3000), g(12 * 3600), g(16 * 3600 + 1500), g(16 * 3600 + 3300)))
    T = pd.DataFrame(Z, columns=["d", "a", "b", "k02", "k0820", "k0850", "k12", "k1625", "kf"])
    T = T[(T.kf > T.a) & (T.k0820 > T.a)].reset_index(drop=True)
    T["jahr"] = JAHR_TAG[T.d.values]; T["wt"] = WT_TAG[T.d.values]
    T["O"] = MO[T.a.values]; T["C"] = MC[T.kf.values - 1]; T["Clast"] = MC[T.b.values - 1]
    T["H"] = [float(MH[a:k].max()) for a, k in zip(T.a, T.kf)]; T["L"] = [float(ML[a:k].min()) for a, k in zip(T.a, T.kf)]
    T["ATR"] = atr(T.H.values, T.L.values, T.C.values, 20); T["ATRv"] = T.ATR.shift(1); nT = len(T)
    print(f"Handelstage {nT}", flush=True)
    def mitte_daten(e, x, sd):
        mid = sd * (MO[x] - MO[e]); dat = np.where(sd > 0, BO[x] - AO[e], BO[e] - AO[x]); return mid.astype(np.float64), dat.astype(np.float64)
    # ---------------- A Tagestrend intraday ----------------
    C = T.C.values; FEN = {"18:00-16:55": ("a", "kf"), "18:00-02:00": ("a", "k02"), "02:00-16:55": ("k02", "kf")}
    SIG = {}
    for n in (20, 50, 100, 200): sma = pd.Series(C).rolling(n).mean().to_numpy(); SIG[f"Schluss > SMA{n}"] = np.r_[0, np.sign(C - sma)[:-1]]
    for n in (20, 60, 120, 250): SIG[f"Momentum {n} T"] = np.r_[0, np.sign(C - pd.Series(C).shift(n).to_numpy())[:-1]]
    def bewerte_a(sig, e, x, langnur):
        ok = (e > 0) & (x > e) & np.isfinite(sig) & (sig != 0)
        if langnur: ok &= sig > 0
        sd = sig[ok].astype(np.int64); mid, dat = mitte_daten(e[ok], x[ok], sd); j = T.jahr.values[ok]
        return block_kz(j, (mid - 0.22) * OZ, (mid - 0.42) * OZ) | {"PF_daten": round(pf_(dat), 3)}
    za = []; rng = np.random.default_rng(649)
    for fn, (ce, cx) in FEN.items():
        e, x = T[ce].values, T[cx].values
        za.append(dict(Fenster=fn, Signal="IMMER LONG", Richtung="nur Long", art="kontrolle", **bewerte_a(np.ones(nT), e, x, True)))
        for snm, sig in SIG.items():
            for rn, ln in (("Long+Short", False), ("nur Long", True)): za.append(dict(Fenster=fn, Signal=snm, Richtung=rn, art="echt", **bewerte_a(sig, e, x, ln)))
        for s_ in range(50):
            flip = rng.random(nT) < 1 / 30; reg = np.where(np.cumsum(flip) % 2 == 0, 1, -1) * (1 if rng.random() < 0.5 else -1)
            for rn, ln in (("Long+Short", False), ("nur Long", True)): za.append(dict(Fenster=fn, Signal=f"MUENZE {s_}", Richtung=rn, art="muenze", **bewerte_a(reg.astype(float), e, x, ln)))
    A = pd.DataFrame(za); A.to_csv("nacht/r649_tagestrend.csv", index=False)
    E_, M_, K_ = A[A.art == "echt"], A[A.art == "muenze"], A[A.art == "kontrolle"].set_index("Fenster")
    E_ = E_.assign(besser_als_long=E_.PF_ges.values > K_.loc[E_.Fenster, "PF_ges"].values); E_["echt_ok"] = E_.robust & E_.besser_als_long
    print(f"\nA Tagestrend intraday: echt {len(E_)}, robust {E_.robust.sum()}, robust UND besser als Immer-Long {E_.echt_ok.sum()} | Muenze robust {M_.robust.sum()}/{len(M_)} "
          f"({100 * M_.robust.mean():.1f} % vs. echt {100 * E_.robust.mean():.1f} %)")
    print("  Immer-Long je Fenster:", {f: (r.PF_ges, r.Bloecke_ok) for f, r in K_.iterrows()})
    cols = ["Fenster", "Signal", "Richtung", "PF_2009-12", "PF_2013-16", "PF_2017-20", "PF_2021-23", "PF_2024-26", "PF_ges", "PF_stress", "PF_daten", "usd_ges", "robust", "besser_als_long"]
    print(E_.sort_values("PF_ges", ascending=False)[cols].head(20).to_string(index=False))
    ok_a = E_.echt_ok.sum() > 0 and E_.robust.mean() >= 3 * max(M_.robust.mean(), 1e-9)
    print(f"URTEIL A: {'ECHT' if ok_a else 'nicht bestanden'}", flush=True)
    # ---------------- B Nacht -> NY ----------------
    ok_t = (T.k0820 > T.a) & (T.k12 > T.k0820) & (T.k1625 > T.k0820) & np.isfinite(T.ATRv); TB = T[ok_t]
    r_on = MC[TB.k0820.values - 1] - TB.O.values; atrv = TB.ATRv.values; jB = TB.jahr.values; zb = []
    for fn, cx in (("08:20-12:00", "k12"), ("08:20-16:25", "k1625")):
        e, x = TB.k0820.values, TB[cx].values; mid_long = (MO[x] - MO[e]).astype(np.float64)
        for k in (0.5, 1.0, 1.5):
            sel = np.abs(r_on) > k * atrv
            for rn, s in (("Umkehr", -1), ("Fortsetzung", 1)):
                sd = s * np.sign(r_on[sel]); net = sd * mid_long[sel] - 0.22; bl = blk(jB[sel], net)
                plc = [pf_(rng.choice([-1, 1], sel.sum()) * mid_long[rng.choice(len(e), sel.sum(), replace=False)] - 0.22) for _ in range(200)]
                ok = pf_(net) >= 1.2 and sum(b_ > 0 for b_ in bl) >= 4 and pf_(net) > np.quantile(plc, 0.95)
                zb.append(dict(Fenster=fn, k=k, Richtung=rn, N=int(sel.sum()), PF=round(pf_(net), 3), Summe_oz=round(net.sum()), Bloecke=[round(b_) for b_ in bl],
                               Placebo95=round(float(np.quantile(plc, 0.95)), 3), bestanden=ok))
    B = pd.DataFrame(zb); print("\nB Nachtbewegung -> NY (MGC):"); print(B.to_string(index=False)); print(f"URTEIL B: {'BESTANDEN: ' + str(B[B.bestanden][['Fenster','k','Richtung']].values.tolist()) if B.bestanden.any() else 'nicht bestanden'}", flush=True)
    # ---------------- C Wochenend-Luecke ----------------
    zc = []
    for i in range(1, nT):
        if not (T.wt[i] == 0 and T.wt[i - 1] == 4 and np.isfinite(T.ATRv[i]) and T.k02[i] > T.a[i] + 1): continue
        a_, k02 = int(T.a[i]), int(T.k02[i]); gap = float(MO[a_] - T.Clast[i - 1]); ziel = float(T.Clast[i - 1]); stop = float(MO[a_]) + gap; e = a_ + 1; ein = float(MO[e]); sd = -np.sign(gap)
        if sd == 0 or sd * (ziel - ein) <= 0: continue
        hi, lo = MH[e:k02], ML[e:k02]
        if sd < 0: hz, hs = np.flatnonzero(lo <= ziel), np.flatnonzero(hi >= stop)
        else: hz, hs = np.flatnonzero(hi >= ziel), np.flatnonzero(lo <= stop)
        iz = hz[0] if len(hz) else 10**9; is_ = hs[0] if len(hs) else 10**9
        aus = stop if is_ <= iz and is_ < 10**9 else (ziel if iz < 10**9 else float(MO[k02]))
        zc.append((T.jahr[i], abs(gap) / T.ATRv[i], sd * (aus - ein) - 0.22, "Stop" if is_ <= iz and is_ < 10**9 else ("Ziel" if iz < 10**9 else "02:00")))
    Cg = pd.DataFrame(zc, columns=["jahr", "g", "net", "grund"]); print("\nC Wochenend-Luecke (MGC):")
    for g in (0.1, 0.25, 0.5):
        X = Cg[Cg.g > g]; bl = blk(X.jahr.values, X.net.values); ok = pf_(X.net.values) >= 1.2 and sum(b_ > 0 for b_ in bl) >= 4
        print(f"  g > {g}: N {len(X)}, Ziel {100 * (X.grund == 'Ziel').mean():.0f} %, Stop {100 * (X.grund == 'Stop').mean():.0f} %, PF {pf_(X.net.values):.2f}, Summe {X.net.sum():+.0f} $/oz, "
              f"je Block {[round(b_) for b_ in bl]} -> {'BESTANDEN' if ok else 'nicht bestanden'}", flush=True)
    # ---------------- D Crabel NR + COMEX-Spanne ----------------
    R = (T.H - T.L).values; zd = []
    for i in range(7, nT):
        k0, k1, k12_, kf = int(T.k0820[i]), int(T.k0850[i]), int(T.k12[i]), int(T.kf[i])
        if not (k0 > T.a[i] and k1 > k0 and k12_ > k1 and kf > k12_): continue
        orh, orl = float(MH[k0:k1].max()), float(ML[k0:k1].min()); up = np.flatnonzero(MH[k1:k12_] > orh); dn = np.flatnonzero(ML[k1:k12_] < orl)
        iu = up[0] if len(up) else 10**9; idn = dn[0] if len(dn) else 10**9
        if iu == idn: continue
        if iu < idn: r = k1 + iu; sd = 1; ein = max(orh, float(MO[r])); stop = orl
        else: r = k1 + idn; sd = -1; ein = min(orl, float(MO[r])); stop = orh
        seg_l, seg_h = ML[r + 1:kf], MH[r + 1:kf]; hs = np.flatnonzero(seg_l <= stop) if sd > 0 else np.flatnonzero(seg_h >= stop)
        if len(hs): rr = r + 1 + hs[0]; aus = min(stop, float(MO[rr])) if sd > 0 else max(stop, float(MO[rr]))
        else: aus = float(MO[kf])
        zd.append((T.jahr[i], R[i - 1] <= R[i - 4:i].min(), R[i - 1] <= R[i - 7:i].min(), sd * (aus - ein) - 0.22))
    Dd = pd.DataFrame(zd, columns=["jahr", "nr4", "nr7", "net"]); pf_alle = pf_(Dd.net.values); print("\nD Crabel NR + COMEX-Eroeffnungsspanne 08:20-08:50 (MGC):")
    for nm, X in (("alle Tage", Dd), ("nach NR4", Dd[Dd.nr4]), ("nach NR7", Dd[Dd.nr7])):
        bl = blk(X.jahr.values, X.net.values); ok = nm != "alle Tage" and pf_(X.net.values) >= 1.2 and sum(b_ > 0 for b_ in bl) >= 4 and pf_(X.net.values) > pf_alle
        print(f"  {nm}: N {len(X)}, Treffer {100 * (X.net > 0).mean():.0f} %, PF {pf_(X.net.values):.2f}, Summe {X.net.sum():+.0f} $/oz, je Block {[round(b_) for b_ in bl]}"
              f"{' -> BESTANDEN' if ok else (' -> nicht bestanden' if nm != 'alle Tage' else '')}", flush=True)
