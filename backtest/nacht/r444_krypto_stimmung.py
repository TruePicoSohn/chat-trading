# Runde 444 (Nutzer: "such nach allem"): KRYPTO-STIMMUNG (Binance-Futures-Metriken, 5 Min) als Signal fuer MNQ (bisher nur fuer BTC selbst getestet, r299/Lektion 61).
#   Merkmale: Open-Interest-Aenderung 30/60 Min, Taker-Kauf/Verkauf-Verhaeltnis, Top-Trader-Long/Short-Verhaeltnis (Aenderung 60 Min), jeweils z-Wert (rollend 1 Tag).
#   Signal: Merkmal im oberen/unteren 10 %%-Bereich (Grenzen nur aus Teil 1) -> MNQ mit / gegen. Nur Werte, die zur Minute schon veroeffentlicht waren (asof, +5 Min Verzug).
#   Ausstiege wie r431. 3-Teil-Pruefung + Zufall: Metriken um 23 Tage versetzt.
import sys, itertools, zipfile; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def metriken():
    fs = sorted(glob.glob("daten/binance_metrics/BTCUSDT-metrics-2025-12-*.zip") + glob.glob("daten/binance_metrics/BTCUSDT-metrics-2026-*.zip")); xs = []
    for f in fs:
        z = zipfile.ZipFile(f); xs.append(pd.read_csv(z.open(z.namelist()[0])))
    x = pd.concat(xs); x["t"] = pd.to_datetime(x.create_time).values.astype("datetime64[s]").astype(np.int64) + 300; x = x.drop_duplicates("t").set_index("t").sort_index()   # +5 Min Veroeffentlichungsverzug
    M = pd.DataFrame(index=x.index)
    M["OI_30"] = np.log(x.sum_open_interest).diff(6); M["OI_60"] = np.log(x.sum_open_interest).diff(12)
    M["Taker"] = np.log(x.sum_taker_long_short_vol_ratio); M["TopTrader_60"] = np.log(x.sum_toptrader_long_short_ratio).diff(12); M["Masse_LS_60"] = np.log(x.count_long_short_ratio).diff(12)
    return (M - M.rolling(288, min_periods=100).mean()) / M.rolling(288, min_periods=100).std()
def suche(B, M, t_utc, name, versatz=0):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n3 = np.sum(tage >= g2); i1 = np.searchsorted(tag, g1)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; rows = []
    idx = np.searchsorted(M.index.to_numpy(), t_utc - versatz * 86400, side="right") - 1; ok = idx >= 0
    for mn in M.columns:
        z = np.where(ok, M[mn].to_numpy()[np.maximum(idx, 0)], np.nan); lo, hi = np.nanquantile(z[:i1], [0.1, 0.9]); zz = np.nan_to_num(z)
        sig0 = np.where(zz > hi, 1, np.where(zz < lo, -1, 0)); sig0[np.isnan(z)] = 0
        for modus, (sn, sv), (sa, za, tm) in itertools.product(("mit", "gegen"), sess.items(), AUS2):
            s = np.where(sv, sig0 if modus == "mit" else -sig0, 0).astype(np.int64); r, t = sim2(O, H, L, C, tag, s, atr * sa, atr * za, tm, TK, 0.5); v = r * 2.0
            a1 = v[t < g1]
            if len(a1) < 0.3 * n1: continue
            a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
            rows.append((mn, modus, sn, sa, za, tm, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["Merkmal", "Modus", "Sitzung", "Stop_ATR", "Ziel_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(R)} Varianten | Median PF 1/2/3 {R.PF1.median():.3f}/{R.PF2.median():.3f}/{R.PF3.median():.3f} | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken(); t = utc_minute(B); M = metriken(); print(f"Metriken: {len(M)} 5-Min-Werte {pd.Timestamp(M.index[0], unit='s')} .. {pd.Timestamp(M.index[-1], unit='s')}", flush=True)
    R, top = suche(B, M, t, "ECHT"); R.to_csv("nacht/r444_krypto_stimmung.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
    suche(B, M, t, "ZUFALL (Metriken 23 Tage versetzt)", 23); suche(B, M, t, "ZUFALL (Metriken 41 Tage versetzt)", 41)
