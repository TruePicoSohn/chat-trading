# Runde 413 (Nutzer: "du kannst es besser"): Verbesserung der bestandenen London-Strategie (r404/r405: CHoCH-Trend + Limit-Ruecksetzer, Tick-Renko).
#   Neu: Break-even nach 1 Stein Gewinn (an/aus), feineres Raster (Box 36/40/44 Ticks, L 10/12, Limit -2/-3, Ziel 2/3, Stop 2/3),
#   Zeitfenster London 0-9:30 | Asien+London 18:00-9:30 (mehr Trades). Pruefung je Fenster: Walk-Forward (3 Monate Training, Folgemonat) + WF-Zufallstest N=100.
import sys; _s = open("nacht/r404.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def trend_limit_be(px, mi, box_t, L, rr, z, s, be):
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); em = np.empty(nb + 5); k = 0
    lvl = px[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; ziel = 0.0; stp = 0.0; e_m = 0; lim_d = 0; lim = 0.0; ext = 0.0; j = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= 960: break
        if pos == 0 and lim_d != 0 and ((lim_d == 1 and p <= lim - TK) or (lim_d == -1 and p >= lim + TK)):
            pos = lim_d; e = lim; ziel = e + pos * z * box; stp = e - pos * s * box; e_m = mi[i]; lim_d = 0
        if pos != 0:
            if be and (p - e) * pos >= box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp):
                out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            elif (pos == 1 and p >= ziel + TK) or (pos == -1 and p <= ziel - TK):
                out[k] = (ziel - e) * pos; em[k] = e_m; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; tx = False
                    else: bot = Lo[j - L]; bxx = False
                    leg = nl
            flip = 0
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top:
                tx = True
                if bias != 1: flip = 1
                bias = 1
            if j >= 1 and not bxx and C[j] < bot and C[j - 1] >= bot:
                bxx = True
                if bias != -1: flip = -1
                bias = -1
            if flip != 0:
                lim_d = 0; ext = C[j]
                if pos == -flip: out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            if bias != 0 and (C[j] - ext) * bias >= 0:
                ext = C[j]
                if pos == 0: lim_d = bias; lim = ext - bias * rr * box
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
GRID = [(b, L, rr, z, s, be) for b in (36, 40, 44) for L in (10, 12) for rr in (2, 3) for z in (2, 3) for s in (2, 3) for be in (False, True)]
def gname(g): b, L, rr, z, s, be = g; return f"Renko {b}T ({b * TK:g} Pkt) L{L} Limit -{rr} Ziel {z} Stop {s}{' BE1' if be else ''}"
FENSTER = {"London 0-9:30": (0, 570), "Asien+London 18-9:30": (-360, 570)}
def grid_tag(pxi, mi, atr=None):
    px = pxi.astype(np.float64) * TK; out = []
    for g in GRID:
        r, m = trend_limit_be(px, mi, *g); out.append(((r - GEB) * 2, m))
    return out
def fen(g, fn): a, z = FENSTER[fn]; r, m = g; return r[(m >= a) & (m < z)]
def beste(G, idx, fn):
    best = (0.0, -1)
    for c in range(len(GRID)):
        v = np.concatenate([fen(G[d][c], fn) for d in idx])
        if len(v) >= len(idx): best = max(best, (pf(v), c))
    return best
def wf(G, MON, fn):
    um = sorted(set(MON)); v = []; wahl = []; tage = []
    for i in range(3, len(um)):
        tr = [d for d, m in enumerate(MON) if m in um[i - 3:i]]; c = beste(G, tr, fn)[1]; wahl.append(c)
        if c >= 0:
            for d, m in enumerate(MON):
                if m == um[i]: x = fen(G[d][c], fn); v += list(x); tage += [DATA[d][0]] * len(x)
    return pf(v), np.array(v), wahl, tage
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) if d in NACH else GG[d] for d, (tg, px, mi) in enumerate(DATA)]
    return [wf(G, MON, fn)[0] for fn in FENSTER]
if __name__ == "__main__":
    from metriken import kennzahlen
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    MON = [d[0][:7] for d in DATA]; um = sorted(set(MON)); NACH = set(d for d, m in enumerate(MON) if m not in um[:3]); T = len(NACH)
    GG = [grid_tag(px, mi) for tg, px, mi in DATA]
    ERG = {}
    for fn in FENSTER:
        p_wf, v, wahl, tage = wf(GG, MON, fn); ERG[fn] = p_wf
        print(f"\nWALK-FORWARD {fn}: PF {p_wf:.3f} | {len(v) / T:.1f} Trades/Tag | WR {(v > 0).mean():.0%} | {v.sum() / T:+.1f} $/Tag je MNQ", flush=True)
        for m, c in zip(um[3:], wahl): print(f"  {m}: {gname(GRID[c]) if c >= 0 else '-'}", flush=True)
        print(pd.DataFrame([kennzahlen(list(v), tage, [DATA[d][0] for d in sorted(NACH)], f"WF {fn}")]).to_string(index=False), flush=True)
    PP = perm_mit_speicher(job, 100, "nacht/r413_perm", 3)
    for k, fn in enumerate(FENSTER):
        pv = (np.sum(PP[:, k] >= ERG[fn]) + 1) / 101
        print(f"WF-Zufallstest {fn}: p {pv:.3f} (Zufall Median {np.median(PP[:, k]):.3f}, 95 % {np.quantile(PP[:, k], 0.95):.3f}) -> {'BESTANDEN' if pv < 0.05 and ERG[fn] > 1 else 'nicht bestanden'}", flush=True)
