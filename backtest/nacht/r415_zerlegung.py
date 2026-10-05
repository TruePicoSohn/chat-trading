# Runde 415 (Nutzer: "was hindert es, diese Ergebnisse zu haben? forsch nach, vielleicht kommst du mit einer Loesung"):
#   Zerlegung TradingView-Renko-Backtest vs Realitaet in Einstieg / Stop / Ausstieg und handelbare Gegenmittel.
#   Einstieg: 0 = Steinpreis (TV, nicht handelbar) | 1 = Market naechster Tick | 2 = Limit auf den Steinpreis (gueltig 3 Steine, Fuellung 1 Tick durch)
#   Stop/BE-Pruefung: 0 = an Renko-Steinen (TV) | 1 = auf Ticks (harter Stop beim Broker) | 2 = auf 1-Min-Schlusskurs (Ausstieg naechster Tick) + Notstop 3x weiter
#   Gegen-CHoCH: in Modus 0 zum Steinpreis, sonst Market naechster Tick. LuxAlgo-Struktur auf Renko aus 1-Min-Schluss, Stop 2 Steine, BE 5. Jan-Sep 2026, 1 MNQ.
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def zerleg(px, am, box, L, ein_m, stop_m):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); O = np.empty(nb); out = np.empty(nb * 2 + 5); tg = np.empty(nb * 2 + 5); k = 0
    lvl = pm[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; e_t = 0; pend = 0; pend_ex = 0; lim_d = 0; lim = 0.0; lim_j = 0; j = 0; raus_naechster = False
    for i in range(len(px)):
        p = px[i]
        # Marktorders zum naechsten Tick (Modus 1/2)
        if raus_naechster and pos != 0:
            out[k] = (p - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
        raus_naechster = False
        if ein_m != 0 and pend_ex != 0:
            if pos == -pend_ex: out[k] = (p - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
            pend_ex = 0
        if ein_m == 1 and pend != 0:
            if pos == 0: pos = pend; e = p + pend * TK; stp = e - pend * 2 * box; e_t = am[i] // 1440
            pend = 0
        if ein_m == 2 and lim_d != 0 and pos == 0 and ((lim_d == 1 and p <= lim - TK) or (lim_d == -1 and p >= lim + TK)):
            pos = lim_d; e = lim; stp = e - pos * 2 * box; e_t = am[i] // 1440; lim_d = 0
        if pos != 0 and stop_m == 1:
            if (p - e) * pos >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp):
                out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
        if pos != 0 and stop_m == 2:                          # Notstop 3x weiter auf Ticks
            ns = e - pos * 6 * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns):
                out[k] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
        ende_min = i + 1 >= len(px) or am[i + 1] != am[i]
        if ende_min and pos != 0 and stop_m == 2:             # Schlusskurs-Stop / BE auf Minutenschluss
            if (p - e) * pos >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): raus_naechster = True
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; O[j] = lvl - D[j] * box; H[j] = max(O[j], lvl); Lo[j] = min(O[j], lvl)
            if ein_m == 0 and pend != 0:                      # TV: Fuellung zur Eroeffnung des naechsten Steins
                if pos == -pend: out[k] = (O[j] - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
                if pos == 0: pos = pend; e = O[j] + pend * TK; stp = e - pend * 2 * box; e_t = am[i] // 1440
                pend = 0
            if pos != 0 and stop_m == 0:
                if (H[j] - e if pos == 1 else e - Lo[j]) >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
                if (pos == 1 and Lo[j] <= stp) or (pos == -1 and H[j] >= stp):
                    out[k] = (stp - pos * TK - e) * pos; tg[k] = e_t; k += 1; pos = 0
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
                if ein_m == 0: pend = sig
                elif ein_m == 1: pend = sig; pend_ex = sig
                else:
                    pend_ex = sig; lim_d = sig; lim = C[j]; lim_j = j
            j += 1
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; tg[k] = e_t; k += 1
    return out[:k], tg[:k]
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02"); P_, M_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag(tg_)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg_) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    px = np.concatenate(P_); am = np.concatenate(M_); nT = len(P_); tage = sorted(set((am // 1440).tolist())); grenze = tage[int(len(tage) * 2 / 3)]
    EN = {0: "Steinpreis (TV)", 1: "Market", 2: "Limit auf Steinpreis"}; SN = {0: "an Steinen (TV)", 1: "Ticks (harter Stop)", 2: "1-Min-Schluss + Notstop"}
    rows = []
    for box, L in ((3.0, 5), (5.0, 5), (10.0, 5), (10.0, 10)):
        for em_ in (0, 1, 2):
            for sm in (0, 1, 2):
                if em_ == 0 and sm != 0: continue
                r, t = zerleg(px, am, box, L, em_, sm); v = r * 2 - 1.0; vL = v[t < grenze]; vT = v[t >= grenze]
                rows.append(dict(Box=box, L=L, Einstieg=EN[em_], Stop=SN[sm], handelbar="nein (TV)" if em_ == 0 or sm == 0 else "JA", Trades_Tag=round(len(v) / nT, 1),
                                 WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), Pkt_Trade=round(r.mean(), 2), PnL_Tag=round(v.sum() / nT, 1)))
                print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r415_zerlegung.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print(); print(R.to_string(index=False))
