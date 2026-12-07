# r930b (Kosten-/Korrelations-Check zu r930): US500 und HK50 mit Kosten aus r785 (0,01 % / 0,04 %) und doppelt; Tages-Korrelation zum Nasdaq-ORB; R je Jahr.
# Aufruf: cd backtest/nacht && python3 r930b_kosten_korr.py
import glob, numpy as np, pandas as pd, numba
s30 = open("r930_orb_indizes_er.py").read()
s30 = s30.replace("if sym == \"NSXUSD\": continue", "if sym not in (\"SPXUSD\", \"HKXHKD\", \"NSXUSD\"): continue")
s30 = s30.replace("r1=(p - 0.0001 * e) / (0.1 * atr) if np.isfinite(p) else np.nan, r2=(p - 0.0002 * e) / (0.1 * atr) if np.isfinite(p) else np.nan",
                  "r1=(p - KO[sym] * e) / (0.1 * atr) if np.isfinite(p) else np.nan, r2=(p - 2 * KO[sym] * e) / (0.1 * atr) if np.isfinite(p) else np.nan")
s30 = s30.replace("E = {}\n", "E = {}; KO = {'SPXUSD': 0.0001, 'HKXHKD': 0.0004, 'NSXUSD': 0.0001}; ALLE = {}\n", 1)
s30 = s30.replace("    for v, X in ((\"U\", R), (\"F\", R[R.rel > 1])):", "    ALLE[sym] = R[R.rel > 1].r1\n    for v, X in ((\"U\", R), (\"F\", R[R.rel > 1])):")
s30 = s30[:s30.index("F = {k[0]")]
exec(s30)
q("\n  r930b - Kosten r785 (US500 0,01 %, HK50 0,04 %), Werte oben = mit diesen Kosten; dopp.K = doppelte Kosten")
for a, b in (("SPXUSD", "NSXUSD"), ("HKXHKD", "NSXUSD"), ("SPXUSD", "HKXHKD")):
    j = ALLE[a].index.intersection(ALLE[b].index); q(f"  Korrelation Tages-R {a} vs {b} (beide mit ER5): {ALLE[a][j].corr(ALLE[b][j]):+.2f} | gemeinsame Tage {len(j)} von {len(ALLE[a])}")
for s in ("SPXUSD", "HKXHKD"):
    x = ALLE[s]; jj = x.groupby(x.index.year).sum(); q(f"  {s} mit ER5 je Jahr (R): " + " ".join(f"{y}:{v:+.0f}" for y, v in jj.items()) + f" | Jahre im Plus {(jj > 0).sum()}/{len(jj)}")
pd.DataFrame(ALLE).to_parquet("r930b_orb_er.parquet"); open("r930b_log.txt", "w").write("\n".join(LOG) + "\n")
