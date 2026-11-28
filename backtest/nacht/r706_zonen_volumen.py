# r706: r705 (alle Zonen + Absorption 1:1) plus Volumenfilter (Vorab nacht/r706_vorab.json).
# Fuehrt nacht/r705_zonen_absorption.py unveraendert per exec aus und haengt nur Volumen-Merkmale + Volumen-Setups an.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import pandas as pd
from multiprocessing import Pool

src = open("nacht/r705_zonen_absorption.py").read()
haupt = src.split('\nif __name__ == "__main__":')[1]
src = src.split('\nif __name__ == "__main__":')[0]


def ersetze(alt, neu):
    global src
    assert src.count(alt) == 1, alt
    src = src.replace(alt, neu)


# 1) Volumen-Setups anhaengen (bestehende Setups bleiben unveraendert und behalten ihre Indizes)
ersetze('NUTZER = SETUPS.index(dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0))\n',
        'NUTZER = SETUPS.index(dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0))\n'
        'VOLS = [(("rv", 1.5),), (("rv", 2.0),), (("rv", 3.0),), (("dv", 0.3),), (("dv", 0.5),), (("bts", 300),), (("bts", 500),), (("rv", 2.0), ("dv", 0.3))]\n'
        'SETUPS += [dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0, vol=v) for v in VOLS]\n'
        'SETUPS += [dict(art="Abs ohne Zone", tol=4, bed="Haupt", ext=0, vol=(("rv", 2.0),))]\n'
        'VHAUPT = SETUPS.index(dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0, vol=(("rv", 2.0),)))\n'
        'GGSETS = {NUTZER, VHAUPT}\n')
# 2) Kerzenvolumen je 1-Min-Kerze
ersetze('    o, c = P[st], P[en - 1]; ',
        '    CV = np.add.reduceat(S, st).astype(np.float64)\n    o, c = P[st], P[en - 1]; ')
# 3) Merkmale je Kandidat: RVOL, Docht-Anteil, groesster Big Trade im Docht
ersetze('                if len(q): bt = q.pmax.max() if d < 0 else q.pmin.min()\n',
        '                if len(q): bt = q.pmax.max() if d < 0 else q.pmin.min()\n'
        '            bts = float(q.s.max()) if (g is not None and len(q)) else float("nan")\n'
        '            sl = slice(st[k], en[k]); vw = float(S[sl][(P[sl] > ko) if d < 0 else (P[sl] < ku)].sum())\n'
        '            rv = CV[k] / CV[max(0, k - 20):k].mean() if k >= 5 else float("nan")\n')
ersetze('                             poc=POC[k], extrem=(hh[k] if d < 0 else ll[k])))',
        '                             poc=POC[k], extrem=(hh[k] if d < 0 else ll[k]), rv=rv, dv=vw / CV[k], bts=bts))')
# 4) Volumenfilter im Trade-Durchlauf (nur Setups mit vol)
ersetze('                    if not ok: continue\n',
        '                    if not ok: continue\n'
        '                    if S_.get("vol") and not all(kd[a] >= b for a, b in S_["vol"]): continue\n')
# 5) Gegenrichtung (Zufallsrichtung) fuer Nutzer-Regel und V-HAUPT
ersetze('                if si == NUTZER:\n', '                if si in GGSETS:\n')

# in den Namensraum dieses Skripts, damit die Pool-Worker (fork) stufe_a/stufe_b per Name finden
exec(src, globals())
assert SETUPS[NUTZER] == dict(art="Zone+Abs", tol=4, bed="Haupt", ext=0) and len(SETUPS) == 19

if __name__ == "__main__":
    haupt = haupt.replace("r705_roh.pkl", "r706_roh.pkl")
    assert "r706_roh.pkl" in haupt
    import textwrap
    exec(textwrap.dedent(haupt.lstrip(":\n")), globals())
