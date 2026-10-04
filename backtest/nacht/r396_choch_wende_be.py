# Runde 396: wie r395, aber Break-even nach 5 Steinen (Nutzer: "doch mit break even wenn es 5 kerzen in die richtige richtung ist"), sonst kein Stop.
# Frueher Runde 395 (Nutzer: "rein bei Erkennung von CHoCH, raus bei Erkennung von CHoCH"): reine CHoCH-Wende OHNE Stop/BE, immer im Markt. Sonst wie r393.
# Frueher Runde 393: Warum zeigt TradingView auf Renko PF ~6? Gleiche Regel (LuxAlgo-CHoCH, Stop 2 Steine, BE 5, Ziel Gegen-CHoCH), gleiche Renko-Steine (1-Min-Close),
#   einmal mit TradingView-Fuellung (Einstieg/Ausstieg zum Steinpreis, Stop exakt am Stopkurs, auf Stein-Hoch/-Tief geprueft)
#   und einmal realistisch (naechster echter Tick nach dem Minutenschluss, Stop auf echten Ticks) = r392. Ganzer Tag, 189 Tage, 1 MNQ, Lucid-Kosten.
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.index('if __name__ == "__main__":')])
@numba.njit
def tv_fuellung(px, mi, box, L, be_st, mit_stop):
    im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); nb = len(Im)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); O = np.empty(nb); out = np.empty(nb + 5); k = 0
    lvl = px[im[0]]; leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0; pend = 0
    pos = 0; e = 0.0; stp = 0.0; mehrfach = 0
    for j in range(nb):
        step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
        C[j] = lvl; O[j] = lvl - D[j] * box; H[j] = max(O[j], lvl); Lo[j] = min(O[j], lvl)
        if j > 0 and Im[j] == Im[j - 1]: mehrfach += 1
        if pend != 0:                                            # TradingView: Order zur Eroeffnung des naechsten Steins
            if pos == -pend: out[k] = (O[j] - e) * pos - TK; k += 1; pos = 0
            if pos == 0: pos = pend; e = O[j] + pend * TK; stp = e - pend * 2 * box if mit_stop else e - pend * 1e9
            pend = 0
        if pos != 0:
            if be_st > 0 and (H[j] - e if pos == 1 else e - Lo[j]) >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if (pos == 1 and Lo[j] <= stp) or (pos == -1 and H[j] >= stp): out[k] = (stp - pos * TK - e) * pos; k += 1; pos = 0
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
    if pos != 0: out[k] = (C[nb - 1] - e) * pos; k += 1
    return out[:k], mehrfach, nb
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    print("Tage", len(DATA), flush=True); rows = []
    for box in (5.0, 10.0, 12.0, 20.0):
        for L in (5, 10, 50):
            tv = []; re = []; ny = []; mf = 0; n = 0
            for tg, pxi, mi in DATA:
                px = pxi.astype(np.float64) * TK
                a, m1, n1 = tv_fuellung(px, mi, box, L, 5, False); tv.append((a - GEB) * 2); mf += m1; n += n1
                b, em = choch_handel2(px, mi, 1, box, L, 2, 5, -360, 960); ny.append((b[(em >= 570) & (em < 960)] - GEB) * 2); re.append((b - GEB) * 2)
            tv = np.concatenate(tv); re = np.concatenate(re); ny = np.concatenate(ny)
            rows.append(dict(Box=box, Laenge=L, Steine_gleiche_Minute=f"{mf / max(n, 1):.0%}", TV_Trades=len(tv), TV_WR=f"{(tv > 0).mean():.0%}", TV_PF=round(pf(tv), 2), TV_PnL_Tag=round(tv.sum() / len(DATA), 1),
                             Echt_Trades=len(re), Echt_WR=f"{(re > 0).mean():.0%}", Echt_PF=round(pf(re), 2), Echt_PnL_Tag=round(re.sum() / len(DATA), 1), Echt_NY_PF=round(pf(ny), 2), Echt_NY_Tag=round(ny.sum() / len(DATA), 1), Echt_max_Verlust_Trade=round(re.min(), 0)))
            print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r396_choch_wende_be5.csv", index=False); pd.set_option("display.width", 250); print(); print(R.to_string(index=False))
