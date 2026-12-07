# r937: EU50 ORB + leichte Eroeffnung. Vorab r937_vorab.json. Aufruf: cd backtest/nacht && python3 r937_eu50.py
import glob, numpy as np, pandas as pd, numba
s30 = open("r930_orb_indizes_er.py").read()
s30 = s30.replace('s44 = open("r844_orb_indizes.py").read(); exec(s44[s44.index("IDX = {"):s44.index("E = {}")])',
                  'IDX = {"ETXEUR": ("Europe/Berlin", 540, 1050)}\npf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))')
s30 = s30.replace("0.0001 * e", "0.00025 * e").replace("0.0002 * e", "0.0005 * e")
s30 = s30[:s30.index("F = {k[0]")] + 'q(f"r937 - EU50: siehe oben (Kosten 0,025 %, dopp. 0,05 %)")\nopen("r937_log.txt", "w").write("\\n".join(LOG) + "\\n")\n'
exec(s30)
