# r635: XAUUSD-Grid-Bot des Nutzers (Code xauusd_grid_bot.rq, 26.11.) auf MNQ - NUR TICKS (Nutzer-Regel). Databento MNQ-Trades 2024-11-25..2026-11-24.
# Nachbau EXAKT nach Code (on_bar auf 1-Min-Kerzen, aus allen Ticks gebaut): Reihenfolge je Kerzenschluss: Equity-Boden (Equity <= Boden und Positionen -> alles
# schliessen) -> Ausstieg (Long: Kerzen-Hoch >= Schnitt + TP -> Seite schliessen; Short: Tief <= Schnitt - TP) -> Grid-Stufen (Schluss <= neuester Einstieg - Schritt,
# solange Stufen < max) -> wenn etwas geschlossen wurde: Ende -> Ersteinstieg NUR wenn gar keine Position offen (Long: Schluss > EMA150 und RSI5 <= 45, sonst Short:
# Schluss < EMA und RSI >= 55). Auftraege werden zum ersten Trade nach dem Kerzenschluss gefuellt (= Eroeffnung der naechsten Kerze). Nach dem Boden handelt der Bot
# weiter (wie im Code). Kosten 1,74 Pkt je Kontrakt und Rundturn (Hausstandard), 0,01 Lot -> 1 MNQ (2 $/Pkt). Kontraktwechsel: Preise rueckwaerts um die Rolllücke verschoben.
# Nach dem Boden: wie Code (weiter -> Endlosschleife), Bot stoppt, oder neues 10.000-$-Konto (Hauptrechnung, Nachschuss gezaehlt). Variante "TP als Limit": Ziel wird zum Preis Schnitt +/- TP gefuellt, sobald das Kerzen-Hoch/-Tief es erreicht (so wuerde man es sinnvoll bauen).
import sys, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd, numba
from concurrent.futures import ProcessPoolExecutor
from lesen import lies
CACHE = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mnq_1m_ticks.npz"

def datei_1m(f):
    d = lies(f)
    if len(d) == 0: return None
    d = d[d.inst == d.inst.value_counts().idxmax()]; t = d.t.to_numpy() // 10**9; p = d.price.to_numpy()
    m = t // 60; u, st = np.unique(m, return_index=True); en = np.r_[st[1:], len(m)]
    return int(d.inst.iloc[0]), np.c_[u * 60, p[st], np.maximum.reduceat(p, st), np.minimum.reduceat(p, st), p[en - 1]]

def baue():
    fs = sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet"))
    with ProcessPoolExecutor(4) as ex: R = [r for r in ex.map(datei_1m, fs, chunksize=4) if r is not None]
    adj = 0.0; teile = []
    for k in range(len(R) - 1, -1, -1):                                                              # rueckwaerts: aeltere Kontrakte um Rolllücke verschieben
        inst, B = R[k]; B = B.copy(); B[:, 1:] += adj; teile.append(B)
        if k > 0 and R[k - 1][0] != inst: adj += B[0, 1] - adj - R[k - 1][1][-1, 4]                 # erste Preis neu - letzter Preis alt (unverschoben)
    X = np.concatenate(teile[::-1]); X = X[np.argsort(X[:, 0], kind="stable")]
    np.savez(CACHE, X=X)

