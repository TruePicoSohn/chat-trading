# Runde 418 (Nutzer: "du kannst eine Loesung dafuer finden"): Weiterentwicklung des r416-Funds (CHoCH auf 1-Min-Renko, Limit-Einstieg auf Steinpreis, Stop auf 1-Min-Schluss).
#   Neu: Gegen-CHoCH-Ausstieg + Wende ebenfalls als LIMIT auf den Steinpreis (eine Order fuer Ausstieg und Neueinstieg); nicht gefuellt nach 3 Steinen -> Market raus.
#   Neu: Einstiege nur Asien+London (18:00-9:30 NY) moeglich. Raster Box 5/6/7/8, L 6/7/8, Stop 2/3 Steine auf 1-Min-Schluss (+Notstop 3x), kein BE.
#   Echte Ticks Jan-Sep 2026, 1 MNQ, Lucid-Kosten. Lernen 2/3 / Test 1/3 + Walk-Forward (3 Vormonate -> Folgemonat).
import sys; _s = open("nacht/r416_ideenfabrik.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def fabrik2(px, am, box, L, sl_st, ex_m, sess):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); tg = np.empty(nb * 2 + 5); k = 0
    lvl = pm[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; e_t = 0; lim_d = 0; lim = 0.0; lim_j = 0; ex_d = 0; ex_lim = 0.0; ex_j = 0; j = 0; raus = False; mkt_raus = False
    for i in range(len(px)):
        p = px[i]; tod = am[i] % 1440; erlaubt = sess == 0 or tod >= 1080 or tod < 570
        if (raus or mkt_raus) and pos != 0: out[k] = (p - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0; ex_d = 0
        raus = False; mkt_raus = False
        # Ausstiegs-Limit beim Gegen-CHoCH (Long: Verkaufslimit ueber dem Kurs, gefuellt 1 Tick durch)
        if ex_d != 0 and pos == -ex_d and ((ex_d == -1 and p >= ex_lim + TK) or (ex_d == 1 and p <= ex_lim - TK)):
            out[k] = (ex_lim - e) * pos; tg[k] = e_t; k += 1; pos = 0; ex_d = 0
        if lim_d != 0 and pos == 0 and erlaubt and ((lim_d == 1 and p <= lim - TK) or (lim_d == -1 and p >= lim + TK)):
            pos = lim_d; e = lim; stp = e - pos * sl_st * box; e_t = am[i]; lim_d = 0
        if pos != 0:
            ns = e - pos * 3 * sl_st * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns):
                out[k] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0; ex_d = 0
        ende_min = i + 1 >= len(px) or am[i + 1] != am[i]
        if ende_min and pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)): raus = True
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if lim_d != 0 and j - lim_j >= 3: lim_d = 0
            if ex_d != 0 and j - ex_j >= 3 and pos == -ex_d: mkt_raus = True; ex_d = 0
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
                if pos == -sig:
                    if ex_m == 0: mkt_raus = True
                    else: ex_d = sig; ex_lim = C[j]; ex_j = j
                lim_d = sig; lim = C[j]; lim_j = j
            j += 1
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; tg[k] = e_t; k += 1
    return out[:k], tg[:k]
GRID = [(b, L, sl, ex, se) for b in (5.0, 6.0, 7.0, 8.0) for L in (6, 7, 8) for sl in (2.0, 3.0) for ex in (0, 1) for se in (0, 1)]
def gname(g): b, L, sl, ex, se = g; return f"Box {b:g} L{L} Stop {sl:g} Ausstieg {'Limit' if ex else 'Market'} {'Asien+London' if se else 'ganzer Tag'}"
def lauf(c):
    f = f"nacht/r418_erg/{c}.npz"
    if not os.path.exists(f): r, t = fabrik2(PX, AM, *GRID[c]); np.savez(f, r=r, t=t)
    return c
if __name__ == "__main__":
    import multiprocessing as mp
    Z = pd.Timestamp("2026-01-02"); P_, M_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag(tg_)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg_) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    PX = np.concatenate(P_); AM = np.concatenate(M_); del P_, M_
    os.makedirs("nacht/r418_erg", exist_ok=True)
    with mp.Pool(2) as pool: list(pool.imap_unordered(lauf, range(len(GRID))))
    tage = sorted(set((AM // 1440).tolist())); nT = len(tage); grenze = tage[int(nT * 2 / 3)]
    RES = []
    for c in range(len(GRID)):
        z = np.load(f"nacht/r418_erg/{c}.npz"); RES.append((z["r"] * 2 - 1.0, z["t"] // 1440, np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in z["t"]])))
    rows = []
    for c, g in enumerate(GRID):
        v, d, _ = RES[c]; vL = v[d < grenze]; vT = v[d >= grenze]
        rows.append(dict(Variante=gname(g), Trades_Tag=round(len(v) / nT, 1), WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 3), PF_T=round(pf(vT), 3), PF=round(pf(v), 3), PnL_Tag=round(v.sum() / nT, 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r418_varianten.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print("Top 20 nach PF:"); print(R.sort_values("PF", ascending=False).head(20).to_string(index=False))
    R["ex"] = [g[3] for g in GRID]; R["se"] = [g[4] for g in GRID]
    print("\nMedian PF nach Ausstieg x Zeit:"); print(R.groupby(["ex", "se"])[["PF_L", "PF_T", "PF", "Trades_Tag"]].median().round(3).to_string())
    print(f"Lernen UND Test > 1: {((R.PF_L > 1) & (R.PF_T > 1)).sum()} von {len(R)}")
    um = sorted(set(np.concatenate([x[2] for x in RES]))); v = []; wahl = []
    for i in range(3, len(um)):
        best = (0.0, -1)
        for c in range(len(GRID)):
            x = RES[c][0][np.isin(RES[c][2], um[i - 3:i])]
            if len(x) >= 60: best = max(best, (pf(x), c))
        wahl.append(best[1])
        if best[1] >= 0: v += list(RES[best[1]][0][RES[best[1]][2] == um[i]])
    v = np.array(v); nW = int(nT * (len(um) - 3) / len(um))
    print(f"\nWALK-FORWARD r418 ({um[3]}..{um[-1]}): PF {pf(v):.3f} | ~{len(v) / nW:.1f} Trades/Tag | WR {(v > 0).mean():.0%} | ~{v.sum() / nW:+.1f} $/Tag je MNQ", flush=True)
    for m, c in zip(um[3:], wahl): print(f"  {m}: {gname(GRID[c]) if c >= 0 else '-'}")
