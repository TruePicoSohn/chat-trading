# Runde 175: TIEFENSUCHE AUF TICK-MERKMALEN (Kombinationen aus 1-3 Bedingungen, Drittel-Grenzen nur aus Lernzeit).
# MBT (CME Micro-BTC, Ticks 2025-01..2026-09, rund um die Uhr): Entscheidung zu jeder vollen Stunde NY, Haltedauer 30/60/120/240 Min, Kosten 5 Bp.
#   Lernen 2025-01..2025-09 | Validieren 2025-10..2026-03 | Endpruefung 2026-04..2026-09.
# MNQ (Ticks 2026, 09:15-12:00): Entscheidung 09:45..11:30 alle 15 Min, Haltedauer 15/30/60 Min/bis 11:59, Kosten 1,74 Pkt.
#   Lernen Jan-Apr | Validieren Mai-Jun | Endpruefung Jul-Sep.
# Merkmale: Delta-Anteil, Sweeps netto, grosse Orders netto, Tempo/Volumen relativ, Absorption, Divergenz, Rendite (Fenster 5/15/60 Min).
# Ueberlebt: n_lern>=30, t_lern>3, n_val>=20, t_val>2 (gleiche Richtung). NULL: Tage der Zielrenditen vertauscht.
import sys, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
def panel_mbt():
    F = pd.read_pickle("nacht/r156_F.pkl"); Z, jahr, ok, M = pd.read_pickle("nacht/r156_Z.pkl")
    keep = ["Delta-Anteil 5m", "Delta-Anteil 15m", "Delta-Anteil 60m", "Sweeps netto 15m", "Sweeps netto 60m", "Grosse Orders Delta 15m", "Grosse Orders Delta 60m",
            "Trades rel. 15m", "Trades rel. 60m", "Volumen rel. 60m", "Absorption 15m", "Absorption 60m", "Divergenz 15m", "Divergenz 60m", "Rendite 15m", "Rendite 60m"]
    ny = pd.to_datetime(M.index.to_numpy() * 60, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    lc = np.log(M.c.to_numpy()); lo = np.log(M.o.fillna(M.c).to_numpy()); dstr = ny.strftime("%Y-%m-%d").to_numpy()
    idx = np.flatnonzero((mi % 60 == 0) & ok); tage = np.unique(dstr[idx]); tpos = {t: i for i, t in enumerate(tage)}
    X = {}; Y = {}
    for T in range(0, 1440, 60):
        ii = idx[mi[idx] == T]; di = np.array([tpos[d] for d in dstr[ii]], int)
        feats = {k: np.full(len(tage), np.nan) for k in keep}
        for k in keep: feats[k][di] = F[k].to_numpy()[ii - 1]           # Stand zum Ende der vorigen Minute
        X[T] = feats
        for h in (30, 60, 120, 240):
            y = np.full(len(tage), np.nan); e = ii + h; okk = e < len(lc); y[di[okk]] = (lc[e[okk]] - lo[ii[okk]]) * 1e4; Y[(T, h)] = (y, np.full(len(tage), 5.0))
    per = np.where(tage < "2025-10-01", 0, np.where(tage < "2026-04-01", 1, 2)); return tage, X, Y, per
def panel_mnq():
    M = pd.read_pickle("nacht/r162_M.pkl").reset_index(drop=True); F = pd.read_pickle("nacht/r162_F.pkl").reset_index(drop=True)
    g = M.groupby("tag")
    for w in (5, 15):
        r = F[f"Rendite {w}m"]; dv = g.d.transform(lambda s: s.rolling(w).sum()); F[f"Divergenz {w}m"] = np.sign(r) * -np.sign(dv) * r.abs()
    tage = np.array(sorted(M.tag.unique())); nT = len(tage); L = 165; assert len(M) == nT * L
    lc = np.log(M.c.to_numpy()).reshape(nT, L); lo = np.log(M.o.to_numpy()).reshape(nT, L); mi = M.mi.to_numpy().reshape(nT, L)[0]; px = M.c.to_numpy().reshape(nT, L)
    keep = [c for c in F.columns if c != "Abstand Box-Mitte (Box-Breiten)"]; A = {c: F[c].to_numpy().reshape(nT, L) for c in keep}
    X = {}; Y = {}
    for T in range(585, 691, 15):
        k = int(np.flatnonzero(mi == T)[0]); X[T] = {c: A[c][:, k - 1] for c in keep}
        for h in (15, 30, 60, "bis 11:59"):
            e = (k + h) if h != "bis 11:59" else L - 1
            if e >= L: continue
            Y[(T, h)] = ((lc[:, e] - lo[:, k]) * 1e4, 1.74 / px[:, k] * 1e4)
    per = np.where(tage < "2026-05-01", 0, np.where(tage < "2026-07-01", 1, 2)); return tage, X, Y, per
def bins(X, lern):
    B = {}
    for T, fs in X.items():
        B[T] = {}
        for n, x in fs.items():
            q1, q2 = np.nanquantile(x[lern], [1 / 3, 2 / 3]); b = np.where(x <= q1, 0, np.where(x <= q2, 1, 2)).astype(float); b[~np.isfinite(x)] = np.nan; B[T][n] = b
    return B
def suche(B, Y, per, perm=None, sammle=True):
    namen = list(next(iter(B.values())).keys()); out = []; cnt = 0; ntest = 0
    for (T, h), (y, kost) in Y.items():
        yy = y if perm is None else y[perm]
        for kx in (1, 2, 3):
            for comb in itertools.combinations(namen, kx):
                bs = [B[T][n] for n in comb]; ok = np.all([np.isfinite(b) for b in bs], 0) & np.isfinite(yy)
                code = np.zeros(len(yy), int)
                for b in bs: code = code * 3 + np.nan_to_num(b).astype(int)
                nc = 3 ** kx
                for dr in (1, -1):
                    val = dr * yy - kost; st = []; ntest += nc
                    for p in (0, 1, 2):
                        m_ = ok & (per == p); n = np.bincount(code[m_], minlength=nc); s1 = np.bincount(code[m_], weights=val[m_], minlength=nc); s2 = np.bincount(code[m_], weights=val[m_] ** 2, minlength=nc)
                        mu = s1 / np.maximum(n, 1); sd = np.sqrt(np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-9)); st.append((n, mu, mu / sd * np.sqrt(np.maximum(n, 1))))
                    (n0, m0, t0), (n1, m1, t1), (n2, m2, t2) = st
                    sel = (n0 >= 30) & (t0 > 3) & (n1 >= 20) & (t1 > 2); cnt += int(sel.sum())
                    if sammle:
                        for c in np.flatnonzero(sel):
                            dig = []; c_ = c
                            for _ in range(kx): dig.append(c_ % 3); c_ //= 3
                            out.append(dict(zeit=f"{T // 60:02d}:{T % 60:02d}", H=h, richtung="Long" if dr == 1 else "Short",
                                            regel=" & ".join(f"{a}={'tief mittel hoch'.split()[b]}" for a, b in zip(comb, dig[::-1])),
                                            n_lern=n0[c], bp_lern=m0[c], t_lern=t0[c], n_val=n1[c], bp_val=m1[c], t_val=t1[c], n_test=n2[c], bp_test=m2[c], t_test=t2[c]))
    return cnt, ntest, pd.DataFrame(out)
