# Runde 439: UMKEHRUNG von r438 - fuehrt MNQ den BTC im Sekundenbereich? (r438-Ereignisstudie: bei BTC-Spruengen ist MNQ schon im selben Moment ~7 Pkt mitgelaufen.)
#   Ereignis: MNQ-Bewegung ueber w s (1/3/10) >= thr Punkte (8/15/25/40). BTC-Einstieg nach Latenz L (1 s / 2 s) zum letzten Binance-Preis der Sekunde,
#   Ausstieg nach h s (5/15/30/60/300). Kosten wie Vantage: 20 $ Spread je BTC und Runde (Nutzer-Broker). Mit MNQ-Richtung bzw. dagegen. Ergebnis in $ je 1 BTC.
#   3-Teil-Pruefung der Tage; Eichung: BTC um zufaellige Tage versetzt.
import sys; _s = open("nacht/r438_sekunden_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
THR_M = (8, 15, 25, 40); SPREAD = 20.0
@numba.njit
def handel_btc(ev_s, ev_d, btc, lat, h):
    out = np.empty(len(ev_s)); k = 0; frei = -1
    for q in range(len(ev_s)):
        s = ev_s[q] + lat
        if s < frei or s + h >= len(btc): continue
        e = btc[s]; x = btc[s + h]
        if np.isnan(e) or np.isnan(x): continue
        out[k] = (x - e) * ev_d[q] - SPREAD; k += 1; frei = s + h
    return out[:k]
def tag_job2(args):
    tg, versatz = args
    fs = [f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag", "trades_asien")]
    if not all(os.path.exists(f) for f in fs): return None
    m = pd.concat([pd.read_parquet(f, columns=["price", "t"]) for f in fs]).sort_values("t", kind="stable")
    if np.abs(np.diff(m.price.to_numpy())).max() > 50: return None
    s0 = int(m.t.min() // 1000); s1 = int(m.t.max() // 1000) + 1; d0 = pd.Timestamp(s0, unit="s").normalize(); bt = []
    for dd in (d0 - pd.Timedelta(days=versatz), d0 + pd.Timedelta(days=1) - pd.Timedelta(days=versatz)):
        x = btc_lade(str(dd.date()))
        if x is not None: bt.append(x)
    if not bt: return None
    b = pd.concat(bt).sort_values("t", kind="stable"); b_t = b.t.to_numpy(np.int64) + versatz * 86400000
    mnq = sek_raster(m.t.to_numpy(np.int64), m.price.to_numpy(np.float64), s0, s1); btc = sek_raster(b_t, b.price.to_numpy(np.float64), s0, s1)
    if np.isnan(btc).mean() > 0.2: return None
    last = np.full(s1 - s0, -10**9); ks = (m.t.to_numpy(np.int64) // 1000 - s0); last[np.unique(ks)] = np.unique(ks); last = np.maximum.accumulate(last); aktiv = (np.arange(s1 - s0) - last) <= 5
    sek = np.arange(s0, s1); ny = pd.to_datetime(sek, unit="s", utc=True).tz_convert("America/New_York"); mny = (ny.hour * 60 + ny.minute).to_numpy()
    sess = {"alle": np.ones(len(sek), bool), "Asien+London": (mny >= 1080) | (mny < 570), "NY": (mny >= 570) & (mny < 960)}; erg = {}
    for w in WS:
        r = np.full(len(mnq), np.nan); r[w:] = mnq[w:] - mnq[:-w]
        for thr in THR_M:
            ev = np.flatnonzero((np.abs(np.nan_to_num(r)) >= thr) & aktiv)
            if len(ev): ev = ev[np.r_[True, np.diff(ev) > w]]
            for sn, sm in sess.items():
                e2 = ev[sm[ev]]; d = np.sign(r[e2]).astype(np.int64)
                for lat, h in itertools.product(LAT, HS):
                    erg[(w, thr, sn, lat, h, "mit")] = handel_btc(e2, d, btc, lat, h); erg[(w, thr, sn, lat, h, "gegen")] = handel_btc(e2, -d, btc, lat, h)
    r3 = np.full(len(mnq), np.nan); r3[3:] = mnq[3:] - mnq[:-3]; ev = np.flatnonzero((np.abs(np.nan_to_num(r3)) >= 15) & aktiv); ev = ev[(ev > 10) & (ev < len(mnq) - 301)]
    d = np.sign(r3[ev]); studie = np.array([np.nanmean((btc[ev + o] - btc[ev]) * d) if len(ev) else np.nan for o in (-3, 1, 2, 5, 10, 30, 60, 300)])
    return tg, erg, studie, len(ev)
def auswerten2(D, name):
    tage = [d[0] for d in D]; nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; rows = []
    pf = lambda v: v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
    n1 = sum(t < g1 for t in tage); n3 = sum(t >= g2 for t in tage)
    for key in D[0][1]:
        a1 = np.concatenate([d[1][key] for d in D if d[0] < g1]); a2 = np.concatenate([d[1][key] for d in D if g1 <= d[0] < g2]); a3 = np.concatenate([d[1][key] for d in D if d[0] >= g2])
        if len(a1) < 0.3 * n1: continue
        rows.append((*key, len(a1) / n1, (a1 > 0).mean(), a1.mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["w_s", "thr_Pkt", "Sitzung", "Latenz_s", "Halten_s", "Modus", "T1_Tag", "WR1", "USD1_je_Trade", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag_1BTC"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(D)} Tage, {len(R)} Varianten (>= 0,3/Tag) | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    st = np.nanmean(np.vstack([d[2] for d in D]), axis=0)
    print("  Ereignisstudie MNQ-Sprung >= 15 Pkt in 3 s -> BTC-Bewegung in MNQ-Richtung ($ je BTC, ab Sprungsekunde): " + ", ".join(f"{o:+d}s {x:+.1f}" for o, x in zip((-3, 1, 2, 5, 10, 30, 60, 300), st))
          + f" | Spruenge je Tag {np.mean([d[3] for d in D]):.0f} | Kosten Vantage 20 $", flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); tage = sorted(os.path.basename(f)[:10] for f in glob.glob(P + "trades_london/*.parquet") if os.path.basename(f)[:10] >= "2026-03-01")
    for name, vs in (("ECHT", 0), ("ZUFALL (BTC um 19 Tage versetzt)", 19)):
        with mp.Pool(3) as pool: D = [d for d in pool.imap(tag_job2, [(tg, vs) for tg in tage]) if d is not None]
        R, top = auswerten2(D, name)
        if vs == 0: R.to_csv("nacht/r439_mnq_fuehrt_btc.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
