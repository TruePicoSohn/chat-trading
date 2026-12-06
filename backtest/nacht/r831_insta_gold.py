# r831: Instagram-Gold-Bots auf HistData-Ticks 2009-2026. Vorab r831_vorab.json (Commit 81f50d4).
# A = Stop-and-Reverse-Trailer (Reel EK99), B = Stop-Gitter 11+11 (Reel Steev GTS). Mittelkurs JEDER Tick, Stops zum Kurs gefuellt, 01:00-21:30 UTC, flat zum Tagesende.
# v1 (Sekunden-Raster, Fuellung zum Level) ergab Brutto-PF bis 223 = Artefakt (geschenkte Spruenge) -> v2.
# Ergebnis je Tag: Brutto ($ je oz) und Anzahl Runden -> Netto = Brutto - Runden x Kosten.  Aufruf: cd backtest/nacht && python3 r831_insta_gold.py
import glob, sys, numpy as np, pandas as pd, pyarrow.parquet as pq, numba
from daten_sichern import entpacke

@numba.njit(cache=True)
def sar(m, d):
    """Stop-and-Reverse: immer im Markt, Ausstieg/Wende wenn der Kurs d gegen die beste Marke laeuft (Fuellung zum Level, bei Spruengen zum Kurs)."""
    n = len(m); i = 0
    while i < n and abs(m[i] - m[0]) < d: i += 1
    if i >= n: return 0.0, 0
    r = 1 if m[i] > m[0] else -1; e = m[i]; best = m[i]; g = 0.0; k = 0
    for j in range(i, n):
        p = m[j]
        if r == 1:
            if p > best: best = p
            lv = best - d
            if p <= lv:
                g += p - e; k += 1; r = -1; e = p; best = p                                   # Stop = Markt-Fuellung zum ersten Tick jenseits des Levels
        else:
            if p < best: best = p
            lv = best + d
            if p >= lv:
                g += e - p; k += 1; r = 1; e = p; best = p
    g += r * (m[n - 1] - e); k += 1
    return g, k

@numba.njit(cache=True)
def gitter(m, g, N, tp, sl):
    """Stop-Gitter: N Buy-Stops ueber / N Sell-Stops unter p0 im Abstand g; Korb schliessen bei Summe >= tp oder <= -sl (sl < 0 = ohne Stop); dann neu um den Kurs."""
    n = len(m); brut = 0.0; runden = 0
    p0 = m[0]; fb = np.zeros(N, np.bool_); fs = np.zeros(N, np.bool_); eb = np.zeros(N); es = np.zeros(N)
    for j in range(n):
        p = m[j]
        for k in range(N):
            lb = p0 + g * (k + 1); ls = p0 - g * (k + 1)
            if not fb[k] and p >= lb: fb[k] = True; eb[k] = p                                   # Stop-Fuellung zum Kurs, nicht zum Level
            if not fs[k] and p <= ls: fs[k] = True; es[k] = p
        s = 0.0; cnt = 0
        for k in range(N):
            if fb[k]: s += p - eb[k]; cnt += 1
            if fs[k]: s += es[k] - p; cnt += 1
        if cnt > 0 and (s >= tp or (sl > 0 and s <= -sl) or j == n - 1):
            brut += s; runden += cnt; p0 = p
            for k in range(N): fb[k] = False; fs[k] = False
    return brut, runden

A_D = (0.3, 0.5, 1.0, 2.0, 5.0)
B_V = [(g, tm, sm) for g in (0.3, 1.0, 3.0) for tm, sm in ((10, 10), (30, 30), (20, -1))]
dateien = sorted(glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet"))
if len(sys.argv) > 1: dateien = dateien[:int(sys.argv[1])]
zeilen = []
for i, f in enumerate(dateien):
    D = entpacke(pq.read_table(f)); t = D.t.to_numpy() // 1000; mi = ((t % 86400) // 60)
    w = (mi >= 60) & (mi < 1290) & np.isfinite(D.bid.to_numpy() + D.ask.to_numpy())   # fruehe HistData-Jahre: Bid/Ask vertauscht -> nur Mittelkurs nutzen
    if w.sum() < 3600: continue
    t = t[w]; mid = ((D.bid.to_numpy() + D.ask.to_numpy()) / 2)[w]
    m = mid.astype(np.float64)                                                              # jeder Tick (r831 v2: Sekunden-Raster + Level-Fuellung war zu guenstig)
    tag = pd.Timestamp(int(t[0]), unit="s").normalize(); z = {"tag": tag}
    for d in A_D: z[f"A_{d}_g"], z[f"A_{d}_n"] = sar(m, d)
    for g, tm, sm in B_V: z[f"B_{g}_{tm}_{sm}_g"], z[f"B_{g}_{tm}_{sm}_n"] = gitter(m, g, 11, tm * g, sm * g if sm > 0 else -1.0)
    zeilen.append(z)
    if i % 250 == 0: print(f"{i}/{len(dateien)} {tag.date()}", flush=True)
R = pd.DataFrame(zeilen).set_index("tag"); R.to_parquet("r831_tage.parquet")
LOG = []
def q(s): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
q(f"r831 - {len(R)} Tage {R.index[0].date()}..{R.index[-1].date()} | Netto je 1 oz (0,01 Lot) | PF der Tage | Summe in $ je 0,01 Lot")
H1 = R.index.year <= 2017
for nm, sp in [(f"A Stop-and-Reverse d={d}", f"A_{d}") for d in A_D] + [(f"B Gitter g={g} Ziel {tm}g Stop {('%dg' % sm) if sm > 0 else 'keiner'}", f"B_{g}_{tm}_{sm}") for g, tm, sm in B_V]:
    br, nr = R[sp + "_g"], R[sp + "_n"]; txt = []
    for c in (0.10, 0.20, 0.35):
        x = br - nr * c; txt.append(f"Kosten {c:.2f}: PF {pf(x):.2f} ({pf(x[H1]):.2f}/{pf(x[~H1]):.2f}) Summe {x.sum():+8,.0f}")
    q(f"  {nm:38s} Runden/Tag {nr.mean():6.1f} | brutto PF {pf(br):.2f} | " + " | ".join(txt))
ok = [sp for sp in [f"A_{d}" for d in A_D] + [f"B_{g}_{tm}_{sm}" for g, tm, sm in B_V]
      if min(pf((R[sp + "_g"] - R[sp + "_n"] * 0.2)[H1]), pf((R[sp + "_g"] - R[sp + "_n"] * 0.2)[~H1])) > 1.1]
q(f"\n=============== ERGEBNIS r831: bestanden (Kosten 0,20, PF > 1,1 in 2009-17 und 2018-26): {ok or 'keine'}")
open("r831_log.txt", "w").write("\n".join(LOG) + "\n")
