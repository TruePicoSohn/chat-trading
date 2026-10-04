# Runde 397: Pruefung der Nutzer-Regel "rein bei CHoCH, raus/wenden bei CHoCH, Break-even nach 5 Steinen, KEIN fester Stop" (r396: Box 10 L10 auffaellig)
#   mit Lernen 2/3 / Test 1/3 und Zufallstest N=100 (beste von allen Varianten gegen beste auf Zufallskursen). Echte Fuellung (naechster Tick).
# Frueher Runde 392: wie r391 (LuxAlgo-CHoCH, Stop 2 Steine, Break-even nach 5, Ziel/Wende Gegen-CHoCH, ganzer Tag Asien/London/NY), aber Renko wie im TradingView-Chart des Nutzers:
#   "MNQ 1 · Renko [ATR(14), 5]", Source = Close, Session ETH -> Steine aus 1-MINUTEN-SCHLUSSKURSEN (nicht Ticks), Box aktuell 5 Pkt (= 20 Ticks).
#   TradingView-ATR-Renko: Box = ATR(14) der letzten 14 Kerzen beim Laden, fest fuer die ganze Historie -> Varianten: fest 5 Pkt | fest 10 Pkt | je Tag mittlere 1-Min-ATR des
#   Vortags (nur Vergangenheit; TradingView nimmt die letzten 14 Kerzen beim Laden, das schwankt zu stark). Vergleich: gleiche Boxen aus Ticks.
# Ausfuehrung realistisch: Signal beim Minutenschluss -> Order zum naechsten Tick (+1 Tick Schlupf); Stop/Break-even auf echten Ticks. Lucid 1 $ je Runde, 1 MNQ.
# Pruefung: Lernen 2/3 / Test 1/3, In-Sample-Permutation N=100 (1-Min-Bloecke je Tag), je Sitzung nach Einstiegszeit.
import sys; _s = open("nacht/r391.py").read(); exec(_s[:_s.index("@numba.njit\ndef choch_handel")])
@numba.njit
def minutenschluss(px, mi):
    n = len(px); im = np.empty(n, np.int64); k = 0
    for i in range(n - 1):
        if mi[i + 1] != mi[i]: im[k] = i; k += 1
    im[k] = n - 1; k += 1
    return im[:k]
@numba.njit
def choch_handel2(px, mi, basis, box, L, sl_m, be_st, t0, t1):
    # basis 0 = Ticks, 1 = 1-Minuten-Schlusskurse (TradingView Source Close)
    if basis == 1:
        im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); I = im[Im]
    else:
        I, D, WL, WH = steine(px, box, 2)
    nb = len(I); H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); em = np.empty(nb + 5); k = 0; e_m = 0
    lvl = px[0] if basis == 0 else px[im[0]]
    leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0; pend = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= t1: break
        if pend != 0:                                                     # Order aus dem Signal der Vorkerze, naechster Tick
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            if pos == 0 and mi[i] >= t0: pos = pend; e = p + pend * TK; e_m = mi[i]; stp = e - pend * 2 * box if sl_m == 1 else e - pend * 1e9   # sl_m 2: kein Anfangsstop, nur Break-even
            pend = 0
        if pos != 0 and be_st > 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and sl_m > 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; top_x = False
                    else: bot = Lo[j - L]; bot_x = False
                    leg = nl
            if j >= 1 and not top_x and C[j] > top and C[j - 1] <= top:
                top_x = True
                if bias == -1: pend = 1
                bias = 1
            if j >= 1 and not bot_x and C[j] < bot and C[j - 1] >= bot:
                bot_x = True
                if bias == 1: pend = -1
                bias = -1
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
def atr_vortag(pxi, mi):                                                 # mittlere 1-Minuten-True-Range des Vortags (ganzer Handel), auf Tick gerundet
    px = pxi.astype(float) * TK; sel = mi >= -360; m = mi[sel]; p = px[sel]
    if len(p) < 100: return 5.0
    g = np.r_[0, np.flatnonzero(np.diff(m)) + 1, len(p)]
    Hh = np.array([p[g[i]:g[i + 1]].max() for i in range(len(g) - 1)]); Ll = np.array([p[g[i]:g[i + 1]].min() for i in range(len(g) - 1)]); Cc = np.array([p[g[i + 1] - 1] for i in range(len(g) - 1)])
    tr = np.maximum(Hh[1:] - Ll[1:], np.maximum(abs(Hh[1:] - Cc[:-1]), abs(Ll[1:] - Cc[:-1])))
    return max(TK, round(tr.mean() / TK) * TK)
