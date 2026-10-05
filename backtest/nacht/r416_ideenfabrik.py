# Runde 416 (Nutzer: "100 neue Wege suchen, neue Ideen testen"): Ideen-Fabrik an den in r415 gefundenen Schwachstellen (Stop-Dochte, Einstiegspreis).
#   648 Varianten: Box 4/5/6/8 | L 3/5/7 | Einstieg Market / Limit auf Steinpreis | Stop-Pruefung auf Schlusskurs 1/3/5 Min (+ Notstop 3x) | Stop 2/3/4 Steine | BE aus/3/5.
#   LuxAlgo-CHoCH auf Renko aus 1-Min-Schluss (wie TradingView), Gegen-CHoCH = Market raus + neu. Echte Ticks Jan-Sep 2026, 1 MNQ, Lucid-Kosten.
#   Bewertung: Walk-Forward (beste Variante der 3 Vormonate, Handel im Folgemonat). Ergebnisse je Variante laufend gespeichert (Container-Neustarts).
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def fabrik(px, am, box, L, ein_m, tf, sl_st, be_st):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); tg = np.empty(nb * 2 + 5); k = 0
    lvl = pm[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; e_t = 0; pend = 0; pend_ex = 0; lim_d = 0; lim = 0.0; lim_j = 0; j = 0; raus = False
    for i in range(len(px)):
        p = px[i]
        if raus and pos != 0: out[k] = (p - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
        raus = False
        if pend_ex != 0:
            if pos == -pend_ex: out[k] = (p - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
            pend_ex = 0
        if ein_m == 1 and pend != 0:
            if pos == 0: pos = pend; e = p + pend * TK; stp = e - pend * sl_st * box; e_t = am[i]
            pend = 0
        if ein_m == 2 and lim_d != 0 and pos == 0 and ((lim_d == 1 and p <= lim - TK) or (lim_d == -1 and p >= lim + TK)):
            pos = lim_d; e = lim; stp = e - pos * sl_st * box; e_t = am[i]; lim_d = 0
        if pos != 0:
            ns = e - pos * 3 * sl_st * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns):
                out[k] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
        ende_min = i + 1 >= len(px) or am[i + 1] != am[i]
        if ende_min and pos != 0 and (am[i] + 100000) % tf == tf - 1:
            if be_st > 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): raus = True
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if ein_m == 2 and lim_d != 0 and j - lim_j >= 3: lim_d = 0
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; tx = False
                    else: bot = Lo[j - L]; bxx = False
                    leg = nl
            sig = 0
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top:
                tx = True
                if bias == -1: sig = 1
                bias = 1
            if j >= 1 and not bxx and C[j] < bot and C[j - 1] >= bot:
                bxx = True
                if bias == 1: sig = -1
                bias = -1
            if sig != 0:
                pend_ex = sig
                if ein_m == 1: pend = sig
                else: lim_d = sig; lim = C[j]; lim_j = j
            j += 1
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; tg[k] = e_t; k += 1
    return out[:k], tg[:k]
GRID = [(b, L, em_, tf, sl, be) for b in (4.0, 5.0, 6.0, 8.0) for L in (3, 5, 7) for em_ in (1, 2) for tf in (1, 3, 5) for sl in (2.0, 3.0, 4.0) for be in (0.0, 3.0, 5.0)]
def gname(g): b, L, em_, tf, sl, be = g; return f"Box {b:g} L{L} {'Market' if em_ == 1 else 'Limit'} Stop {sl:g} auf {tf}-Min-Schluss BE {'aus' if be == 0 else f'{be:g}'}"
PX = None; AM = None
def lauf(c):
    f = f"nacht/r416_erg/{c}.npz"
    if os.path.exists(f): return c
    r, t = fabrik(PX, AM, *GRID[c]); np.savez(f, r=r, t=t); return c
if __name__ == "__main__":
    import multiprocessing as mp
    Z = pd.Timestamp("2026-01-02"); P_, M_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag(tg_)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg_) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    PX = np.concatenate(P_); AM = np.concatenate(M_); del P_, M_
    os.makedirs("nacht/r416_erg", exist_ok=True)
    offen = [c for c in range(len(GRID)) if not os.path.exists(f"nacht/r416_erg/{c}.npz")]; print(f"Varianten {len(GRID)}, offen {len(offen)}", flush=True)
    with mp.Pool(3) as pool:
        for n, c in enumerate(pool.imap_unordered(lauf, offen)):
            if n % 50 == 0: print(f"  {n}/{len(offen)}", flush=True)
    # Walk-Forward ueber Monate (Einstiegsminute -> Monat)
    def monat(t): return np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in t])
    RES = []
    for c in range(len(GRID)):
        z = np.load(f"nacht/r416_erg/{c}.npz"); RES.append((z["r"] * 2 - 1.0, monat(z["t"])))
    um = sorted(set(np.concatenate([m for _, m in RES]))); nT = len(set((AM // 1440).tolist()))
    tage_je_monat = {m: len(set(((AM // 1440)[np.array([(Z + pd.Timedelta(days=int(d))).strftime('%Y-%m') == m for d in (AM[::200000] // 1440)])]).tolist())) for m in um}
    gesamt = pd.DataFrame([dict(Variante=gname(g), Trades=len(RES[c][0]), PF=round(pf(RES[c][0]), 3), Summe=round(RES[c][0].sum())) for c, g in enumerate(GRID)])
    gesamt.to_csv("nacht/r416_alle_varianten.csv", index=False)
    v = []; wahl = []
    for i in range(3, len(um)):
        best = (0.0, -1)
        for c in range(len(GRID)):
            x = RES[c][0][np.isin(RES[c][1], um[i - 3:i])]
            if len(x) >= 60: best = max(best, (pf(x), c))
        wahl.append(best[1])
        if best[1] >= 0: v += list(RES[best[1]][0][RES[best[1]][1] == um[i]])
    v = np.array(v); tage_wf = int(nT * (len(um) - 3) / len(um))
    print(f"\nWALK-FORWARD Ideen-Fabrik ({um[3]}..{um[-1]}): PF {pf(v):.3f} | {len(v)} Trades (~{len(v) / tage_wf:.1f}/Tag) | WR {(v > 0).mean():.0%} | Summe {v.sum():+.0f} $ (~{v.sum() / tage_wf:+.1f} $/Tag) je MNQ", flush=True)
    for m, c in zip(um[3:], wahl): print(f"  {m}: {gname(GRID[c]) if c >= 0 else '-'}", flush=True)
    pd.set_option("display.width", 250); print("\nTop 15 ueber den ganzen Zeitraum (nur Info, Auswahl im WF ohne Zukunftswissen):"); print(gesamt.sort_values("PF", ascending=False).head(15).to_string(index=False))
    print(f"Varianten mit PF > 1 ueber alles: {(gesamt.PF > 1).sum()} von {len(gesamt)}")
