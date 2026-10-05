# Runde 440: HINKT DER DUENNE CME-MICRO-BITCOIN (MBT) DER BINANCE-BTC HINTERHER? (Sekunden-Vorlauf, nie zuvor.)
#   Ereignis: Binance-BTCUSDT-Bewegung ueber w s (1/3/10) >= thr bp (5/10/20/40). MBT-Einstieg REALISTISCH: Kauf = Preis des naechsten Kaeufer-Trades (Seite B = Ask)
#   ab Ereignis + Latenz (1 s / 2 s), Verkauf = naechster Verkaeufer-Trade (Seite A = Bid); kein Fill binnen 10 s -> kein Trade. Ausstieg nach h s (5/15/30/60/300)
#   ebenso zum naechsten Gegen-Trade. MBT = 0,1 BTC je Kontrakt; Kosten 2 $ bzw. 5 $ je Kontrakt und Runde. 3-Teil-Pruefung; Eichung: Binance um 19 Tage versetzt.
import sys; _s = open("nacht/r438_sekunden_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def naechster(t, sd, ab_ms, seite, bis_ms):
    lo = np.searchsorted(t, ab_ms)
    for j in range(lo, len(t)):
        if t[j] > bis_ms: return -1
        if sd[j] == seite: return j
    return -1
@numba.njit
def handel_mbt(ev_ms, ev_d, t, px, sd, lat, h):
    out = np.empty(len(ev_ms)); k = 0; frei = -1
    for q in range(len(ev_ms)):
        a = ev_ms[q] + lat * 1000
        if a < frei: continue
        je = naechster(t, sd, a, ev_d[q], a + 10000)
        if je < 0: continue
        jx = naechster(t, sd, t[je] + h * 1000, -ev_d[q], t[je] + h * 1000 + 10000)
        if jx < 0: continue
        out[k] = (px[jx] - px[je]) * ev_d[q] * 0.1; k += 1; frei = t[jx]
    return out[:k]
def tag_job3(args):
    tg, versatz = args; f = f"daten/ticks_MBT/trades/{tg}.parquet"
    if not os.path.exists(f): return None
    m = pd.read_parquet(f, columns=["price", "side", "t"]).sort_values("t", kind="stable")
    t = m.t.to_numpy(np.int64); px = m.price.to_numpy(np.float64); sd = np.where(m.side.to_numpy() == "B", 1, np.where(m.side.to_numpy() == "A", -1, 0)).astype(np.int64)
    s0 = int(t.min() // 1000); s1 = int(t.max() // 1000) + 1; d0 = pd.Timestamp(s0, unit="s").normalize(); bt = []
    for dd in (d0 - pd.Timedelta(days=versatz), d0 + pd.Timedelta(days=1) - pd.Timedelta(days=versatz)):
        x = btc_lade(str(dd.date()))
        if x is not None: bt.append(x)
    if not bt: return None
    b = pd.concat(bt).sort_values("t", kind="stable"); btc = sek_raster(b.t.to_numpy(np.int64) + versatz * 86400000, b.price.to_numpy(np.float64), s0, s1)
    if np.isnan(btc).mean() > 0.2: return None
    sek = np.arange(s0, s1); ny = pd.to_datetime(sek, unit="s", utc=True).tz_convert("America/New_York"); mny = (ny.hour * 60 + ny.minute).to_numpy()
    sess = {"alle": np.ones(len(sek), bool), "Asien+London": (mny >= 1080) | (mny < 570), "NY": (mny >= 570) & (mny < 960)}; erg = {}; lb = np.log(btc)
    for w in WS:
        r = np.full(len(lb), np.nan); r[w:] = (lb[w:] - lb[:-w]) * 1e4
        for thr in THR:
            ev = np.flatnonzero(np.abs(np.nan_to_num(r)) >= thr)
            if len(ev): ev = ev[np.r_[True, np.diff(ev) > w]]
            for sn, sm in sess.items():
                e2 = ev[sm[ev]]; d = np.sign(r[e2]).astype(np.int64); ms = (e2 + s0 + 1) * 1000          # Ereignis am Ende der Sekunde
                for lat, h in itertools.product(LAT, HS):
                    erg[(w, thr, sn, lat, h, "mit")] = handel_mbt(ms, d, t, px, sd, lat, h); erg[(w, thr, sn, lat, h, "gegen")] = handel_mbt(ms, -d, t, px, sd, lat, h)
    # Ereignisstudie (w=3, thr=10): MBT-Folgebewegung (naechster Gegen-Trade-unabhaengig: letzter Trade) in Binance-Richtung, $ je BTC
    mbt = sek_raster(t, px, s0, s1); r3 = np.full(len(lb), np.nan); r3[3:] = (lb[3:] - lb[:-3]) * 1e4; ev = np.flatnonzero(np.abs(np.nan_to_num(r3)) >= 10); ev = ev[(ev > 10) & (ev < len(lb) - 301)]
    d = np.sign(r3[ev]); studie = np.array([np.nanmean((mbt[ev + o] - mbt[ev]) * d) if len(ev) else np.nan for o in (-3, 1, 2, 5, 10, 30, 60, 300)])
    bstud = np.array([np.nanmean((btc[ev + o] - btc[ev]) * d) if len(ev) else np.nan for o in (-3, 1, 2, 5, 10, 30, 60, 300)])
    return tg, erg, studie, len(ev), bstud
def auswerten3(D, name, kosten):
    tage = [d[0] for d in D]; nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; rows = []
    pf = lambda v: v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0; n1 = sum(t < g1 for t in tage); n3 = sum(t >= g2 for t in tage)
    for key in D[0][1]:
        a1, a2, a3 = (np.concatenate([d[1][key] for d in D if cond(d[0])]) - kosten for cond in (lambda x: x < g1, lambda x: g1 <= x < g2, lambda x: x >= g2))
        if len(a1) < 0.3 * n1: continue
        rows.append((*key, len(a1) / n1, (a1 > 0).mean(), a1.mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["w_s", "thr_bp", "Sitzung", "Latenz_s", "Halten_s", "Modus", "T1_Tag", "WR1", "USD1_je_Kontrakt", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}, Kosten {kosten:.0f} $/Runde: {len(D)} Tage, {len(R)} Varianten | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); tage = sorted(os.path.basename(f)[:10] for f in glob.glob("daten/ticks_BTCUSDT/*.parquet"))
    for name, vs in (("ECHT", 0), ("ZUFALL (Binance um 19 Tage versetzt)", 19)):
        with mp.Pool(3) as pool: D = [d for d in pool.imap(tag_job3, [(tg, vs) for tg in tage]) if d is not None]
        st = np.nanmean(np.vstack([d[2] for d in D]), axis=0); bs = np.nanmean(np.vstack([d[4] for d in D]), axis=0)
        print(f"\n{name}: Ereignisstudie Binance-Sprung >= 10 bp in 3 s ({np.mean([d[3] for d in D]):.0f}/Tag), Bewegung in Sprungrichtung, $ je BTC, ab Sprungsekunde:\n"
              "  MBT (letzter Trade): " + ", ".join(f"{o:+d}s {x:+.0f}" for o, x in zip((-3, 1, 2, 5, 10, 30, 60, 300), st)) + "\n  Binance:             " + ", ".join(f"{o:+d}s {x:+.0f}" for o, x in zip((-3, 1, 2, 5, 10, 30, 60, 300), bs)), flush=True)
        for k in (2.0, 5.0):
            R, top = auswerten3(D, name, k)
            if vs == 0 and k == 2.0: R.to_csv("nacht/r440_mbt.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
