# r653: Vorab nacht/r653_vorab.json. A ORB 08:20 mit Nachtfilter (enger Stop), B GNF mit engerem Stop. NUR TICKS, MGC-Kosten.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 30900, 31800, 43200, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; atrv = T.ATRv.values; a = T.a.values; k20, k0820, k12, k1625 = T.k72000.values, T.k30000.values, T.k43200.values, T.k59100.values
    ok0 = (k20 >= a) & (k0820 > k20) & (k12 > k0820) & (k1625 > k12) & np.isfinite(atrv)
    r = np.where(ok0, MC[np.maximum(k0820 - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); jahre = 17.7
    # ---- A ----
    z = []
    for spn, kend in (("08:20-08:35", T.k30900.values), ("08:20-08:50", T.k31800.values)):
        rows = []
        for i in np.flatnonzero(ok0 & (kend > k0820) & (k12 > kend)):
            k0, k1, kx, kz = int(k0820[i]), int(kend[i]), int(k12[i]), int(k1625[i]); orh, orl = float(MH[k0:k1].max()), float(ML[k0:k1].min())
            up = np.flatnonzero(MH[k1:kx] > orh); dn = np.flatnonzero(ML[k1:kx] < orl); iu = up[0] if len(up) else 10**9; idn = dn[0] if len(dn) else 10**9
            if iu == idn: continue
            if iu < idn: rr = k1 + iu; sd = 1; ein = max(orh, float(MO[rr]))
            else: rr = k1 + idn; sd = -1; ein = min(orl, float(MO[rr]))
            for stn in ("Gegenseite", "Mitte"):
                st = (orl if sd > 0 else orh) if stn == "Gegenseite" else (orh + orl) / 2; risiko = abs(ein - st)
                if risiko <= 0: continue
                seg = ML[rr + 1:kz] if sd > 0 else MH[rr + 1:kz]; hs = np.flatnonzero(seg <= st) if sd > 0 else np.flatnonzero(seg >= st)
                aus = (min(st, float(MO[rr + 1 + hs[0]])) if sd > 0 else max(st, float(MO[rr + 1 + hs[0]]))) if len(hs) else float(MO[kz])
                net = sd * (aus - ein) - 0.22; rows.append((i, stn, sd, net, net / (risiko + 0.22)))
        Rw = pd.DataFrame(rows, columns=["i", "stop", "sd", "net", "R"])
        for kk in (0.0, 0.25, 0.5, 0.75):
            for stn in ("Gegenseite", "Mitte"):
                X = Rw[Rw.stop == stn]; q = np.abs(r[X.i.values]) > kk * atrv[X.i.values]; mit = (np.sign(r[X.i.values]) == X.sd.values) & q; geg = (np.sign(r[X.i.values]) == -X.sd.values) & q
                for rich, m in (("mit Nacht", mit), ("GEGEN Nacht", geg)):
                    Y = X[m]; bl = blk(jahr[Y.i.values], Y.net.values)
                    z.append(dict(Spanne=spn, k=kk, Stop=stn, Richtung=rich, N=len(Y), PF=round(pf_(Y.net.values), 3), Bl_pos=sum(b > 0 for b in bl), Bloecke=[round(b) for b in bl],
                                  R_je_Trade=round(Y.R.mean(), 3), R_je_Jahr=round(Y.R.sum() / jahre, 1), robust=bool(pf_(Y.net.values) >= 1.2 and sum(b > 0 for b in bl) >= 4)))
    A = pd.DataFrame(z); A.to_csv("nacht/r653_orb_nachtfilter.csv", index=False); print(A.to_string(index=False))
    mitv = A[(A.Richtung == "mit Nacht") & (A.k > 0)]; gegv = A[(A.Richtung == "GEGEN Nacht") & (A.k > 0)]
    print(f"\nURTEIL A: robust mit Nacht (k>0) {mitv.robust.sum()}/12, gegen Nacht {gegv.robust.sum()}/12 -> {'FILTER WIRKT' if mitv.robust.sum() >= 4 and gegv.robust.sum() == 0 else 'nicht bestanden'}")
    # ---- B ----
    e, x = k0820, k1625; sel = ok0 & (np.abs(r) > 0.5 * atrv); i = np.flatnonzero(sel); sd = np.sign(r[i]).astype(np.int64)
    print("\nB GNF (k 0,5) mit engerem Stop (R = Stopabstand + Kosten):")
    for m in (0.25, 0.5, 0.75, 1.0):
        net = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, m * atrv[i], MO, MH, ML) - 0.22; R = net / (m * atrv[i] + 0.22); bl = blk(jahr[i], net)
        print(f"  Stop {m} ATR: N {len(i)}, PF {pf_(net):.2f}, Bloecke {[round(b) for b in bl]}, Treffer {100 * (net > 0).mean():.0f} %, {R.mean():+.3f} R/Trade, {R.sum() / jahre:+.1f} R/Jahr")
