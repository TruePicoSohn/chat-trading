# Runde 403 (Nutzer: "in dem Moment, wenn du den Trend erkennst, rein; beim Umdrehen raus und in die andere Richtung" - "sonst waeren es viel mehr Trades"):
#   Trend = Farbe der Renko-Steine. Erster Stein der neuen Farbe -> Wende (immer im Markt). Variante: erst nach n Steinen gleicher Farbe (Bestaetigung).
#   Renko aus 1-Min-Schluss (TradingView) und auf Ticks (Einstieg sofort beim Kreuzen). ECHTE Fuellung (naechster Tick), Lucid-Kosten, 1 MNQ, ganzer Tag, 189 Tage.
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def farbwechsel(px, mi, basis, box, n_best):
    if basis == 1:
        im = minutenschluss(px, mi); Im, D, WL, WH = steine(px[im], box, 2); I = im[Im]
    else:
        I, D, WL, WH = steine(px, box, 2)
    nb = len(I); out = np.empty(nb + 5); k = 0; pos = 0; e = 0.0; pend = 0; j = 0; serie = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= 960: break
        if pend != 0:
            if pos == -pend: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
            if pos == 0: pos = pend; e = p + pend * TK
            pend = 0
        while j < nb and I[j] == i:
            serie = serie + 1 if (j > 0 and D[j] == D[j - 1]) else 1
            if serie == n_best and pos != D[j]: pend = D[j]
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; k += 1
    return out[:k]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    T = len(DATA); NL = int(T * 2 / 3); rows = []
    for ba in (1, 0):
        for bx in (2.0, 3.0, 5.0, 8.0, 10.0, 15.0):
            for nbst in (1, 2, 3):
                vL, vT = [], []
                for k, (tg, pxi, mi) in enumerate(DATA):
                    r = farbwechsel(pxi.astype(np.float64) * TK, mi, ba, bx, nbst); (vL if k < NL else vT).append((r - GEB) * 2)
                vL = np.concatenate(vL); vT = np.concatenate(vT); v = np.r_[vL, vT]
                rows.append(dict(Renko="1-Min-Close (TV)" if ba else "Ticks (sofort)", Box=bx, Bestaetigung=f"{nbst} Stein(e)", Trades_Tag=round(len(v) / T, 1), WR=f"{(v > 0).mean():.0%}",
                                 PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / T, 1), Pkt_je_Trade=round((v / 2 + 0.5).mean(), 2)))
                print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r403_renko_umkehr.csv", index=False); pd.set_option("display.width", 250)
    print(); print(R.to_string(index=False))
    print(f"\nVarianten mit PF > 1: {(R.PF > 1).sum()} von {len(R)} | mit >= 20 Trades/Tag und PF > 1: {((R.Trades_Tag >= 20) & (R.PF > 1)).sum()}")
