# Runde 394 (Nutzer: "man kann es ja machen lassen"): Einstieg per LIMIT-Order auf den Steinpreis (den Preis, den TradingView im Renko-Backtest benutzt)
#   statt Market. Gleiche Regel: LuxAlgo-CHoCH auf Renko aus 1-Min-Close, Stop 2 Steine ab Einstieg, BE nach 5 Steinen, Ziel/Wende = Gegen-CHoCH.
#   Limit = Schluss des CHoCH-Steins; gefuellt nur, wenn ein echter Tick 1 Tick DURCH den Limitpreis handelt; gueltig bis Gegen-CHoCH bzw. max. G Steine.
#   Vergleich Market (naechster Tick nach Minutenschluss). Ganzer Tag, 189 Tage, 1 MNQ, Lucid-Kosten (Limit ohne Schlupf).
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.index('if __name__ == "__main__":')])
@numba.njit
def limit_handel(px, mi, box, L, be_st, gmax):
    im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); k = 0
    lvl = px[im[0]]; leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; last = px[0]; lim_d = 0; lim = 0.0; lim_j = 0; sig_n = 0; fill_n = 0
    for i in range(len(px)):
        p = px[i]
        if lim_d != 0 and pos == 0 and ((lim_d == 1 and p <= lim - TK) or (lim_d == -1 and p >= lim + TK)):
            pos = lim_d; e = lim; stp = e - pos * 2 * box; lim_d = 0; fill_n += 1
        if pos != 0 and be_st > 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if lim_d != 0 and gmax > 0 and j - lim_j >= gmax: lim_d = 0                      # Limit verfallen
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; top_x = False
                    else: bot = Lo[j - L]; bot_x = False
                    leg = nl
            sig = 0
            if j >= 1 and not top_x and C[j] > top and C[j - 1] <= top:
                top_x = True
                if bias == -1: sig = 1
                bias = 1
            if j >= 1 and not bot_x and C[j] < bot and C[j - 1] >= bot:
                bot_x = True
                if bias == 1: sig = -1
                bias = -1
            if sig != 0:
                sig_n += 1
                if pos == -sig: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0             # Gegen-CHoCH: Ziel, Market raus
                if pos == 0: lim_d = sig; lim = C[j]; lim_j = j                                  # Limit auf den Steinpreis
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; k += 1
    return out[:k], sig_n, fill_n
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    print("Tage", len(DATA), flush=True); rows = []
    for box in (5.0, 10.0, 12.0):
        for L in (5, 10, 50):
            ma = []; li = []; lg = []; s_n = 0; f_n = 0; f3 = 0
            for tg, pxi, mi in DATA:
                px = pxi.astype(np.float64) * TK
                b, _ = choch_handel2(px, mi, 1, box, L, 1, 5, -360, 960); ma.append((b - GEB) * 2)
                a, s1, f1 = limit_handel(px, mi, box, L, 5, 0); li.append((a - GEB) * 2); s_n += s1; f_n += f1
                c, _, f2 = limit_handel(px, mi, box, L, 5, 3); lg.append((c - GEB) * 2); f3 += f2
            ma = np.concatenate(ma); li = np.concatenate(li); lg = np.concatenate(lg); T = len(DATA)
            rows.append(dict(Box=box, Laenge=L, Signale=s_n,
                             Market_PF=round(pf(ma), 2), Market_WR=f"{(ma > 0).mean():.0%}", Market_Tag=round(ma.sum() / T, 1),
                             Limit_gefuellt=f"{f_n / max(s_n, 1):.0%}", Limit_PF=round(pf(li), 2), Limit_WR=f"{(li > 0).mean():.0%}", Limit_Tag=round(li.sum() / T, 1),
                             Limit3_gefuellt=f"{f3 / max(s_n, 1):.0%}", Limit3_PF=round(pf(lg), 2), Limit3_Tag=round(lg.sum() / T, 1)))
            print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r394_limit_steinpreis.csv", index=False); pd.set_option("display.width", 250); print(); print(R.to_string(index=False))
