# Runde 503: Ausstiegsvarianten fuer die robusten Gold-Familien (MSS Asien + Trend, AsienRange NY + Trend + ADX) auf echten Ticks.
# Ziel 1/1,5/2/3/4R/keins, Break-even ab 1/1,5R, Trailing (Abstand 1/2R ab 1R Gewinn), Zeitstopp 1/2/4 h. Auswahl NUR nach Lernteil, Testteil zur Bestaetigung.
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, zickzack_mss
from r481_ict_grid import flat_zeit, KOSTEN
from r502_goldkern_nachbarn import rahmen, fenster, spanne, sig_ausbruch, sig_mss
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
TEST = int(pd.Timestamp("2026-07-28").timestamp())

@numba.njit(cache=True)
def ausfuehren2(s0, c, hi, lo, e_sec, e_dir, e_ref, e_stop, e_flat, kosten, rr, be, trail, zeit):
    n = len(c); m = len(e_sec); R = np.full(m, np.nan); t_ein = np.full(m, -1, np.int64); frei = -1
    for k in range(m):
        i = e_sec[k] - s0 + 1
        if i <= frei or i >= n - 2: continue
        d = e_dir[k]; ein = c[i]; risiko = abs(ein - e_stop[k])
        if risiko <= 0: continue
        sl = e_stop[k]; tp = ein + d * risiko * rr if rr > 0 else (np.inf if d == 1 else -np.inf)
        flat = e_flat[k] - s0; ende = i + zeit if zeit > 0 else n; aus = np.nan; q = i + 1; best = 0.0
        while q < n:
            if q >= flat or q >= ende: aus = c[q]; break
            if (d == 1 and lo[q] <= sl) or (d == -1 and hi[q] >= sl): aus = sl; break
            if (d == 1 and hi[q] >= tp) or (d == -1 and lo[q] <= tp): aus = tp; break
            fav = (hi[q] - ein) / risiko if d == 1 else (ein - lo[q]) / risiko
            if fav > best: best = fav
            if be > 0 and best >= be:
                nsl = ein + d * kosten
                if (d == 1 and nsl > sl) or (d == -1 and nsl < sl): sl = nsl
            if trail > 0 and best >= 1.0:
                nsl = ein + d * (best - trail) * risiko
                if (d == 1 and nsl > sl) or (d == -1 and nsl < sl): sl = nsl
            q += 1
        if np.isnan(aus): continue
        R[k] = ((aus - ein) * d - kosten) / risiko; t_ein[k] = i + s0; frei = q
    return R, t_ein

if __name__ == "__main__":
    zeilen = []
    for asset in ("XAU", "XAG"):
        s0, c1, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]; R15 = rahmen(kerzen(asset, 15))
        mss, bos, sh, sl = zickzack_mss(R15["h"], R15["l"], R15["c"], 5)
        lh, ll = spanne(R15, 1200, 0)
        FAM = {"MSS Asien": sig_mss(R15, mss, sh, sl, fenster(R15["mi"], 1200, 0), 0.5, 200, 15),
               "AsienRange NY": sig_ausbruch(R15, lh, ll, fenster(R15["mi"], 420, 690), 20, 1.5, 200, 15)}
        for fam, S in FAM.items():
            S = S[np.argsort(S[:, 0], kind="stable")]; sec = S[:, 0].astype(np.int64); fl = flat_zeit(sec)
            for rr, be, tr, zt in itertools.product((1.0, 1.5, 2.0, 3.0, 4.0, 0.0), (0.0, 1.0, 1.5), (0.0, 1.0, 2.0), (0, 3600, 7200, 14400)):
                if rr and tr and tr >= rr: continue
                Rr, te = ausfuehren2(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 3], S[:, 4], fl, kosten, rr, be, tr, zt)
                ok = np.isfinite(Rr); r = Rr[ok]; L = te[ok] < TEST
                zeilen.append(dict(asset=asset, fam=fam, rr=rr, be=be, trail=tr, zeit=zt, n=len(r), R_lern=r[L].sum(), R_test=r[~L].sum(),
                                   pf_lern=pf(r[L]), pf_test=pf(r[~L]), rj_lern=r[L].mean(), rj_test=r[~L].mean()))
        del c1, hi, lo
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r503_ausstiege.csv", index=False)
    pd.set_option("display.width", 200)
    for (a, f), g in Z.groupby(["asset", "fam"]):
        b = g[(g.rr == 2) & (g.be == 0) & (g.trail == 0) & (g.zeit == 0)].iloc[0]
        print(f"\n=== {a} {f}: {len(g)} Varianten | Basis 2R: Lern PF {b.pf_lern:.2f} ({b.rj_lern:+.3f} R/Trade), Test PF {b.pf_test:.2f} ({b.rj_test:+.3f}) | "
              f"Test-Median aller Varianten PF {g.pf_test.median():.2f}, {(g.pf_test > 1).mean():.0%} > 1")
        top = g.sort_values("rj_lern", ascending=False).head(6)
        print(top[["rr", "be", "trail", "zeit", "n", "pf_lern", "rj_lern", "pf_test", "rj_test"]].to_string(index=False, float_format=lambda v: f"{v:.3f}"))
        for spalte in ("rr", "be", "trail", "zeit"):
            print(f"  {spalte}: " + " | ".join(f"{k}: Lern {v.rj_lern.mean():+.3f} Test {v.rj_test.mean():+.3f}" for k, v in g.groupby(spalte)))
