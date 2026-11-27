# r661: KORREKTUR HistData-Zeitstempel (Fund 27.11. durch Abgleich mit dem Vantage-Strategietester des Nutzers):
# HistData-XAUUSD-Etiketten sind NICHT festes EST. Bis 2018 = New-Yorker Ortszeit (mit US-Sommerzeit), ab 2019 = London-Zeit - 5 h (EU-Sommerzeit).
# Bisherige Umrechnung (Etikett + 5 h) war deshalb im Sommer 1 h zu spaet. Korrektur: UTC_neu = UTC_alt - 1 h, wenn (Jahr <= 2018 und US-Sommerzeit) oder (Jahr >= 2019 und EU-Sommerzeit).
# Dann: GNF-Referenz (r659-Regeln, 1-Min-Kerzen) auf korrigierten Zeiten 2009-2026 + Abgleich mit Vantage-Tester 2024-01..2026-11. NUR TICKS (Kerzen aus Ticks).
import sys, importlib.util, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
spec = importlib.util.spec_from_file_location("r659", "nacht/r659_gnf_bot_abgleich.py"); r659 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r659)
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
BL = [("2009-12", 2009, 2012), ("2013-16", 2013, 2016), ("2017-20", 2017, 2020), ("2021-23", 2021, 2023), ("2024-26", 2024, 2026)]

def korrigiere(t_alt):
    u = pd.to_datetime(t_alt, unit="s", utc=True)
    us = np.asarray(u.tz_convert("America/New_York").map(lambda x: x.utcoffset().total_seconds() == -14400), bool)
    eu = np.asarray(u.tz_convert("Europe/London").map(lambda x: x.utcoffset().total_seconds() == 3600), bool)
    j = u.year.values; flag = np.where(j <= 2018, us, eu)
    return t_alt - 3600 * flag.astype(np.int64)

if __name__ == "__main__":
    K = pd.read_csv(SP + "gold1m_bot.csv")
    tag = pd.to_datetime(K.t, unit="s").dt.normalize(); einzig = pd.Series(K.t.values).groupby(tag.values).transform("first")   # Korrektur je Kalendertag (schneller)
    tn = korrigiere(K.t.values)
    K2 = K.assign(t=tn).sort_values("t", kind="stable").drop_duplicates("t", keep="first").reset_index(drop=True)
    print(f"korrigiert: {int((tn != K.t.values).sum()):,} von {len(K):,} Kerzen um 1 h verschoben; monoton: {bool((np.diff(K2.t.values) > 0).all())}", flush=True)
    # Probe: Sitzungsbeginn nach der Korrektur in NY-Zeit
    t = K2.t.values; g = np.r_[True, np.diff(t) > 1800]; ny = pd.to_datetime(t[g], unit="s", utc=True).tz_convert("America/New_York")
    h = ny.hour.values; print("Sitzungsbeginn NY-Stunde nach Korrektur (16-19 Uhr):", dict(zip(*np.unique(h[np.isin(h, [16, 17, 18, 19])], return_counts=True))))
    K2.to_csv(SP + "gold1m_bot_korr.csv", index=False, float_format="%.1f")
    R_alt = pd.read_csv(SP + "gnf_referenz.csv"); R = r659.referenz(K2); R.to_csv(SP + "gnf_referenz_korr.csv", index=False)
    for nm, X in (("ALT (Zeiten im Sommer 1 h verschoben)", R_alt), ("KORRIGIERT (echte NY-Zeit)", R)):
        j = pd.to_datetime(X.tag).dt.year.values; n = X.pnl.values - 0.42
        bl = [round(10 * n[(j >= a) & (j <= b)].sum()) for _, a, b in BL]; pfb = [round(pf(n[(j >= a) & (j <= b)]), 2) for _, a, b in BL]
        print(f"\nGNF {nm}: {len(X)} Trades, Treffer {100 * (n > 0).mean():.0f} %, PF (0,42 $/oz) {pf(n):.2f}, Summe je 0,1 Lot {10 * n.sum():+,.0f} $")
        print(f"   Bloecke PF {pfb} | $ je 0,1 Lot {bl}")
    V = pd.read_csv(SP + "vantage_gnf_trades.csv"); V["tag"] = pd.to_datetime(V.tag).dt.date; R["tag"] = pd.to_datetime(R.tag).dt.date
    Rv = R[(R.tag >= pd.Timestamp("2024-01-01").date()) & (R.tag <= pd.Timestamp("2026-11-13").date())]; Vv = V[V.tag <= pd.Timestamp("2026-11-13").date()]
    M = Rv.merge(Vv, on="tag", how="outer", suffixes=("_hd", "_vt"), indicator=True); b = M[M._merge == "both"]
    print(f"\nAbgleich mit Vantage-Tester (bis 13.11.2026): beide {len(b)} | nur korrigierter Backtest {(M._merge == 'left_only').sum()} | nur Vantage {(M._merge == 'right_only').sum()} "
          f"| gleiche Richtung {100 * (b.richtung_hd == b.richtung_vt).mean():.0f} % | Einstieg |Diff| Median {np.median(abs(b.ein_vt - b.ein_hd)):.2f} $")
    print(f"  Zeitraum: korrigierter Backtest {len(Rv)} Trades PF (0,42) {pf(Rv.pnl.values - 0.42):.2f} Summe {10 * (Rv.pnl - 0.42).sum():+,.0f} $ | Vantage {len(Vv)} Trades PF {pf(Vv.gewinn.values):.2f} Summe {Vv.gewinn.sum():+,.0f} $")
