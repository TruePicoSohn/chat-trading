# Runde 442: (a) UEBERNACHT-EFFEKT (Literatur: Aktienindex-Rendite entsteht grossteils ausserhalb der Kassasitzung) - mehrstuendig halten, Markt rein/raus +-1 Tick, 0,5 Pkt.
#   Start 18:00/20:00/00:00/03:00 NY, Ende 03:00/08:00/09:30 (+ Vergleich Kassa 09:30-16:00), Long/Short, optional Notstop 3x ATR(60 Min). 3-Teil-Pruefung + Monatsbild.
# (b) WOCHENEND-VORLAUF: BTC (Binance 1 Min) Fr 17:00 -> So 18:00 NY vs. MNQ ab Sonntagseroeffnung (+1 h, +3 h, +6 h, bis Mo 09:30, bis Mo 16:00). Korrelation + Handel in BTC-Richtung.
import sys, itertools; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def fenster(B, a, b, d):
    O, C, tod = B["O"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64); out = []; tg = []
    m = (tod >= a) & (tod < b); idx = np.flatnonzero(m); t = tag[idx]; g = np.r_[0, np.flatnonzero(np.diff(t)) + 1, len(idx)]
    for s_, e_ in zip(g[:-1], g[1:]):
        ii = idx[s_:e_]
        if len(ii) < (b - a) * 0.5: continue
        out.append(((C[ii[-1]] - d * TK) - (O[ii[0]] + d * TK)) * d - 0.5); tg.append(t[s_])
    return np.array(out) * 2.0, np.array(tg)
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken(); tag = B["tag"].astype(np.int64); tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]
    rows = []
    for (an, a), (bn, b), d in itertools.product((("18:00", -360), ("20:00", -240), ("00:00", 0), ("03:00", 180)), (("03:00", 180), ("08:00", 480), ("09:30", 570), ("16:00", 960)), (1, -1)):
        if b <= a: continue
        v, t = fenster(B, a, b, d); rows.append((an, bn, "LONG" if d == 1 else "SHORT", len(v), (v > 0).mean(), pf(v[t < g1]), pf(v[(t >= g1) & (t < g2)]), pf(v[t >= g2]), pf(v), v.sum() / len(v)))
    v, t = fenster(B, 570, 960, 1); rows.append(("09:30", "16:00 (Kassa)", "LONG", len(v), (v > 0).mean(), pf(v[t < g1]), pf(v[(t >= g1) & (t < g2)]), pf(v[t >= g2]), pf(v), v.sum() / len(v)))
    R = pd.DataFrame(rows, columns=["Start_NY", "Ende_NY", "Richt", "Tage", "WR", "PF1", "PF2", "PF3", "PF_ges", "USD_je_Tag"]); print("=== (a) Uebernacht-Fenster (1 Trade je Tag, 1 MNQ) ===\n" + R.round(2).to_string(index=False), flush=True)
    # Kontrolle: Long-Drift des ganzen Zeitraums (Kauf erster Tag, Verkauf letzter Tag) zum Vergleich
    print(f"  Kontrolle Buy&Hold-Drift: {B['C'][-1] - B['O'][0]:+.0f} Pkt ueber {nT} Tage ({(B['C'][-1] - B['O'][0]) / nT * 2:+.1f} $/Tag je MNQ)", flush=True)
    # (b) Wochenende
    t_utc = utc_minute(B); btc = pd.read_parquet("daten/btc_binance_1m_247.parquet", columns=["t", "c"]).drop_duplicates("t").set_index("t").c
    wt = np.array([pd.Timestamp(os.path.basename(DATEN[k])[:10]).dayofweek for k in range(len(DATEN))]); zeilen = []
    for k in tage:
        if wt[k] != 0: continue                                            # Montags-Handelstag beginnt So 18:00 NY
        ii = np.flatnonzero(tag == k)
        if len(ii) < 600 or B["tod"][ii[0]] > -350: continue
        prev = tage[tage < k]
        if not len(prev): continue
        jp = np.flatnonzero(tag == prev[-1]); fr_close = B["C"][jp[-1]]; t_fr = t_utc[jp[-1]]; t_so = t_utc[ii[0]]
        b0 = btc.asof(t_fr); b1 = btc.asof(t_so - 60)
        if not np.isfinite(b0) or not np.isfinite(b1): continue
        br = (b1 / b0 - 1) * 1e4; o = B["O"][ii[0]]; tod = B["tod"][ii]
        def nach(m): j = ii[np.searchsorted(tod, m) - 1] if np.searchsorted(tod, m) > 0 else ii[0]; return B["C"][j] - o
        zeilen.append((os.path.basename(DATEN[k])[:10], br, o - fr_close, nach(-300), nach(-180), nach(0), nach(570), nach(960)))
    W = pd.DataFrame(zeilen, columns=["Montag", "BTC_Wochenende_bp", "MNQ_Luecke", "bis_19Uhr", "bis_21Uhr", "bis_00Uhr", "bis_Mo_0930", "bis_Mo_1600"])
    print(f"\n=== (b) Wochenende ({len(W)} Wochen) ===\n  Korrelation BTC-Wochenende mit: " + ", ".join(f"{c} {np.corrcoef(W.BTC_Wochenende_bp, W[c])[0, 1]:+.2f}" for c in W.columns[2:]), flush=True)
    for c in W.columns[3:]:
        x = (np.sign(W.BTC_Wochenende_bp) * W[c] - 2 * TK - 0.5) * 2.0; print(f"  Handel in BTC-Richtung ab So-Eroeffnung {c}: {len(x)} Trades, WR {(x > 0).mean():.0%}, PF {pf(x.to_numpy()):.2f}, {x.mean():+.0f} $/Trade", flush=True)
    W.to_csv("nacht/r442_wochenende.csv", index=False); R.to_csv("nacht/r442_uebernacht.csv", index=False)
