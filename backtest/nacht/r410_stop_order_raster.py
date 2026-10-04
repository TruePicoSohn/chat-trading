# FEHLER BEHOBEN (05.10.): Stop-Order-Fuellung bei Kurssprung (Sessionstart/Wochenende) war zum Orderpreis -> jetzt max(Kurs, Order) bzw. min.
# Runde 410 (Nutzer: "Regeln so aendern, dass es ungefaehr auf dieselben Zahlen kommt"): Raster um den Stop-Order-Ansatz (r409), der dem TradingView-Steinpreis am naechsten kommt.
#   Hebel gegen Fehlausloesungen: Stop-Order 0 / +0,5 / +1 Box hinter der CHoCH-Steingrenze; Stop 2 oder 3 Steine; BE 5; Fehlausloesung -> drin bleiben.
#   Zeiten: ganzer Tag | nur Asien+London (18:00-9:30). Box 8/10/12/15, LuxAlgo L 5/10. Echte Ticks Jan-Sep 2026, 1 MNQ, Lucid-Kosten. Lernen 2/3 / Test 1/3.
import sys; _s = open("nacht/r409_stop_order.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def stop_raster(px, am, box, L, off, sl_st, nur_al):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); tag = np.empty(nb * 2 + 5); k = 0
    lvl = pm[0]; rich = 0; leg = -1; top = np.nan; tx = True; bot = np.nan; bx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; up = np.nan; dn = np.nan; e_t = 0
    for i in range(len(px)):
        p = px[i]; tod = am[i] % 1440; erlaubt = (not nur_al) or tod >= 1080 or tod < 570
        if not np.isnan(up) and pos != 1 and p >= up:
            if pos == -1: out[k] = (max(p, up) + TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
            if erlaubt: pos = 1; e = max(p, up) + TK; stp = e - sl_st * box; e_t = am[i] // 1440
            up = np.nan
        elif not np.isnan(dn) and pos != -1 and p <= dn:
            if pos == 1: out[k] = (min(p, dn) - TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
            if erlaubt: pos = -1; e = min(p, dn) - TK; stp = e + sl_st * box; e_t = am[i] // 1440
            dn = np.nan
        if pos != 0 and (p - e) * pos >= 5 * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
        if nur_al and pos != 0 and tod == 569 and (i + 1 >= len(px) or am[i + 1] != am[i]):     # 9:30 glatt
            out[k] = (p - pos * TK - e) * pos; tag[k] = e_t; k += 1; pos = 0
        ende_min = i + 1 >= len(px) or am[i + 1] != am[i]
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step; rich = D[j]
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min(); nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; tx = False
                    else: bot = Lo[j - L]; bx = False
                    leg = nl
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top: tx = True; bias = 1
            if j >= 1 and not bx and C[j] < bot and C[j - 1] >= bot: bx = True; bias = -1
            j += 1
        if ende_min:
            up = naechste_stufe(lvl, rich, box, top, 1) + off * box if (bias == -1 and not tx and not np.isnan(top)) else np.nan
            dn = naechste_stufe(lvl, rich, box, bot, -1) - off * box if (bias == 1 and not bx and not np.isnan(bot)) else np.nan
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; tag[k] = e_t; k += 1
    return out[:k], tag[:k]
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02"); P_, M_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    px = np.concatenate(P_); am = np.concatenate(M_); nT = len(P_); tage = sorted(set((am // 1440).tolist())); grenze = tage[int(len(tage) * 2 / 3)]
    print(f"Tage {nT} | Lernen bis Tag-Index {grenze} ({(Z + pd.Timedelta(days=int(grenze))).date()})", flush=True)
    rows = []
    for box in (8.0, 10.0, 12.0, 15.0):
        for L in (5, 10):
            for off in (0.0, 0.5, 1.0):
                for sl in (2.0, 3.0):
                    for al in (False, True):
                        r, t = stop_raster(px, am, box, L, off, sl, al); v = r * 2 - 1.0; vL = v[t < grenze]; vT = v[t >= grenze]
                        rows.append(dict(Box=box, L=L, Versatz=off, Stop=sl, Zeit="Asien+London" if al else "ganzer Tag", Trades_Tag=round(len(v) / nT, 1), WR=f"{(v > 0).mean():.0%}",
                                         PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / nT, 1), Pkt_Trade=round(r.mean(), 2)))
                        print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r410_stop_order_raster.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print("\nTop 20 nach PF gesamt (nur Lernen UND Test > 1 markiert):"); R["beide>1"] = (R.PF_L > 1) & (R.PF_T > 1)
    print(R.sort_values("PF", ascending=False).head(20).to_string(index=False))
    print(f"\nVarianten Lernen UND Test > 1: {R['beide>1'].sum()} von {len(R)} | ganzer Tag: {R[R.Zeit == 'ganzer Tag']['beide>1'].sum()} | Asien+London: {R[R.Zeit == 'Asien+London']['beide>1'].sum()}")
