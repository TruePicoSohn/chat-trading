# Runde 422 (Nutzer: "man kann es irgendwie wie in der CSV machen, nur etwas anders - mehr neue Ideen"):
#   Der TradingView-Vorteil entsteht durch das UEBERSCHIESSEN innerhalb der Minute (Grenze gekreuzt -> Stein erst beim Minutenschluss). Zwei neue Ideen:
#   A) Renko aus N-SEKUNDEN-Schlusskursen (5/15/30 s, Vergleich 60 s): weniger Zeit zum Ueberschiessen. Market-Einstieg naechster Tick, Stop 2 Steine auf N-s-Schluss + Notstop 3x.
#   B) ENDSPURT-ORDER (1-Min-Renko): Stop-Order auf der CHoCH-Grenze nur in den letzten S Sekunden der Minute aktiv (S = 10/20/30). Gefuellt und Minute schliesst
#      darunter (Fehlausloesung) -> naechster Tick raus. Sonst Market beim Minutenschluss wie bisher.
#   LuxAlgo-CHoCH, Gegen-CHoCH = Market raus + neu. Echte Ticks Jan-Sep 2026 (sekundengenau), 1 MNQ, Lucid-Kosten. Lernen 2/3 / Test 1/3.
import sys; _s = open("nacht/r409_stop_order.py").read(); exec(_s[:_s.rindex("\nif __name__")])
def lade_tag_ms(tg):
    fs = {k: f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag")}
    if not all(os.path.exists(f) for f in fs.values()): return None
    vt = (pd.Timestamp(tg) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"); fa = f"{P}trades_asien/{vt}.parquet"; teile = []
    if os.path.exists(fa):
        z = pd.read_parquet(fa, columns=["price", "t"]); teile.append(z[(z.t >= ts0(tg, -360)) & (z.t < ts0(tg, 0))])
    a = pd.read_parquet(fs["trades_london"], columns=["price", "t"]); b = pd.read_parquet(fs["trades"], columns=["price", "t"]); c = pd.read_parquet(fs["trades_nachmittag"], columns=["price", "t"])
    teile += [a[(a.t >= ts0(tg, 0)) & (a.t < ts0(tg, 554))], b[(b.t >= ts0(tg, 554)) & (b.t < ts0(tg, 720))], c[(c.t >= ts0(tg, 720)) & (c.t < ts0(tg, 960))]]
    x = pd.concat(teile)
    if len(x) < 20000: return None
    px = x.price.to_numpy(float).copy(); d = np.diff(px)
    for k in np.where(np.abs(d) > 100)[0]: px[:k + 1] += d[k]
    t = x.t.to_numpy(np.int64); s = t // 1000
    keep = np.r_[px[1:] != px[:-1], True] | np.r_[s[1:] != s[:-1], True]       # letzter Tick je Preis-Lauf und Sekunde
    return px[keep], t[keep]
@numba.njit
def renko_takt(px, bk, box, L, sl_st):
    # bk = Takt-Index je Tick (z.B. Sekunden//N); Steine aus Takt-Schlusskursen; Stop auf Takt-Schluss; Market-Einstieg naechster Tick
    im = minutenschluss(px, bk); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); ti = np.empty(nb + 5, np.int64); k = 0
    lvl = pm[0]; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; e_i = 0; pend = 0; j = 0; raus = False
    for i in range(len(px)):
        p = px[i]
        if raus and pos != 0: out[k] = (p - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
        raus = False
        if pend != 0:
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
            if pos == 0: pos = pend; e = p + pend * TK; stp = e - pend * sl_st * box; e_i = i
            pend = 0
        if pos != 0:
            ns = e - pos * 3 * sl_st * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns): out[k] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
        if (i + 1 >= len(px) or bk[i + 1] != bk[i]) and pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)): raus = True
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
            if j >= 1 and not tx and C[j] > top and C[j - 1] <= top:
                tx = True
                if bias == -1: pend = 1
                bias = 1
            if j >= 1 and not bxx and C[j] < bot and C[j - 1] >= bot:
                bxx = True
                if bias == 1: pend = -1
                bias = -1
            j += 1
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; ti[k] = e_i; k += 1
    return out[:k], ti[:k]
