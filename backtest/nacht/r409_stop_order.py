# FEHLER BEHOBEN (05.10.): Stop-Order-Fuellung bei Kurssprung war zum Orderpreis -> jetzt max(Kurs, Order) bzw. min.
# Runde 409 (Nutzer: "wie musst du handeln, um diese Ergebnisse zu bekommen?"): TradingView fuellt zum Steinpreis. Live erreichbar nur mit einer VORAB liegenden
#   STOP-ORDER genau auf der Steingrenze, deren Schluss den CHoCH ausloesen wuerde. Ist der Kurs dort, Fuellung zum gleichen Preis wie TradingView (+1 Tick Schlupf).
#   Fehlausloesung: Kurs beruehrt die Grenze, Minute schliesst darunter -> kein Stein/kein CHoCH. Modus A: dann sofort raus (naechster Tick). Modus B: drin bleiben (Stop/BE).
#   Struktur wie TradingView-Renko (1-Min-Schluss, Box 10, Steine auf Zehnern), LuxAlgo L, Stop 2 Steine + BE 5 auf ECHTEN Ticks, Wende ebenfalls per Stop-Order auf dem Gegen-CHoCH-Stein.
#   Jan-Aug 2026 durchgehend, 1 MNQ, Lucid-Kosten. Vergleich: TradingView-Fuellung und Market nach Signal (r408).
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def naechste_stufe(base, rich, box, ziel, d):
    # erster Steinschluss in Richtung d, der ueber (d=1) bzw. unter (d=-1) 'ziel' liegt, gegeben letzter Steinschluss base und Richtung rich
    mink = 1 if rich == d or rich == 0 else 2
    k = np.floor((ziel - base) * d / box) + 1
    if k < mink: k = mink
    return base + d * k * box
@numba.njit
def stop_order_sim(px, am, box, L, be_st, modus):
    im = minutenschluss(px, am); pm = px[im].copy(); pm[0] = np.round(pm[0] / box) * box
    Im, D, WL, WH = steine(pm, box, 2); I = im[Im]; nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb * 2 + 5); fehl = 0; best = 0; k = 0
    lvl = pm[0]; rich = 0; leg = -1; top = np.nan; tx = True; bot = np.nan; bx = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; up = np.nan; dn = np.nan; offen_min = -1; pruef = 0
    for i in range(len(px)):
        p = px[i]
        # Stop-Orders (vorab im Markt): CHoCH hoch nur wenn Trend abwaerts und Hoch ungebrochen; runter spiegelbildlich
        if not np.isnan(up) and pos != 1 and p >= up:
            if pos == -1: out[k] = (max(p, up) + TK - e) * pos; k += 1
            pos = 1; e = max(p, up) + TK; stp = e - 2 * box; offen_min = am[i]; pruef = 1; up = np.nan
        elif not np.isnan(dn) and pos != -1 and p <= dn:
            if pos == 1: out[k] = (min(p, dn) - TK - e) * pos; k += 1
            pos = -1; e = min(p, dn) - TK; stp = e + 2 * box; offen_min = am[i]; pruef = 1; dn = np.nan
        if pos != 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0; pruef = 0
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
            if pruef == 1:                                  # Minute zu Ende: wurde der CHoCH bestaetigt?
                if bias == pos: best += 1
                else:
                    fehl += 1
                    if modus == 0 and pos != 0:
                        q = px[i + 1] if i + 1 < len(px) else p
                        out[k] = (q - pos * TK - e) * pos; k += 1; pos = 0
                pruef = 0
            base = lvl
            up = naechste_stufe(base, rich, box, top, 1) if (bias == -1 and not tx and not np.isnan(top)) else np.nan
            dn = naechste_stufe(base, rich, box, bot, -1) if (bias == 1 and not bx and not np.isnan(bot)) else np.nan
    if pos != 0: out[k] = (px[len(px) - 1] - e) * pos; k += 1
    return out[:k], best, fehl
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02"); P_, M_ = [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]
        if tg > "2026-08-31": break
        r = lade_tag(tg)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
    px = np.concatenate(P_); am = np.concatenate(M_); nT = len(P_)
    def zeile(nm, pk):
        pp = pk * 2 - 1.0; return f"{nm:46s} {len(pk):5d} Trades  WR {(pp > 0).mean():4.0%}  PF {pp[pp > 0].sum() / -pp[pp <= 0].sum():4.2f}  {pk.mean():+6.2f} Pkt/Trade  Summe {pp.sum():+8.0f} $  ({pp.sum() / nT:+.0f} $/Tag)"
    for L in (5, 10):
        print(f"\n=== Box 10, Laenge {L}, Stop 2 + BE 5, Jan-Aug 2026, 1 MNQ ===")
        A = sim(px, am, 10.0, L, 5.0, True); E = sim(px, am, 10.0, L, 5.0, False)
        print(zeile("TradingView-Fuellung (Backtest)", (A[:, 3] - A[:, 2]) * A[:, 1]))
        print(zeile("Market nach Signal (echt)", (E[:, 3] - E[:, 2]) * E[:, 1]))
        for md, nm in ((0, "STOP-ORDER vorab, Fehlausloesung -> sofort raus"), (1, "STOP-ORDER vorab, Fehlausloesung -> drin bleiben")):
            r, b, fe = stop_order_sim(px, am, 10.0, L, 5.0, md)
            print(zeile(nm, r) + f"  | Ausloesungen bestaetigt {b}, Fehlausloesungen {fe} ({fe / max(b + fe, 1):.0%})", flush=True)
