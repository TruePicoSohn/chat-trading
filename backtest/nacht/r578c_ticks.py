# r578c: Tick-Pruefung der r578-Familie A1 (Limit an der FVG-Kante, Ziel naechstes Level) auf ECHTEN MNQ-Trades (Databento, 245 Tage 2024-11..2026-11).
# Ausfuehrung wie r566 (gepruefte tick_trade-Handrechnungen): Limit erst bei Trade 1 Tick durch, Ziel erst 1 Tick durch, Stop zum Trade - 1 Tick, Ausstieg 15:55,
# Kommission 1,24 Pkt; Minutenmodell = ict_lib.sim mit 1,74 Pkt. Puffer 0,1 ATR, Gueltigkeit 12 Kerzen (wie r578).
# Erwartung (vorab): Minutenmodell und Ticks gleichgerichtet (Vorzeichen >= 90 %, Korrelation >= 0,9); Abweichung des Tick-PF gegenueber Minute zeigt den Modellfehler.
import sys; sys.path.insert(0, "nacht")
exec(open("nacht/r566_tick_pruefung.py").read().split("zeilen = []; vergleich = []")[0])
g8 = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g8)
D8, LV8 = g8["laden"]("daten/mnq_1m_db.parquet"); assert len(D8["O"]) == len(O) and np.allclose(D8["C"], C)
S8 = g8["setups_alle"](D8, LV8, 0.1, 12); zeilen = []
namen = [f"A0 FVG {tf}m Kante Ziel 2R" for tf in (10, 15)] + [f"A1 FVG {tf}m Kante Ziel {z}" for tf in (5, 10, 15, 30) for z in ("MSNR-Tag", "MSNR-4h", "VP-Monat")]
for nm in namen:
    X = S8[nm]; X = X[np.argsort(X[:, 0], kind="stable")]
    su = (X[:, 0].astype(np.int64), X[:, 1].astype(np.int64), X[:, 2].astype(np.int64), X[:, 3], X[:, 4], X[:, 5], X[:, 6].astype(np.int64))
    tick_ok = np.array([pd.Timestamp(int(TS[min(i, len(TS) - 1)]), unit="s").strftime("%Y-%m-%d") in tage_da for i in su[0]])
    su_t = tuple(x[tick_ok] for x in su)
    m_out, m_fi, _ = I.sim(*su_t, O, H, L, C, MI, TAG, 1.74); t_out = tick_lauf(*su_t)
    xm = m_out[:, 0]; xm = xm[~np.isnan(xm)]; xt = t_out[~np.isnan(t_out)]; beide = ~np.isnan(m_out[:, 0]) & ~np.isnan(t_out)
    zeilen.append({"Variante": nm, "N Minute": len(xm), "PF Minute": round(pf(xm), 2), "Pkt Minute": round(xm.mean(), 2), "N Tick": len(xt), "PF Tick": round(pf(xt), 2),
                   "Pkt Tick": round(xt.mean(), 2), "gemeinsam": int(beide.sum()),
                   "Vorzeichen %": round(100 * np.mean(np.sign(m_out[beide, 0]) == np.sign(t_out[beide])), 0) if beide.any() else np.nan,
                   "Korrelation": round(np.corrcoef(m_out[beide, 0], t_out[beide])[0, 1], 2) if beide.sum() > 5 else np.nan}); print(zeilen[-1], flush=True)
R_ = pd.DataFrame(zeilen); pd.set_option("display.width", 250); print(R_.to_string(index=False)); R_.to_csv("nacht/r578c_ticks.csv", index=False)
