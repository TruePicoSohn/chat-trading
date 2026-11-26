# r650b (nachtraegliche Kontrolle, keine Auswahl): Ist der r649/r650-Effekt echte Fortsetzung oder nur "NY faellt an bewegten Tagen"?
# Gleiche Tage (|Nacht| > k x ATR20), Vergleich: Fortsetzung / immer Short / immer Long / nur Short nach fallender Nacht / nur Long nach steigender Nacht. MGC-Kosten. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
if __name__ == "__main__":
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 50400, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True); jahr = JAHR_TAG[T.d.values]
    for sn, k0 in (("18:00", T.a.values), ("20:00", T.k72000.values)):
        e, x = T.k30000.values, T.k59100.values; ok = (k0 >= T.a.values) & (e > k0) & (x > e) & np.isfinite(T.ATRv.values)
        r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k0, 0)], np.nan); mv = (MO[x] - MO[e]).astype(np.float64)
        print(f"Nacht ab {sn}, Handel 08:20 -> 16:25 (PF / Summe $/oz / Bloecke positiv):")
        for k in (0.0, 0.25, 0.5, 0.75, 1.0):
            sel = ok & (np.abs(r) > k * T.ATRv.values) & (r != 0); up, dn = sel & (r > 0), sel & (r < 0)
            def z(m, sd): n = sd * mv[m] - 0.22; return f"{pf_(n):.2f} / {n.sum():+5.0f} / {sum(b > 0 for b in blk(jahr[m], n))}"
            print(f"  k={k}: N {sel.sum():4d} (auf {up.sum()}, ab {dn.sum()}) | Fortsetzung {z(up, 1)} + {z(dn, -1)} | immer Short {z(sel, -1)} | immer Long {z(sel, 1)} | "
                  f"nach steigender Nacht SHORT {z(up, -1)} | nach fallender Nacht LONG {z(dn, 1)}")
        alle = ok & (r != 0); print(f"  Referenz alle Tage: immer Short {pf_(-mv[alle] - 0.22):.2f}, immer Long {pf_(mv[alle] - 0.22):.2f}")
