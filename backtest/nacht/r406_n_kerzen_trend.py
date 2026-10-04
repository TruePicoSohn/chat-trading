# Runde 406 (Nutzer: "nach 3 oder 4 gruenen/roten Kerzen Trend sagen und rein, bis 3 oder 4 Gegenkerzen erscheinen"):
#   Einstieg nach N gleichfarbigen Kerzen in Folge, Ausstieg + Wende nach N Gegenkerzen in Folge (immer im Markt, sobald Trend da).
#   a) Renko 1-Min-Close (TradingView) und Tick-Renko, Box 2-20 Pkt, N 3/4/5 | b) Zeit-Kerzen 1/3/5 Min (gruen = Schluss > Eroeffnung), N 3/4/5.
#   ECHTE Fuellung (naechster Tick nach Signal), Lucid-Kosten (1 $ + 1 Tick Schlupf), 1 MNQ, ganzer Tag 18-16, 189 Tage, Lernen 2/3 / Test 1/3, je Sitzung.
import sys; _s = open("nacht/r403_renko_umkehr.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def zeitkerzen(px, mi, tf, n_best):
    # Kerzen aus Minuten-Bloecken (tf Minuten); Signal beim Kerzenschluss, Fuellung am naechsten Tick
    out = np.empty(len(px) // 2 + 5); em = np.empty(len(px) // 2 + 5); k = 0; pos = 0; e = 0.0; e_m = 0; pend = 0; serie = 0; rich = 0
    o = px[0]; blk = (mi[0] + 100000) // tf; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= 960: break
        if pend != 0:
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            if pos == 0: pos = pend; e = p + pend * TK; e_m = mi[i]
            pend = 0
        b = (mi[i] + 100000) // tf
        if b != blk:                                  # vorige Kerze geschlossen mit Schluss = letzter Tick
            c = last; d = 1 if c > o else (-1 if c < o else 0)
            if d != 0:
                serie = serie + 1 if d == rich else 1; rich = d
                if serie == n_best and pos != d: pend = d
            o = p; blk = b
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
@numba.njit
def farbwechsel_em(px, mi, basis, box, n_best):
    if basis == 1:
        im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); I = im[Im]
    else:
        I, D, WL, WH = steine(px, box, 2)
    nb = len(I); out = np.empty(nb + 5); em = np.empty(nb + 5); k = 0; pos = 0; e = 0.0; e_m = 0; pend = 0; j = 0; serie = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= 960: break
        if pend != 0:
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
            if pos == 0: pos = pend; e = p + pend * TK; e_m = mi[i]
            pend = 0
        while j < nb and I[j] == i:
            serie = serie + 1 if (j > 0 and D[j] == D[j - 1]) else 1
            if serie == n_best and pos != D[j]: pend = D[j]
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
SITZ = {"ganzer Tag": (-360, 960), "Asien 18-24": (-360, 0), "London 0-9:30": (0, 570), "NY 9:30-16": (570, 960)}
GRID = [("Renko 1-Min-Close (TV)", 1, bx, n) for bx in (2.0, 3.0, 5.0, 8.0, 10.0, 15.0, 20.0) for n in (3, 4, 5)] + \
       [("Renko Ticks", 0, bx, n) for bx in (5.0, 8.0, 10.0, 15.0, 20.0) for n in (3, 4, 5)] + \
       [(f"Zeit-Kerzen {tf} Min", -1, tf, n) for tf in (1, 3, 5) for n in (3, 4, 5)]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    T = len(DATA); NL = int(T * 2 / 3); rows = []
    for nm, ba, bx, n in GRID:
        res = []
        for tg, pxi, mi in DATA:
            px = pxi.astype(np.float64) * TK
            r, m = zeitkerzen(px, mi, int(bx), n) if ba == -1 else farbwechsel_em(px, mi, ba, bx, n); res.append(((r - GEB) * 2, m))
        for sn, (a, z) in SITZ.items():
            vL = np.concatenate([r[(m >= a) & (m < z)] for r, m in res[:NL]]); vT = np.concatenate([r[(m >= a) & (m < z)] for r, m in res[NL:]]); v = np.r_[vL, vT]
            rows.append(dict(Sitzung=sn, Kerzen=nm, Box_oder_Min=bx, N=n, Trades_Tag=round(len(v) / T, 1), WR=f"{(v > 0).mean():.0%}" if len(v) else "-",
                             PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / T, 1)))
        print(rows[-4], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r406_n_kerzen_trend.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    for sn in SITZ:
        Q = R[R.Sitzung == sn]; print(f"\n===== {sn}: Top 10 nach PF ====="); print(Q.sort_values("PF", ascending=False).head(10).to_string(index=False))
        print(f"PF_L > 1 UND PF_T > 1: {((Q.PF_L > 1) & (Q.PF_T > 1)).sum()} von {len(Q)} | davon mit >= 20 Trades/Tag: {((Q.PF_L > 1) & (Q.PF_T > 1) & (Q.Trades_Tag >= 20)).sum()}")
