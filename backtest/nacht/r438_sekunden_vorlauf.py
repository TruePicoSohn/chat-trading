# Runde 438 (Nutzer: "such nach allem"): KREUZMARKT-VORLAUF IM SEKUNDENBEREICH (nie zuvor). r431 zeigte: BTC->MNQ 1-Min-Korrelation echt, aber winzig (0,013).
#   Frage: ist der Vorlauf in den ersten Sekunden nach einem BTC-SPRUNG gross genug fuer MNQ-Kosten? Binance-BTCUSDT-Ticks (Maerz-Sep 2026) + MNQ-Ticks, 1-Sekunden-Raster.
#   Ereignis: BTC-Rendite ueber w s (1/3/10) >= thr Basispunkte (5/10/20/40). MNQ-Einstieg nach Latenz L (1 s / 2 s) Markt +1 Tick (letzter Trade-Preis dieser Sekunde),
#   Ausstieg nach h s (5/15/30/60/300) Markt -1 Tick, 0,5 Pkt Gebuehr, nicht ueberlappend. Mit BTC-Richtung bzw. dagegen. Sitzung: Asien+London / NY / alle.
#   Pruefung: 3-Teil-Split der Tage; Eichung: BTC um zufaellige 1..20 Tage versetzt (gleiche Sprungzahl, kein Gleichlauf).
import os, glob, itertools; import numpy as np, pandas as pd, multiprocessing as mp, numba
P = "daten/ticks_MNQ/"; TK = 0.25; WS = (1, 3, 10); THR = (5, 10, 20, 40); LAT = (1, 2); HS = (5, 15, 30, 60, 300)
def sek_raster(t_ms, px, s0, s1):
    s = (t_ms // 1000).astype(np.int64); g = np.r_[np.flatnonzero(np.diff(s)) + 1, len(s)] - 1; out = np.full(s1 - s0, np.nan)
    k = s[g] - s0; ok = (k >= 0) & (k < s1 - s0); out[k[ok]] = px[g[ok]]
    return pd.Series(out).ffill().to_numpy()
def btc_lade(tag_utc):
    f = f"daten/ticks_BTCUSDT/{tag_utc}.parquet"
    return pd.read_parquet(f, columns=["price", "t"]) if os.path.exists(f) else None
@numba.njit
def handel(ev_s, ev_d, mnq, lat, h, gap_ok):
    out = np.empty(len(ev_s)); k = 0; frei = -1
    for q in range(len(ev_s)):
        s = ev_s[q] + lat
        if s < frei or s + h >= len(mnq): continue
        if not gap_ok[s] or not gap_ok[s + h]: continue
        e = mnq[s] + ev_d[q] * TK; x = mnq[s + h] - ev_d[q] * TK
        if np.isnan(e) or np.isnan(x): continue
        out[k] = (x - e) * ev_d[q] - 0.5; k += 1; frei = s + h
    return out[:k]
def tag_job(args):
    tg, versatz = args
    fs = [f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag", "trades_asien")]
    if not all(os.path.exists(f) for f in fs): return None
    m = pd.concat([pd.read_parquet(f, columns=["price", "t"]) for f in fs]).sort_values("t", kind="stable")
    if np.abs(np.diff(m.price.to_numpy())).max() > 50: return None
    s0 = int(m.t.min() // 1000); s1 = int(m.t.max() // 1000) + 1
    d0 = pd.Timestamp(s0, unit="s").normalize(); bt = []
    for dd in (d0 - pd.Timedelta(days=versatz), d0 + pd.Timedelta(days=1) - pd.Timedelta(days=versatz)):
        x = btc_lade(str(dd.date()))
        if x is not None: bt.append(x)
    if not bt: return None
    b = pd.concat(bt).sort_values("t", kind="stable"); b_t = b.t.to_numpy(np.int64) + versatz * 86400000
    mnq = sek_raster(m.t.to_numpy(np.int64), m.price.to_numpy(np.float64), s0, s1); btc = sek_raster(b_t, b.price.to_numpy(np.float64), s0, s1)
    if np.isnan(btc).mean() > 0.2: return None
    # MNQ-Handelspause (letzter Trade > 60 s alt) ausschliessen
    last = np.full(s1 - s0, -10**9); ks = (m.t.to_numpy(np.int64) // 1000 - s0); last[np.unique(ks)] = np.unique(ks); last = np.maximum.accumulate(last); gap_ok = (np.arange(s1 - s0) - last) <= 60
    sek = np.arange(s0, s1); ny = pd.to_datetime(sek, unit="s", utc=True).tz_convert("America/New_York"); mny = (ny.hour * 60 + ny.minute).to_numpy()
    sess = {"alle": np.ones(len(sek), bool), "Asien+London": (mny >= 1080) | (mny < 570), "NY": (mny >= 570) & (mny < 960)}
    erg = {}; korr = {}
    lb = np.log(btc)
    for w in WS:
        r = np.full(len(lb), np.nan); r[w:] = (lb[w:] - lb[:-w]) * 1e4
        for thr in THR:
            ev = np.flatnonzero(np.abs(np.nan_to_num(r)) >= thr)
            if len(ev): ev = ev[np.r_[True, np.diff(ev) > w]]             # Sprung-Cluster: erstes Sekunden-Ereignis
            for sn, sm in sess.items():
                e2 = ev[sm[ev]]; d = np.sign(r[e2]).astype(np.int64)
                for lat, h in itertools.product(LAT, HS):
                    erg[(w, thr, sn, lat, h, "mit")] = handel(e2, d, mnq, lat, h, gap_ok); erg[(w, thr, sn, lat, h, "gegen")] = handel(e2, -d, mnq, lat, h, gap_ok)
    # Ereignisstudie: mittlere MNQ-Bewegung (Pkt) in BTC-Richtung VOR und NACH dem Sprung (w=3, thr=10)
    r3 = np.full(len(lb), np.nan); r3[3:] = (lb[3:] - lb[:-3]) * 1e4; ev = np.flatnonzero(np.abs(np.nan_to_num(r3)) >= 10); ev = ev[(ev > 10) & (ev < len(lb) - 61)]
    d = np.sign(r3[ev]); studie = np.array([np.nanmean((mnq[ev + o] - mnq[ev]) * d) if len(ev) else np.nan for o in (-3, 1, 2, 5, 10, 30, 60)])
    return tg, erg, studie, len(ev)
def auswerten(D, name):
    tage = [d[0] for d in D]; nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; rows = []
    pf = lambda v: v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
    n1 = sum(t < g1 for t in tage); n3 = sum(t >= g2 for t in tage)
    for key in D[0][1]:
        a1 = np.concatenate([d[1][key] for d in D if d[0] < g1]); a2 = np.concatenate([d[1][key] for d in D if g1 <= d[0] < g2]); a3 = np.concatenate([d[1][key] for d in D if d[0] >= g2])
        if len(a1) < 0.5 * n1: continue
        a1 = a1 * 2; a2 = a2 * 2; a3 = a3 * 2
        rows.append((*key, len(a1) / n1, (a1 > 0).mean(), a1.mean() / 2, pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["w_s", "thr_bp", "Sitzung", "Latenz_s", "Halten_s", "Modus", "T1_Tag", "WR1", "Pkt1_netto", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(D)} Tage, {len(R)} Varianten (>= 0,5/Tag) | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    st = np.nanmean(np.vstack([d[2] for d in D]), axis=0)
    print("  Ereignisstudie BTC-Sprung >= 10 bp in 3 s (Mittel MNQ-Bewegung in BTC-Richtung, Pkt, ab Sprungsekunde): " + ", ".join(f"{o:+d}s {x:+.2f}" for o, x in zip((-3, 1, 2, 5, 10, 30, 60), st))
          + f" | Spruenge je Tag {np.mean([d[3] for d in D]):.0f}", flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); tage = sorted(os.path.basename(f)[:10] for f in glob.glob(P + "trades_london/*.parquet") if os.path.basename(f)[:10] >= "2026-03-01")
    rng = np.random.default_rng(438)
    for name, vs in (("ECHT", 0), ("ZUFALL (BTC versetzt)", int(rng.integers(1, 21)))):
        with mp.Pool(3) as pool: D = [d for d in pool.imap(tag_job, [(tg, vs) for tg in tage]) if d is not None]
        if vs: print(f"Zufall: BTC um {vs} Tage versetzt", flush=True)
        R, top = auswerten(D, name)
        if vs == 0: R.to_csv("nacht/r438_sekunden.csv", index=False); print(top.round(3).to_string(index=False), flush=True)