@numba.njit
def endspurt(px, tms, box, L, sl_st, S):
    # 1-Min-Renko; Stop-Order auf der naechsten CHoCH-Stufe nur in den letzten S Sekunden der Minute; Fehlausloesung -> naechster Tick raus
    am = tms // 60000; im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); ti = np.empty(nb * 2 + 5, np.int64); k = 0
    lvl = pm[0]; rich = 0; leg = -1; top = np.nan; tx = True; bot = np.nan; bxx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; e_i = 0; pend = 0; j = 0; raus = False; up = np.nan; dn = np.nan; vorab = False; fehl = 0; treffer = 0
    for i in range(len(px)):
        p = px[i]; sek = (tms[i] // 1000) % 60
        if raus and pos != 0: out[k] = (p - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
        raus = False
        if pend != 0:
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
            if pos == 0: pos = pend; e = p + pend * TK; stp = e - pend * sl_st * box; e_i = i
            pend = 0
        if sek >= 60 - S:
            if not np.isnan(up) and pos != 1 and p >= up:
                if pos == -1: out[k] = (max(p, up) + TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
                pos = 1; e = max(p, up) + TK; stp = e - sl_st * box; e_i = i; vorab = True; up = np.nan
            elif not np.isnan(dn) and pos != -1 and p <= dn:
                if pos == 1: out[k] = (min(p, dn) - TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
                pos = -1; e = min(p, dn) - TK; stp = e + sl_st * box; e_i = i; vorab = True; dn = np.nan
        if pos != 0:
            ns = e - pos * 3 * sl_st * box
            if (pos == 1 and p <= ns) or (pos == -1 and p >= ns): out[k] = ((min(p, ns) if pos == 1 else max(p, ns)) - pos * TK - e) * pos; ti[k] = e_i; k += 1; pos = 0
        ende = i + 1 >= len(px) or am[i + 1] != am[i]
        if ende and pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)): raus = True
        bias_vor = bias
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step; rich = D[j]
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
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
            if sig != 0 and not (vorab and pos == sig): pend = sig          # nicht schon per Endspurt-Order drin -> Market
            j += 1
        if ende:
            if vorab:
                if bias == pos and bias_vor != pos: treffer += 1
                elif bias != pos and pos != 0:
                    fehl += 1; raus = True
                vorab = False
            up = naechste_stufe(lvl, rich, box, top, 1) if (bias == -1 and not tx and not np.isnan(top)) else np.nan
            dn = naechste_stufe(lvl, rich, box, bot, -1) if (bias == 1 and not bxx and not np.isnan(bot)) else np.nan
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; ti[k] = e_i; k += 1
    return out[:k], ti[:k], treffer, fehl
if __name__ == "__main__":
    P_, T_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag_ms(tg_)
        if r is None: continue
        P_.append(r[0]); T_.append(r[1])
    px = np.concatenate(P_); tms = np.concatenate(T_); del P_, T_
    tag = (tms // 1000 - 6 * 3600 - 4 * 3600) // 86400                                     # grob: Handelstag-Index (UTC-4, Beginn 18:00)
    tage = np.unique(tag); nT = len(tage); grenze = tage[int(nT * 2 / 3)]
    print(f"Tage {nT}, Ticks {len(px)}", flush=True); rows = []
    def zeile(nm, box, L, r, ti, extra=""):
        v = r * 2 - 1.0; d = tag[ti]; vL = v[d < grenze]; vT = v[d >= grenze]
        rows.append(dict(Idee=nm, Box=box, L=L, Trades_Tag=round(len(v) / nT, 1), WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), Pkt_Trade=round(r.mean(), 2), PnL_Tag=round(v.sum() / nT, 1), Info=extra))
        print(rows[-1], flush=True)
    for box, L in ((3.0, 5), (5.0, 5), (6.0, 7)):
        for N in (60, 30, 15, 5):
            r, ti = renko_takt(px, tms // (N * 1000), box, L, 2.0); zeile(f"A Renko aus {N}-s-Schluss", box, L, r, ti)
        for S in (10, 20, 30):
            r, ti, tr, fe = endspurt(px, tms, box, L, 2.0, S); zeile(f"B Endspurt-Order letzte {S} s", box, L, r, ti, f"bestaetigt {tr}, Fehlausloesung {fe}")
    R = pd.DataFrame(rows); R.to_csv("nacht/r422_sekunden.csv", index=False); pd.set_option("display.width", 250); print(); print(R.to_string(index=False))
