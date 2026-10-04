# Runde 400 (Nutzer: "es gibt 100% eine Loesung, finde es"): systematische Suche nach einer CHoCH-Variante, die mit ECHTER Fuellung funktioniert.
#   Renko aus 1-Min-Schluss (TradingView-Art), Signal = interner LuxAlgo-CHoCH (Laenge Li), Einstieg Market naechster Tick nach Minutenschluss.
#   Filter: Trend = nur in Richtung der Swing-Struktur (Laenge 50, LuxAlgo "swing"); Gegen-CHoCH gegen den Trend schliesst nur (flat).
#   Zeit: Einstiege ganzer Tag (18-16), Auswertung je Sitzung Asien/London/NY (Nutzer: alle Zeiten). Ausstieg: A = kein Stop, BE nach 5 (Nutzer) | B = Stop 2 Steine + BE 5.
#   Boxen 8/10/12/15 Pkt. Lucid-Kosten, 1 MNQ. Pruefung: Lernen 2/3 / Test 1/3, Zufallstest N=100 (beste aller Varianten vs beste auf Zufallskursen).
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def choch_filter(px, mi, box, Li, Ls, trendf, ta, tz, ausstieg):
    im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); em = np.empty(nb + 5); k = 0; e_m = 0
    lvl = px[im[0]]
    leg = np.array([-1, -1]); top = np.array([np.nan, np.nan]); bot = np.array([np.nan, np.nan]); tx = np.array([True, True]); bx = np.array([True, True]); bias = np.array([0, 0])
    LL = np.array([Li, Ls]); pend = 0; pos = 0; e = 0.0; stp = 0.0; j = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= 960: break
        if pend != 0:
            if pos != 0 and (pend == 99 or pos != pend): out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            if pend != 99 and pos == 0 and mi[i] >= ta and mi[i] < tz:
                pos = pend; e = p + pend * TK; e_m = mi[i]; stp = e - pend * 2 * box if ausstieg == 1 else e - pend * 1e9
            pend = 0
        if pos != 0 and (p - e) * pos >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            sig = 0
            for s in range(2):
                L = LL[s]
                if j >= L:
                    hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg[s]
                    if H[j - L] > hh: nl = 0
                    elif Lo[j - L] < ll: nl = 1
                    if nl != leg[s]:
                        if nl == 0: top[s] = H[j - L]; tx[s] = False
                        else: bot[s] = Lo[j - L]; bx[s] = False
                        leg[s] = nl
                if j >= 1 and not tx[s] and C[j] > top[s] and C[j - 1] <= top[s]:
                    tx[s] = True
                    if bias[s] == -1 and s == 0: sig = 1
                    bias[s] = 1
                if j >= 1 and not bx[s] and C[j] < bot[s] and C[j - 1] >= bot[s]:
                    bx[s] = True
                    if bias[s] == 1 and s == 0: sig = -1
                    bias[s] = -1
            if sig != 0:
                if trendf and sig != bias[1]:
                    pend = 99 if pos == -sig else 0      # gegen den grossen Trend: nur schliessen (flat), kein neuer Einstieg
                else: pend = sig
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
SITZ = {"ganzer Tag": (-360, 960), "Asien 18-24": (-360, 0), "London 0-9:30": (0, 570), "NY 9:30-16": (570, 960)}   # Nutzer: alle Zeiten, nicht nur NY
GRID = [(bx, Li, tf, zf, au) for bx in (8.0, 10.0, 12.0, 15.0) for Li in (5, 10) for tf in (0, 1) for zf in (0,) for au in (2, 1)]
def gname(g): bx, Li, tf, zf, au = g; return f"Box {bx:g} L{Li} {'Trendfilter' if tf else 'ohne Filter'} {'NY 9:30-11:30' if zf else 'ganzer Tag'} {'kein Stop+BE5' if au == 2 else 'Stop2+BE5'}"
def grid_tag(pxi, mi, atr=None):
    px = pxi.astype(np.float64) * TK; out = []
    for bx, Li, tf, zf, au in GRID:
        ta, tz = (570, 690) if zf else (-360, 960)
        r, m = choch_filter(px, mi, bx, Li, 50, tf == 1, ta, tz, au); out.append(((r - GEB) * 2, m))
    return out
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) for tg, px, mi in DATA[:NL]]
    return [[pf(np.concatenate([teil(g[c], sn) for g in G])) for c in range(len(GRID))] for sn in SITZ]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), "| Lernen bis", DATA[NL - 1][0], "| Varianten", len(GRID), flush=True)
    G = [grid_tag(px, mi) for tg, px, mi in DATA]
    rows = []
    for c, g in enumerate(GRID):
        v = np.concatenate([x[c][0] for x in G]); vL = np.concatenate([x[c][0] for x in G[:NL]]); vT = np.concatenate([x[c][0] for x in G[NL:]])
        rows.append(dict(Variante=gname(g), Trades_Tag=round(len(v) / len(DATA), 1), WR=f"{(v > 0).mean():.0%}" if len(v) else "-", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF_ges=round(pf(v), 2), PnL_Tag=round(v.sum() / len(DATA), 1)))
    R = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print("\nVORLAEUFIG (ohne Zufallstest), sortiert nach PF Lernen:"); print(R.sort_values("PF_L", ascending=False).to_string(index=False), flush=True)
    PP = perm_mit_speicher(job, 100, "nacht/r400_perm", 3)
    for si, sn in enumerate(SITZ):
        rs = []
        for c, g in enumerate(GRID):
            vL = np.concatenate([teil(x[c], sn) for x in G[:NL]]); vT = np.concatenate([teil(x[c], sn) for x in G[NL:]])
            rs.append(dict(Sitzung=sn, Variante=gname(g), TpT_L=round(len(vL) / NL, 1), PF_L=round(pf(vL), 3), Zufall=round(np.median(PP[:, si, c]), 3), p=round((np.sum(PP[:, si, c] >= pf(vL)) + 1) / 101, 3),
                           TpT_T=round(len(vT) / (len(DATA) - NL), 1), PF_T=round(pf(vT), 3), PnL_T_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
        Q = pd.DataFrame(rs); Q.to_csv(f"nacht/r400_{sn.split()[0].lower()}.csv", index=False)
        bL = int(np.argmax(Q.PF_L.values)); p_opt = (np.sum(PP[:, si, :].max(axis=1) >= Q.PF_L.values[bL]) + 1) / 101
        print(f"\n===== {sn} ====="); print(Q.sort_values("PF_L", ascending=False).head(12).to_string(index=False))
        print(f"OPTIMIERT (beste von {len(GRID)}): {Q.iloc[bL].Variante} PF_L {Q.iloc[bL].PF_L} PF_T {Q.iloc[bL].PF_T} -> p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP[:, si, :].max(axis=1)):.3f}) {'BESTANDEN' if p_opt < 0.01 and Q.iloc[bL].PF_T > 1 else 'nicht bestanden'}", flush=True)
