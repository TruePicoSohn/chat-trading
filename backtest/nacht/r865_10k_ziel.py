# r865 (Rechnung, keine Auswahl): Welche FTMO-Kontogroesse braucht der aktuelle Gesamtplan fuer 10.000 $ Auszahlung im Monat?
# Plan wie r858 "alle Bots" (Nasdaq-EA + ORB + Gold + BTC inkl. Long20/TREND + USDJPY), Long20 jetzt mit Nacht-Swap (r864: 0,038 R je Long).
# Konten mit gleicher Strategie = ein Konto mit Summen-Kapital (FTMO-Grenze 400K vor Scaling). Monats-Bootstrap wie r838, Scaling +25 % der Startgroesse je 4 Monate bis 2 Mio.
# Aufruf: cd backtest/nacht && python3 r865_10k_ziel.py
import numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
T = pd.read_parquet("r836_tage.parquet"); dt = T.index
orb = pd.read_parquet("r842c_gewinner_R.parquet")["L5_th0.1_st0.1_tg10.0"].reindex(dt).fillna(0) * 250
b = pd.read_parquet("r855_R.parquet"); d20 = (b["T1|L20"].fillna(b["T1|Basis"]) - b["T1|Basis"]).fillna(0)
l20 = (d20 - 0.038 * (d20 != 0)).reindex(dt).fillna(0) * 625                                   # Swap je Long, der ueber 17:00 NY laeuft
tr = pd.read_parquet("r856_serien.parquet")["T1"].dropna(); trend = pd.Series(0.0, index=dt)
for d, v in tr.items(): i = dt.searchsorted(d); trend.iloc[min(i, len(dt) - 1)] += v * 20000
Y = (T.y + orb + l20 + trend).rename("y"); C = T.carry
def konto(y, cr, mon, S0, scaling, puf_pct=0.10):
    geb0 = 540.0 * S0 / 1e5; PUF = puf_pct * S0
    S, ph, cum, ht, split, erste, geb, verl = S0, 1, 0.0, 0, 0.80, False, geb0, 0
    az, letzte, sperre, fen_g, fen_az, fen_start = [], -1, 0, 0.0, 0, 0
    for j in range(len(y)):
        if j < sperre: continue
        f = S / 1e5; v = y[j] * f; cum += v; ht += v != 0
        if v + cr[j] * f <= -0.05 * S or cum <= -0.10 * S:
            verl += 1; geb += geb0; S, ph, cum, ht, split, erste = S0, 1, 0.0, 0, 0.80, False; sperre = j + 1; continue
        if ph == 1 and cum >= 0.10 * S and ht >= 4: ph, cum, ht, sperre = 2, 0.0, 0, j + 2; continue
        if ph == 2 and cum >= 0.05 * S and ht >= 4: ph, cum, ht, sperre, letzte, fen_start, fen_g, fen_az = 3, 0.0, 0, j + 4, j + 3, j + 3, 0.0, 0; continue
        if ph != 3: continue
        fen_g += v
        if cum >= PUF + 0.02 * S0 and j - letzte >= 10:
            az.append((mon[j], split * (cum - PUF) + (0.0 if erste else geb0))); erste = True; cum = PUF; letzte = j; fen_az += 1
        if scaling and j - fen_start >= 84:
            if fen_g >= 0.10 * S and fen_az >= 2 and cum > 0 and S < 2e6: S = min(S + 0.25 * S0, 2e6); split = 0.90
            fen_start, fen_g, fen_az = j, 0.0, 0
    return az, geb, verl, S
def lauf(von, bis, S0, scaling, risiko=1.0, n=1500, monate=48, seed=865):
    x = (Y * risiko)[(dt >= von) & (dt <= bis)]; c = (C * risiko)[(dt >= von) & (dt <= bis)]
    M = [(g.values, c[g.index].values) for _, g in x.groupby(x.index.to_period("M"))]
    rng = np.random.default_rng(seed); E = []
    for _ in range(n):
        pick = rng.integers(0, len(M), monate); y = np.concatenate([M[i][0] for i in pick]); cr = np.concatenate([M[i][1] for i in pick])
        mon = np.concatenate([np.full(len(M[i][0]), k) for k, i in enumerate(pick)])
        az, geb, verl, S = konto(y, cr, mon, S0, scaling); a = np.array([v for _, v in az]); am = np.array([m for m, _ in az])
        jm = [a[(am >= 12 * k) & (am < 12 * (k + 1))].sum() / 12 for k in range(4)]
        E.append(dict(netto=a.sum() - geb, verl=verl, S=S, j1=jm[0], j2=jm[1], j3=jm[2], j4=jm[3],
                      m10k=next((k + 1 for k in range(monate) if a[(am >= k - 2) & (am <= k)].sum() / 3 >= 10000), np.nan)))
    return pd.DataFrame(E), x.groupby(x.index.to_period("M")).sum().mean()
q("r865 - Wie gross muss das FTMO-Swing-Kapital sein fuer 10.000 $ Auszahlung/Monat? (aktueller Gesamtplan, FTMO-Kosten, Puffer 10 %, 1.500 Pfade x 48 Monate)")
q("  $/Monat = Median der Auszahlungen je Monat im jeweiligen Jahr; 'ab Monat' = erster Monat, in dem der 3-Monats-Schnitt >= 10.000 $ ist (Median)")
for nm, von, bis in (("NORMAL wie 2021-2026", "2021-01-01", "2026-12-31"), ("STARK wie 2025-2026", "2025-01-01", "2026-12-31")):
    q(f"\n{nm}:")
    for S0 in (100000, 200000, 300000, 400000):
        for risiko in ((1.0, 1.5) if S0 in (200000, 400000) else (1.0,)):
            for sc in (False, True):
                E, mm = lauf(von, bis, S0, sc, risiko)
                q(f"  {S0 / 1000:4.0f}K Risiko x{risiko:.1f} Scaling {'ja  ' if sc else 'nein'} | Gewinn {mm * S0 / 1e5:+7,.0f} $/Mon | Auszahlung/Monat J1 {E.j1.median():6,.0f} J2 {E.j2.median():6,.0f} "
                  f"J3 {E.j3.median():6,.0f} J4 {E.j4.median():6,.0f} | 10K ab Monat {E.m10k.median():4.0f} ({E.m10k.notna().mean():4.0%} der Pfade) | Konto verloren {(E.verl > 0).mean():4.0%}"
                  + (f" | Groesse Ende {E.S.median() / 1000:,.0f}K" if sc else ""))
open("r865_log.txt", "w").write("\n".join(LOG) + "\n")