if __name__ == "__main__":
    mk = sys.argv[1]; NN = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    tage, X, Y, per = panel_mbt() if mk == "MBT" else panel_mnq(); B = bins(X, per == 0)
    cnt, ntest, R = suche(B, Y, per)
    print(f"{mk}: {len(tage)} Tage (Lernen {int((per == 0).sum())}, Validieren {int((per == 1).sum())}, Endpruefung {int((per == 2).sum())}), {ntest:,} Regeln | Ueberlebende: {cnt}", flush=True)
    rng = np.random.default_rng(9); NU = []
    for i in range(NN):
        c_, _, _ = suche(B, Y, per, perm=rng.permutation(len(tage)), sammle=False); NU.append(c_); print(f"  Null {i}: {c_}", flush=True)
    NU = np.array(NU); print(f"NULL: Median {np.median(NU):.0f}, 95% {np.quantile(NU, .95):.0f}, Max {NU.max()} | echt {cnt} -> besser als {(NU < cnt).mean():.0%}")
    R.to_pickle(f"nacht/r175_{mk}.pkl")
    if len(R):
        pd.set_option("display.width", 300); pd.set_option("display.max_rows", 100); pd.set_option("display.max_colwidth", 100)
        print(R.sort_values("t_val", ascending=False).head(40).round(2).to_string(index=False))
        print(f"\nEndpruefung (ungesehen): Anteil Ueberlebende im Plus {(R.bp_test > 0).mean():.0%}, Ø {R.bp_test.mean():+.1f} Bp, Median t {R.t_test.median():+.2f}")
