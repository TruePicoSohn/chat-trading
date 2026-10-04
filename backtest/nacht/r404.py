# Runde 404 (Nutzer: "recherchiere mehr, hoer erst auf wenn du was findest"): CHoCH-Trend (Nutzer-Idee) + Limit-Einstieg im Ruecksetzer (bisher einziger Hebel, r376b London bestanden).
#   Renko auf Ticks (Box b Ticks), LuxAlgo-Struktur Laenge L -> Trend. Im Aufwaertstrend: nach jedem neuen Stein-Hoch Limit-Kauf rr Steine darunter
#   (gefuellt erst 1 Tick durch), Ziel z Steine (Limit, 1 Tick durch), Stop s Steine unter Einstieg (+1 Tick Schlupf), raus bei Gegen-CHoCH (Market). Abwaerts spiegelbildlich.
#   Ganzer Tag 18:00-16:00 (Asien/London/NY), 1 Position, Lucid-Kosten, 1 MNQ. Pruefung: Lernen 2/3 / Test 1/3, Zufallstest N=100 je Sitzung (beste von allen vs beste auf Zufallskursen).
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def trend_limit(px, mi, box_t, L, rr, z, s):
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
            if bias != 0 and (C[j] - ext) * bias >= 0:          # neues Extrem im Trend -> Limit im Ruecksetzer neu setzen
                ext = C[j]
                if pos == 0: lim_d = bias; lim = ext - bias * rr * box
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
GRID = [(b, L, rr, z, s) for b in (16, 24, 32, 40) for L in (5, 10) for rr in (2, 3) for z in (2, 3, 4) for s in (2, 3)]
def gname(g): b, L, rr, z, s = g; return f"Renko {b}T ({b * TK:g} Pkt) L{L} Limit -{rr} Ziel {z} Stop {s}"
def grid_tag(pxi, mi, atr=None):
    px = pxi.astype(np.float64) * TK; out = []
    for b, L, rr, z, s in GRID:
        r, m = trend_limit(px, mi, b, L, rr, z, s); out.append(((r - GEB) * 2, m))
    return out
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) for tg, px, mi in DATA[:NL]]
    return [[pf(np.concatenate([teil(g[c], sn) for g in G])) for c in range(len(GRID))] for sn in SITZ]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); T = len(DATA); print("Tage", T, "| Lernen bis", DATA[NL - 1][0], "| Varianten", len(GRID), flush=True)
    G = [grid_tag(px, mi) for tg, px, mi in DATA]
    rows = []
    for si, sn in enumerate(SITZ):
        for c, g in enumerate(GRID):
            vL = np.concatenate([teil(x[c], sn) for x in G[:NL]]); vT = np.concatenate([teil(x[c], sn) for x in G[NL:]]); v = np.r_[vL, vT]
            rows.append(dict(Sitzung=sn, Variante=gname(g), Trades_Tag=round(len(v) / T, 1), WR=f"{(v > 0).mean():.0%}" if len(v) else "-", PF_L=round(pf(vL), 3), PF_T=round(pf(vT), 3), PF=round(pf(v), 3), PnL_Tag=round(v.sum() / T, 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r404_vorlaeufig.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print("\nVORLAEUFIG: je Sitzung Top 8 nach PF Lernen (mit PF Test daneben)")
    for sn in SITZ: print(f"--- {sn}"); print(R[R.Sitzung == sn].sort_values("PF_L", ascending=False).head(8).to_string(index=False), flush=True)
    print(f"\nVarianten mit PF_L > 1 UND PF_T > 1: " + ", ".join(f"{sn}: {((R.Sitzung == sn) & (R.PF_L > 1) & (R.PF_T > 1)).sum()}" for sn in SITZ), flush=True)
    PP = perm_mit_speicher(job, 100, "nacht/r404_perm", 3)
    for si, sn in enumerate(SITZ):
        Q = R[R.Sitzung == sn].reset_index(drop=True); Q["Zufall"] = np.median(PP[:, si, :], axis=0).round(3); Q["p"] = [(np.sum(PP[:, si, c] >= Q.PF_L[c]) + 1) / 101 for c in range(len(GRID))]
        bL = int(np.argmax(Q.PF_L.values)); p_opt = (np.sum(PP[:, si, :].max(axis=1) >= Q.PF_L.values[bL]) + 1) / 101
        Q.to_csv(f"nacht/r404_{sn.split()[0].lower()}.csv", index=False)
        print(f"\n===== {sn} ====="); print(Q.sort_values("PF_L", ascending=False).head(10).to_string(index=False))
        print(f"OPTIMIERT: {Q.Variante[bL]} PF_L {Q.PF_L[bL]} PF_T {Q.PF_T[bL]} {Q.Trades_Tag[bL]}/Tag -> p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP[:, si, :].max(axis=1)):.3f}) {'BESTANDEN' if p_opt < 0.01 and Q.PF_T[bL] > 1 else 'nicht bestanden'}", flush=True)
