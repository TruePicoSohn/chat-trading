# r868 (Korrektur, keine Auswahl): BTC-TREND im Gesamtplan war in r858/r865 am AUSSTIEGSTAG verbucht (2021: +120.000 $ je 100K aus einem Trade,
# der schon 10/2020 begann). Hier: Tag fuer Tag nach Marktwert, Positionen erst ab Simulationsstart 2021, 20 % Nennwert je 100K beim Einstieg,
# Kosten 0,09 %/Runde (halb Ein-, halb Ausstieg) + 0,05 %/Nacht. Danach Kontorechnung wie r865b (EIN Konto).
# Aufruf: cd backtest/nacht && python3 r868_trend_korrektur.py
import glob, zipfile, numpy as np, pandas as pd
src = open("r865_10k_ziel.py").read(); exec(src[:src.index('q("r865 - Wie')]); LOG.clear()
src_k = src[src.index("def konto("):src.index("def lauf(")].replace("if cum >= PUF + 0.02 * S0", "PUF = puf_pct * S\n        if cum >= PUF + 0.02 * S0"); exec(src_k)
T_ = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if int(f[-11:-7]) < 2019: continue
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4]); d.columns = ["t", "o", "c"]
    d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T_.append(d)
K = pd.concat(T_).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
D = pd.DataFrame({"o": K.o.values, "c": K.c.values}, index=(ny + pd.Timedelta(hours=6)).normalize()).groupby(level=0).agg(O=("o", "first"), C=("c", "last"))
s50 = D.C.rolling(50).mean(); want = (D.C > s50).values; O_, C_ = D.O.values, D.C.values
pnl = np.zeros(len(D)); pos = 0; u = 0.0; START = pd.Timestamp("2021-01-01")
for i in range(1, len(D)):
    if D.index[i] < START: continue
    if pos == 1:
        if not want[i - 1]: pnl[i] = u * (O_[i] - C_[i - 1]) - 0.00045 * u * O_[i]; pos = 0; continue      # raus zur Eroeffnung
        pnl[i] = u * (C_[i] - C_[i - 1]) - 0.0005 * u * C_[i - 1]                                          # Tag gehalten + Nacht-Finanzierung
    elif want[i - 1] and D.index[i - 1] >= START - pd.Timedelta(days=1):
        u = 20000.0 / O_[i]; pos = 1; pnl[i] = u * (C_[i] - O_[i]) - 0.00045 * 20000.0
mtm = pd.Series(pnl, index=D.index)
q("r868 - BTC-TREND nach Marktwert (je 100K) je Jahr: " + ", ".join(f"{j}: {v:+,.0f}" for j, v in mtm[mtm.index >= START].groupby(mtm[mtm.index >= START].index.year).sum().items()))
q("        alt (am Ausstiegstag verbucht):  " + ", ".join(f"{j}: {v:+,.0f}" for j, v in trend.groupby(trend.index.year).sum().items()))
tr_neu = mtm.reindex(dt).fillna(0)
# BTC handelt auch am Wochenende: Sa/So-Ergebnisse auf den naechsten Plan-Tag legen
rest = mtm[(mtm.index >= START) & ~mtm.index.isin(dt)]
for d_, v in rest.items(): i = dt.searchsorted(d_); tr_neu.iloc[min(i, len(dt) - 1)] += v
Y_alt = Y.copy(); Y = (T.y + orb + l20 + tr_neu).rename("y")
for nm, y in (("ALT (Trend am Ausstiegstag)", Y_alt), ("NEU (Trend nach Marktwert)", Y)):
    x = y[y.index >= START]; e = x.cumsum()
    q(f"  {nm}: {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Monat je 100K | groesster Rueckgang {(e - e.cummax()).min():+,.0f} $ | schlimmster Tag {x.min():+,.0f}")
q("\nEIN Konto, korrigiert (Puffer 10 % der aktuellen Groesse, 1.500 Pfade x 48 Monate):")
for nm, von, bis in (("NORMAL wie 2021-2026", "2021-01-01", "2026-12-31"), ("STARK wie 2025-2026", "2025-01-01", "2026-12-31")):
    q(f"\n{nm}:")
    for S0 in (100000, 200000):
        for risiko in (1.0, 1.15):
            for sc in (False, True):
                E, mm = lauf(von, bis, S0, sc, risiko)
                q(f"  {S0 / 1000:4.0f}K Risiko x{risiko:.2f} Scaling {'ja  ' if sc else 'nein'} | Gewinn {mm * S0 / 1e5:+7,.0f} $/Mon | Auszahlung/Monat J1 {E.j1.median():6,.0f} J2 {E.j2.median():6,.0f} "
                  f"J3 {E.j3.median():6,.0f} J4 {E.j4.median():6,.0f} | 10K ab Monat {E.m10k.median():4.0f} ({E.m10k.notna().mean():4.0%}) | Konto verloren {(E.verl > 0).mean():4.0%}"
                  + (f" | Groesse Ende {E.S.median() / 1000:,.0f}K" if sc else ""))
pd.DataFrame({"trend_mtm": tr_neu, "y_neu": Y}).to_parquet("r868_plan_tage.parquet"); open("r868_log.txt", "w").write("\n".join(LOG) + "\n")
