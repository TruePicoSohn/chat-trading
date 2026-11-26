# r652: Vorab nacht/r652_vorab.json. Fortsetzung/Umkehr an Gold-Sitzungsuebergaengen T1-T5 mit Placebo. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 2 * 3600, 8 * 3600, 30000, 43200, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    jahr = JAHR_TAG[T.d.values]; atrv = T.ATRv.values; a = T.a.values; nT = len(T); rng = np.random.default_rng(652)
    k = {n: T[f"k{v}"].values for n, v in (("20", 72000), ("02", 7200), ("08", 28800), ("0820", 30000), ("12", 43200), ("1625", 59100))}
    nxt = lambda arr: np.r_[arr[1:], -1]                                                                 # naechster Handelstag (Folgezeile)
    folge = np.r_[(T.d.values[1:] - T.d.values[:-1]) <= 3, False]                                       # Folgezeile ist der naechste Handelstag (Wochenende erlaubt)
    U = {"T1 Asien->London": (k["20"], k["02"], k["02"], k["08"], np.ones(nT, bool)),
         "T2 London->NY": (k["02"], k["0820"], k["0820"], k["1625"], np.ones(nT, bool)),
         "T3 NY-Vormittag->Nachmittag": (k["0820"], k["12"], k["12"], k["1625"], np.ones(nT, bool)),
         "T4 NY-Tag->naechste Asien-Nacht": (k["0820"], k["1625"], nxt(a), nxt(k["02"]), folge),
         "T5 Ganzer Tag->naechste Asien-Nacht": (a, k["1625"], nxt(a), nxt(k["02"]), folge)}
    z = []
    for un, (s0, s1, e, x, fo) in U.items():
        ok = fo & (s0 >= a) & (s1 > s0) & (e >= 0) & (x > e) & np.isfinite(atrv)
        sig = np.where(ok, MC[np.maximum(s1 - 1, 0)] - MO[np.maximum(s0, 0)], 0.0); mv = np.where(ok, MO[np.maximum(x, 0)] - MO[np.maximum(e, 0)], 0.0).astype(np.float64)
        for kk in (0.25, 0.5, 0.75, 1.0):
            sel = ok & (np.abs(sig) > kk * atrv) & (sig != 0)
            for rn, sgn in (("Fortsetzung", 1), ("Umkehr", -1)):
                net = sgn * np.sign(sig[sel]) * mv[sel] - 0.22; bl = blk(jahr[sel], net)
                plc = [pf_(rng.choice([-1, 1], sel.sum()) * mv[sel] - 0.22) for _ in range(200)]; p95 = float(np.quantile(plc, 0.95))
                z.append(dict(Uebergang=un, k=kk, Richtung=rn, N=int(sel.sum()), PF=round(pf_(net), 3), Bloecke=[round(b) for b in bl], Placebo95=round(p95, 3),
                              robust=bool(pf_(net) >= 1.15 and sum(b > 0 for b in bl) >= 4 and pf_(net) > p95)))
    Z = pd.DataFrame(z); Z.to_csv("nacht/r652_uebergaenge.csv", index=False); print(Z.to_string(index=False))
    print("\nURTEIL je Uebergang:")
    for un, G in Z.groupby("Uebergang", sort=False):
        for rn in ("Fortsetzung", "Umkehr"):
            n = G[(G.Richtung == rn) & G.robust].shape[0]
            if n: print(f"  {un} {rn}: {n}/4 k-Stufen robust -> {'ECHT' if n >= 2 else 'zu duenn'}")
    print("  (nicht genannte Uebergaenge/Richtungen: 0 robuste Stufen)")