@numba.njit
def ema_rsi(c, n_ema, n_rsi):
    ema = np.empty_like(c); rsi = np.full_like(c, np.nan); a = 2.0 / (n_ema + 1); ema[0] = c[0]; ag = 0.0; al = 0.0
    for i in range(1, len(c)):
        ema[i] = ema[i - 1] + a * (c[i] - ema[i - 1]); ch = c[i] - c[i - 1]; g = max(ch, 0.0); l = max(-ch, 0.0)
        if i <= n_rsi:
            ag += g / n_rsi; al += l / n_rsi
            if i == n_rsi: rsi[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
        else:
            ag = (ag * (n_rsi - 1) + g) / n_rsi; al = (al * (n_rsi - 1) + l) / n_rsi; rsi[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return ema, rsi

@numba.njit
def sim(ts, o, h, l, c, ema, rsi, start, konto, boden, schritt, tp, max_st, kost, rsi_l, long_an, short_an, tp_limit, flat_min, ny_min, nach_boden):
    """Rueckgabe: Kontostand-Verlauf je Kerze (Equity), Anzahl Stapel, Gewinn-Stapel, Boden-Ereignisse, Zwangsschliessungen, max. Kontrakte."""
    n = len(c); EQ = np.full(n, np.nan); bal = konto
    Le = np.zeros(64); Ln = 0; Se = np.zeros(64); Sn = 0; stapel = 0; gew = 0; boden_n = 0; zwang = 0; maxk = 0; stapel_pnl = 0.0; aus = False; einzahl = 0.0
    for i in range(start, n - 1):
        if aus: EQ[i] = bal; continue
        f = o[i + 1]                                                                                     # Fuellung: erster Trade nach Kerzenschluss
        unreal = 0.0
        for k in range(Ln): unreal += (c[i] - Le[k]) * 2.0
        for k in range(Sn): unreal += (Se[k] - c[i]) * 2.0
        eq = bal + unreal; EQ[i] = eq
        # Tagesschluss (nur Variante prop-tauglich): alles flat
        if flat_min >= 0 and ny_min[i] == flat_min and (Ln + Sn) > 0:
            for k in range(Ln): bal += (f - Le[k]) * 2.0 - kost * 2.0
            for k in range(Sn): bal += (Se[k] - f) * 2.0 - kost * 2.0
            zwang += 1; Ln = 0; Sn = 0; continue
        if flat_min >= 0 and ny_min[i] >= flat_min and ny_min[i] < flat_min + 65: continue           # keine neuen Grids bis zur neuen Sitzung (18:00)
        if boden > 0 and eq <= boden and (Ln + Sn) > 0:
            for k in range(Ln): bal += (f - Le[k]) * 2.0 - kost * 2.0
            for k in range(Sn): bal += (Se[k] - f) * 2.0 - kost * 2.0
            boden_n += 1; Ln = 0; Sn = 0
            if nach_boden == 1: aus = True                                                           # Bot stoppt
            elif nach_boden == 2: einzahl += konto - bal; bal = konto                                  # neues Konto (Nachschuss gezaehlt)
            continue
        zu = False
        if Ln > 0:
            avg = 0.0
            for k in range(Ln): avg += Le[k]
            avg /= Ln
            if h[i] >= avg + tp:
                x = avg + tp if tp_limit else f; g = 0.0
                for k in range(Ln): g += (x - Le[k]) * 2.0 - kost * 2.0
                bal += g; stapel += 1; stapel_pnl += g; gew += 1 if g > 0 else 0; Ln = 0; zu = True
        if Sn > 0:
            avg = 0.0
            for k in range(Sn): avg += Se[k]
            avg /= Sn
            if l[i] <= avg - tp:
                x = avg - tp if tp_limit else f; g = 0.0
                for k in range(Sn): g += (Se[k] - x) * 2.0 - kost * 2.0
                bal += g; stapel += 1; stapel_pnl += g; gew += 1 if g > 0 else 0; Sn = 0; zu = True
        if Ln > 0 and Ln < max_st and c[i] <= Le[Ln - 1] - schritt: Le[Ln] = f; Ln += 1
        if Sn > 0 and Sn < max_st and c[i] >= Se[Sn - 1] + schritt: Se[Sn] = f; Sn += 1
        if Ln + Sn > maxk: maxk = Ln + Sn
        if zu or (Ln + Sn) > 0 or not np.isfinite(rsi[i]): continue
        if long_an and c[i] > ema[i] and rsi[i] <= rsi_l: Le[0] = f; Ln = 1
        elif short_an and c[i] < ema[i] and rsi[i] >= 100.0 - rsi_l: Se[0] = f; Sn = 1
    unreal = 0.0
    for k in range(Ln): unreal += (c[n - 1] - Le[k]) * 2.0
    for k in range(Sn): unreal += (Se[k] - c[n - 1]) * 2.0
    EQ[n - 1] = bal + unreal
    return EQ, stapel, gew, boden_n, zwang, maxk, stapel_pnl, einzahl

if __name__ == "__main__":
    import os; pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    if not os.path.exists(CACHE): baue()
    X = np.load(CACHE)["X"]; ts = X[:, 0].astype(np.int64); o, h, l, c = (X[:, k].copy() for k in range(1, 5))
    ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York"); ny_min = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    print(f"1-Min-Kerzen aus Ticks: {len(ts):,} ({ny[0]} .. {ny[-1]})", flush=True)
    ema, rsi = ema_rsi(c, 150, 5); jahr_grenze = int(pd.Timestamp("2025-12-01", tz="UTC").timestamp())
    def lauf(name, schritt=1.5, tp=2.0, max_st=2, kost=1.74, long_an=True, short_an=True, tp_limit=False, flat=-1, boden=8000.0, konto=10000.0, nb=2):
        EQ, st_, gw, bn, zw, mk, sp, ez = sim(ts, o, h, l, c, ema, rsi, 200, konto, boden, schritt, tp, max_st, kost, 45.0, long_an, short_an, tp_limit, flat, ny_min, nb)
        E = pd.Series(EQ, index=ny).dropna(); tag = E.groupby(E.index.date).last(); ret = tag.diff().dropna()
        mid = E[E.index < pd.Timestamp("2025-12-01", tz="America/New_York")]; e1 = mid.iloc[-1] if len(mid) else np.nan
        return {"Variante": name, "Stapel": st_, "Gewinn-Stapel %": round(100 * gw / max(st_, 1), 1), "Stapel netto $": round(sp), "Boden-Ereignisse": bn, "Zwangsschluss 16:55": zw,
                "max. Kontrakte": mk, "Konto Ende $": round(E.iloc[-1]), "Jahr 1 $": round(e1 - konto), "Jahr 2 $": round(E.iloc[-1] - e1),
                "tiefste Equity $": round(E.min()), "nachgeschossen $": round(ez), "NETTO $": round(E.iloc[-1] - konto - ez), "Sharpe": round(ret.mean() / ret.std() * np.sqrt(252), 2) if ret.std() > 0 else np.nan}
    R = [lauf("WIE CODE: nach Boden weiter (Endlosschleife)", nb=0), lauf("Standard, Bot stoppt am Boden", nb=1),
         lauf("Standard (1,5/2), neues 10k-Konto nach Boden"), lauf("Standard, TP als Limit", tp_limit=True),
         lauf("Standard, ohne Kosten (nur Info)", kost=0.0)]
    for s_, t_ in ((5, 7), (12.5, 17), (25, 33), (50, 67)):
        R.append(lauf(f"Schritt {s_} / TP {t_} Pkt (auf MNQ-Kurs skaliert x8,5 = 12,5/17)" if s_ == 12.5 else f"Schritt {s_} / TP {t_} Pkt", schritt=s_, tp=t_))
    R.append(lauf("Schritt 12,5 / TP 17, TP als Limit", schritt=12.5, tp=17, tp_limit=True))
    R.append(lauf("Schritt 12,5 / TP 17, 5 Stufen", schritt=12.5, tp=17, max_st=5))
    R.append(lauf("Schritt 12,5 / TP 17, nur Long", schritt=12.5, tp=17, short_an=False))
    R.append(lauf("Schritt 12,5 / TP 17, nur Short", schritt=12.5, tp=17, long_an=False))
    R.append(lauf("Schritt 12,5 / TP 17, prop-tauglich (16:55 ET flat)", schritt=12.5, tp=17, flat=16 * 60 + 55))
    R.append(lauf("Standard 1,5/2, prop-tauglich (16:55 ET flat)", flat=16 * 60 + 55))
    D = pd.DataFrame(R); D.to_csv("nacht/r635_grid_mnq.csv", index=False); print(D.to_string(index=False))
