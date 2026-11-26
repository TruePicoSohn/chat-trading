# r636: Grid-Bot des Nutzers (r635-Nachbau, exakt nach Code) mit 50.000-$-Konto (Nutzer 26.11.: "mit 50k Account testen bitte"). NUR TICKS (MNQ 2024-11..2026-11).
# (1) Normales 50K-Konto: Equity-Boden 40.000 $ (20 % wie Standard 8.000/10.000), Positionen ueber Nacht erlaubt.
# (2) Prop-50K (LucidFlex/MFFU-artig): Verlustgrenze 2.000 $ nachlaufend auf Tagesschluss-Equity (17:00 ET), rastet bei +2.100 auf 50.100 ein; Pruefung je Kerze auf das
#     ungünstigste Kerzenextrem (Long am Tief, Short am Hoch); Bruch -> Liquidation zum Grenzwert, neues Konto; um 16:55 ET alles flat (Prop-Regel), keine neuen Grids bis 18:00.
# Nach jedem Verlust neues Konto (gezaehlt). Der Code-Fehler (Endlosschleife nach dem Boden) ist hier behoben: am Boden wird geschlossen und neu begonnen.
import sys, os, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
exec(open("nacht/r635_grid_mnq.py").read().rsplit('if __name__ == "__main__":', 1)[0])

@numba.njit
def sim50(o, h, l, c, ema, rsi, start, konto, schritt, tp, max_st, kost, long_an, short_an, prop, boden_fix, ny_min, tag_ende):
    n = len(c); EQ = np.full(n, np.nan); bal = konto; Le = np.zeros(64); Ln = 0; Se = np.zeros(64); Sn = 0
    stapel = 0; verl = 0; nach = 0.0; peak = konto; mll = konto - 2000.0; lock = False; zwang = 0
    for i in range(start, n - 1):
        f = o[i + 1]; ur = 0.0; uw = 0.0
        for k in range(Ln): ur += (c[i] - Le[k]) * 2.0; uw += (l[i] - Le[k]) * 2.0
        for k in range(Sn): ur += (Se[k] - c[i]) * 2.0; uw += (Se[k] - h[i]) * 2.0
        eq = bal + ur; EQ[i] = eq
        if prop:
            if (Ln + Sn) > 0 and bal + uw <= mll:                                                  # Bruch der Verlustgrenze (ungünstigstes Extrem)
                bal = mll - kost * 2.0 * (Ln + Sn); Ln = 0; Sn = 0; verl += 1; nach += konto - bal; bal = konto; peak = konto; mll = konto - 2000.0; lock = False; continue
            if tag_ende[i]:                                                                            # Tagesschluss: nachlaufende Grenze
                if eq > peak: peak = eq
                if not lock:
                    mll = max(mll, peak - 2000.0)
                    if peak >= konto + 2100.0: mll = konto + 100.0; lock = True
            if ny_min[i] == 16 * 60 + 55 and (Ln + Sn) > 0:
                for k in range(Ln): bal += (f - Le[k]) * 2.0 - kost * 2.0
                for k in range(Sn): bal += (Se[k] - f) * 2.0 - kost * 2.0
                Ln = 0; Sn = 0; zwang += 1; continue
            if ny_min[i] >= 16 * 60 + 55 and ny_min[i] < 18 * 60: continue
        else:
            if (Ln + Sn) > 0 and eq <= boden_fix:
                for k in range(Ln): bal += (f - Le[k]) * 2.0 - kost * 2.0
                for k in range(Sn): bal += (Se[k] - f) * 2.0 - kost * 2.0
                Ln = 0; Sn = 0; verl += 1; nach += konto - bal; bal = konto; continue
        zu = False
        if Ln > 0:
            avg = 0.0
            for k in range(Ln): avg += Le[k]
            avg /= Ln
            if h[i] >= avg + tp:
                for k in range(Ln): bal += (f - Le[k]) * 2.0 - kost * 2.0
                stapel += 1; Ln = 0; zu = True
        if Sn > 0:
            avg = 0.0
            for k in range(Sn): avg += Se[k]
            avg /= Sn
            if l[i] <= avg - tp:
                for k in range(Sn): bal += (Se[k] - f) * 2.0 - kost * 2.0
                stapel += 1; Sn = 0; zu = True
        if Ln > 0 and Ln < max_st and c[i] <= Le[Ln - 1] - schritt: Le[Ln] = f; Ln += 1
        if Sn > 0 and Sn < max_st and c[i] >= Se[Sn - 1] + schritt: Se[Sn] = f; Sn += 1
        if zu or (Ln + Sn) > 0 or not np.isfinite(rsi[i]): continue
        if long_an and c[i] > ema[i] and rsi[i] <= 45.0: Le[0] = f; Ln = 1
        elif short_an and c[i] < ema[i] and rsi[i] >= 55.0: Se[0] = f; Sn = 1
    ur = 0.0
    for k in range(Ln): ur += (c[n - 1] - Le[k]) * 2.0
    for k in range(Sn): ur += (Se[k] - c[n - 1]) * 2.0
    EQ[n - 1] = bal + ur
    return EQ, stapel, verl, nach, zwang

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    X = np.load(CACHE)["X"]; ts = X[:, 0].astype(np.int64); o, h, l, c = (X[:, k].copy() for k in range(1, 5))
    ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York"); ny_min = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    sess = ((ny - pd.Timedelta(hours=18)).normalize()).to_numpy(); tag_ende = np.r_[sess[1:] != sess[:-1], True]   # letzte Kerze vor 18:00-Sitzungswechsel
    ema, rsi = ema_rsi(c, 150, 5); grenze = pd.Timestamp("2025-12-01", tz="America/New_York")
    z = []
    for konto_art, prop in (("Normal 50K (Boden 40.000)", False), ("Prop 50K (MLL 2.000 nachlaufend, 16:55 flat)", True)):
        for nm, s_, t_, ms in (("Standard 1,5/2", 1.5, 2.0, 2), ("12,5/17 (Kurs-skaliert)", 12.5, 17.0, 2), ("5/7", 5, 7, 2), ("25/33", 25, 33, 2), ("50/67", 50, 67, 2),
                               ("12,5/17, 5 Stufen", 12.5, 17.0, 5)):
            EQ, stp, vl, nach, zw = sim50(o, h, l, c, ema, rsi, 200, 50000.0, s_, t_, ms, 1.74, True, True, prop, 40000.0, ny_min, tag_ende)
            E = pd.Series(EQ, index=ny).dropna(); e1 = E[E.index < grenze].iloc[-1]
            tg = E.groupby(E.index.date).last().diff().dropna()
            z.append({"Konto": konto_art, "Einstellung (Schritt/Ziel Pkt)": nm, "Stapel": stp, "Konten verloren": vl, "nachgeschossen $": round(nach),
                      "NETTO 2 Jahre $": round(E.iloc[-1] - 50000 - nach), "Jahr 1 $": round(e1 - 50000 - 0), "Konto Ende $": round(E.iloc[-1]),
                      "Sharpe": round(tg.mean() / tg.std() * np.sqrt(252), 2) if tg.std() > 0 else np.nan})
            print(z[-1], flush=True)
    D = pd.DataFrame(z); D.to_csv("nacht/r636_grid_mnq_50k.csv", index=False); print("\n" + D.drop(columns=["Jahr 1 $"]).to_string(index=False))
