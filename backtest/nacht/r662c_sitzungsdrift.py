# r662c: Teil C aus r662 (Sitzungsdrift) mit korrigierten Zeiten - im Hauptlauf abgebrochen (Ausgabe-Pipe), hier nachgeholt. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
if __name__ == "__main__":
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [7200, 28800, 43200, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True); jahr = JAHR_TAG[T.d.values]; a = T.a.values
    print("C Sitzungsdrift KORRIGIERT (Mitte, Summe $/oz je Block 2009-12/13-16/17-20/21-23/24-26):")
    for nm, s0, s1 in (("Asien 18-02", None, 7200), ("London 02-08", 7200, 28800), ("NY 08-12", 28800, 43200), ("NY 12-16:55", 43200, 60900)):
        e = a if s0 is None else T[f"k{s0}"].values; x = T[f"k{s1}"].values; ok = (e >= a) & (x > e); mv = np.where(ok, MO[np.maximum(x, 0)] - MO[np.maximum(e, 0)], 0.0)
        b = blk(jahr, mv); print(f"  {nm:13s}: {[round(v) for v in b]}  gleiches Vorzeichen {max(sum(v > 0 for v in b), sum(v < 0 for v in b))}/5, gesamt {sum(b):+.0f}")