def teil(g, sn): a, z = SITZ[sn]; r, m = g; return r[(m >= a) & (m < z)]
def perm(pxi, mi, rng):
    dp = np.diff(pxi); bl = np.split(dp, np.flatnonzero(np.diff(mi[1:])) + 1); rng.shuffle(bl)
    return np.concatenate([[pxi[0]], pxi[0] + np.cumsum(np.concatenate(bl))]).astype(np.int32)
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
DATA = []; NL = 0
SITZ = {"ganzer Tag": (-360, 960), "Asien 18-24": (-360, 0), "London 0-9:30": (0, 570), "NY 9:30-16": (570, 960)}
VAR = ((2, 5), (0, 0)); VN = {(2, 5): "ohne Stop, BE5 (Nutzer)", (0, 0): "ohne Stop, ohne BE"}
BN = {0: "Ticks", 1: "1m-Close (TradingView)"}
BOXEN = {"5 Pkt": 5.0, "8 Pkt": 8.0, "10 Pkt": 10.0, "12 Pkt": 12.0, "15 Pkt": 15.0, "20 Pkt": 20.0}
GRID = [(1, bx, L, v) for bx in list(BOXEN) + ["ATR Vortag"] for L in (5, 10, 20, 50) for v in VAR]   # Nutzer: Renko auf 1-Min-Basis (Traditional-Boxen)
def grid_tag(pxi, mi, atr):
    px = pxi.astype(np.float64) * TK; out = []
    for ba, bx, L, v in GRID:
        box = atr if bx == "ATR Vortag" else BOXEN[bx]
        r, m = choch_handel2(px, mi, ba, box, L, v[0], v[1], -360, 960); out.append(((r - GEB) * 2, m))
    return out
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi, at) for tg, px, mi, at in DATA[:NL]]
    return [[pf(np.concatenate([teil(g[c], sn) for g in G])) for c in range(len(GRID))] for sn in SITZ]
def perm_mit_speicher(job, n, ordner, pool_n):
    # Zwischenspeicher: jeder fertige Zufallslauf als Datei -> nach Container-Neustart nur der Rest
    import multiprocessing as mp
    os.makedirs(ordner, exist_ok=True); offen = [k for k in range(n) if not os.path.exists(f"{ordner}/{k}.npy")]
    print(f"Zufallslaeufe: {n - len(offen)} fertig aus Speicher, {len(offen)} offen", flush=True)
    with mp.Pool(pool_n) as pool:
        for k, r in zip(offen, pool.imap(job, offen)): np.save(f"{ordner}/{k}.npy", np.array(r))
    return np.array([np.load(f"{ordner}/{k}.npy") for k in range(n)])
if __name__ == "__main__":
    import multiprocessing as mp
    vor = None
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r:
            DATA.append((tg, *r, atr_vortag(*vor) if vor is not None else 5.0)); vor = r
    NL = int(len(DATA) * 2 / 3); A = np.array([d[3] for d in DATA])
    print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], f"| ATR14-Box Vortag: Median {np.median(A):.2f} Pkt, 10-90% {np.quantile(A, .1):.2f}-{np.quantile(A, .9):.2f}", flush=True)
    G = [grid_tag(px, mi, at) for tg, px, mi, at in DATA]
    PP = perm_mit_speicher(job, 100, "nacht/r397_perm", 2)
    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 400); rows = []; K = []
    for si, sn in enumerate(SITZ):
        for c, (ba, bx, L, v) in enumerate(GRID):
            vL = np.concatenate([teil(g[c], sn) for g in G[:NL]]); vT = np.concatenate([teil(g[c], sn) for g in G[NL:]]); real = pf(vL)
            rows.append(dict(Sitzung=sn, Basis=BN[ba], Box=bx, Laenge=L, Stop=VN[v], TpT_L=round(len(vL) / NL, 1), WR_L=round((vL > 0).mean() * 100) if len(vL) else 0,
                             PF_L=round(real, 3), Zufall=round(np.median(PP[:, si, c]), 3), p=round((np.sum(PP[:, si, c] >= real) + 1) / 101, 3),
                             TpT_T=round(len(vT) / (len(DATA) - NL), 1), WR_T=round((vT > 0).mean() * 100) if len(vT) else 0, PF_T=round(pf(vT), 3), PnL_T_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r397_choch_wende_be5.csv", index=False)
    for si, sn in enumerate(SITZ):
        Q = R[R.Sitzung == sn]; print(f"\n===== {sn} =====\nNUTZER-REGEL (Stop 2 Steine, BE nach 5, Ziel Gegen-CHoCH):"); print(Q[Q.Stop == VN[(2, 5)]].to_string(index=False))
        bL = int(np.argmax(Q.PF_L.values)); p_opt = (np.sum(PP[:, si, :].max(axis=1) >= Q.PF_L.values[bL]) + 1) / 101
        print(f"Optimiert (beste von {len(GRID)}): p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP[:, si, :].max(axis=1)):.3f}) -> {Q.iloc[bL].Basis} {Q.iloc[bL].Box} L{Q.iloc[bL].Laenge} {Q.iloc[bL].Stop} PF_L {Q.iloc[bL].PF_L} PF_T {Q.iloc[bL].PF_T}")
        print(f"Varianten PF_L>1: {(Q.PF_L > 1).mean():.0%} | PF_T>1: {(Q.PF_T > 1).mean():.0%} | p<0,05: {(Q.p < 0.05).mean():.0%}", flush=True)
        for c in sorted({bL, GRID.index((1, "5 Pkt", 5, (2, 5))), GRID.index((1, "10 Pkt", 10, (2, 5))), GRID.index((1, "10 Pkt", 10, (0, 0)))}):
            v = []; dd = []
            for (tg, *_), g in zip(DATA, G): x = teil(g[c], sn); v += list(x); dd += [tg] * len(x)
            ba, bx, L, vv = GRID[c]; K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"{sn} {BN[ba]} {bx} L{L} {VN[vv]}"))
    print("\n=== Kennzahlen (ganzer Zeitraum, 1 MNQ) ==="); print(pd.DataFrame(K).to_string(index=False))
