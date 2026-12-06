# r838: Prognose 4 Jahre FTMO Swing 100K, falls der Markt so laeuft wie 2025-2026 (Vergleich: wie 2021-2026).
# Grundlage: Tagesergebnisse der 4 Bots je 100K mit FTMO-Kosten + offene Nacht-Verluste (r836_tage.parquet).
# Monats-Bootstrap (ganze Kalendermonate ziehen, 48 je Pfad, 2.000 Pfade). Puffer 10.000 $, Auszahlung alle 14 Tage ab 2.000 $ darueber.
# Scaling-Plan (FTMO, 2-Step): alle 4 Monate +25.000 $ Kontogroesse und 90 % Anteil, wenn >= 10 % Gewinn in den 4 Monaten, >= 2 Auszahlungen, Konto im Plus.
# Aufruf: cd backtest/nacht && python3 r838_prognose.py
import numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = pd.read_parquet("r836_tage.parquet"); GEB, PUF = 540.0, 10000.0
def konto(y, cr, tage_mon, scaling):
    """Ein Pfad: y/cr je Tag (je 100K), tage_mon = Monatsnummer je Tag. Gibt Auszahlungen (Monat, Betrag), Gebuehren, Verluste, Endgroesse."""
    S, ph, cum, ht, split, erste, geb, verl = 100000.0, 1, 0.0, 0, 0.80, False, GEB, 0
    az, letzte, sperre, fen_g, fen_az, fen_start = [], -1, 0, 0.0, 0, 0
    for j in range(len(y)):
        if j < sperre: continue
        f = S / 100000.0; v = y[j] * f; cum += v; ht += v != 0
        if v + cr[j] * f <= -0.05 * S or cum <= -0.10 * S:                       # Tagesgrenze inkl. offener Verluste / Gesamtgrenze
            verl += 1; geb += GEB; S, ph, cum, ht, split, erste = 100000.0, 1, 0.0, 0, 0.80, False; sperre = j + 1; continue
        if ph == 1 and cum >= 0.10 * S and ht >= 4: ph, cum, ht, sperre = 2, 0.0, 0, j + 2; continue
        if ph == 2 and cum >= 0.05 * S and ht >= 4: ph, cum, ht, sperre, letzte, fen_start, fen_g, fen_az = 3, 0.0, 0, j + 4, j + 3, j + 3, 0.0, 0; continue
        if ph != 3: continue
        fen_g += v
        if cum >= PUF + 2000 and j - letzte >= 10:                               # 14 Kalendertage ~ 10 Handelstage
            b = split * (cum - PUF) + (0.0 if erste else GEB); az.append((tage_mon[j], b)); erste = True; cum = PUF; letzte = j; fen_az += 1
        if scaling and j - fen_start >= 84:                                       # 4 Monate ~ 84 Handelstage
            if fen_g >= 0.10 * S and fen_az >= 2 and cum > 0 and S < 2e6: S += 25000.0; split = 0.90
            fen_start, fen_g, fen_az = j, 0.0, 0
    return az, geb, verl, S
def lauf(von, bis, scaling, n=2000, monate=48, seed=838):
    x = T[(T.index >= von) & (T.index <= bis)]; M = [g for _, g in x.groupby(x.index.to_period("M"))]
    rng = np.random.default_rng(seed); E = []
    for _ in range(n):
        pick = rng.integers(0, len(M), monate); y = np.concatenate([M[i].y.values for i in pick]); cr = np.concatenate([M[i].carry.values for i in pick])
        mon = np.concatenate([np.full(len(M[i]), k) for k, i in enumerate(pick)])
        az, geb, verl, S = konto(y, cr, mon, scaling); a = np.array([b for _, b in az]); am = np.array([m for m, _ in az])
        E.append(dict(summe=a.sum(), n=len(a), netto=a.sum() - geb, verl=verl, S=S, erste=am.min() + 1 if len(am) else np.nan,
                      **{f"j{k + 1}": a[(am >= 12 * k) & (am < 12 * (k + 1))].sum() for k in range(4)}))
    return pd.DataFrame(E), len(M), x.y.groupby(x.index.to_period("M")).sum().mean()
qt = lambda s: f"{s.median():>9,.0f} (10 %: {s.quantile(0.1):,.0f} | 90 %: {s.quantile(0.9):,.0f})"
q("r838 - Prognose FTMO Swing 100K, 4 Jahre, 4 Bots mit FTMO-Kosten, Puffer 10.000 $, 2.000 Pfade (Monats-Bootstrap)")
for nm, von, bis in (("STARK wie 2025-2026", "2025-01-01", "2026-12-31"), ("NORMAL wie 2021-2026", "2021-01-01", "2026-12-31")):
    for sc in (False, True):
        E, nM, mm = lauf(von, bis, sc)
        q(f"\n{nm} ({nM} Monate, im Schnitt {mm:+,.0f} $/Monat je 100K) | Scaling-Plan {'JA' if sc else 'nein'}:")
        q(f"  Auszahlungen in 4 Jahren: Anzahl {E.n.median():.0f} | Summe {qt(E.summe)} $ | netto nach Gebuehren {E.netto.median():,.0f} $")
        q(f"  je Jahr (Median): J1 {E.j1.median():,.0f} | J2 {E.j2.median():,.0f} | J3 {E.j3.median():,.0f} | J4 {E.j4.median():,.0f} $ | im Schnitt {E.summe.median() / 48:,.0f} $/Monat")
        q(f"  erste Auszahlung im Monat {E.erste.median():.0f} (10 %: {E.erste.quantile(0.1):.0f} | 90 %: {E.erste.quantile(0.9):.0f}) | Konto verloren: {(E.verl > 0).mean():.0%} der Pfade (Schnitt {E.verl.mean():.2f}x)"
          + (f" | Kontogroesse am Ende Median {E.S.median():,.0f} $" if sc else ""))
open("r838_log.txt", "w").write("\n".join(LOG) + "\n")
