# r748: FTMO 100K 2-Step (Regeln laut ftmo.com, gelesen 29.11.2026: Ziel 10 % / 5 %, mind. 4 Handelstage, Tagesverlust 5 % vom Mitternachts-Saldo inkl. offener Positionen,
# feste Gesamtgrenze 10 %, Anteil 80 % (90 % erst mit Scaling), erste Auszahlung ab Tag 14, hier alle 14 Tage mit 10.000 $ Puffer, Gebuehr 590 $ mit erster Auszahlung zurueck)
# mit Nasdaq V2 + Gold (Longs bis 02:00) wie r727 (festes Risiko R je Trade) und zusaetzlich BTC US-Vormittag (Teil 1 Risiko R_btc, Teil 2 gleiche Lots) und ETH-Kapitulation (N % Positionswert).
# Krypto-Tage, an denen kein Nasdaq-Handelstag ist (Wochenende/Feiertag), zaehlen zum naechsten Handelstag (vorsichtig fuer die Tagesgrenze).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; src = open("nacht/r727_ftmo_investor.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("rng = np.random.default_rng(727)")], g)
KAL, tage, G2, ftmo_p, F = g["KAL"], g["tage"], g["G2"], g["ftmo_p"], g["m93"]["m88"]["m84"]["F"] if "m88" in g["m93"] else None
S = pd.read_csv("nacht/r742_tage.csv", index_col=0, parse_dates=True).fillna(0.0)
T0 = pd.Timestamp("2000-01-01"); tid = ((S.index - T0).days).values
pos = np.minimum(np.searchsorted(KAL, tid), len(KAL) - 1)
def krypto_tage(R_btc, N_eth):
    out = [[] for _ in KAL]
    for p, b, e in zip(pos, S["BTC Vormittag"].values, S["ETH Kapitulation"].values):
        if b != 0 and R_btc > 0: out[p].append((b / 0.5 * R_btc, 3 * R_btc))                       # Teil 2 ohne Stop: Annahme schlimmstenfalls 3 R_btc offen
        if e != 0 and N_eth > 0: out[p].append((e / 100 * 100000 * N_eth / 20, 0.16 * N_eth / 100 * 100000))
    return out
def var(R, R_btc, N_eth):
    a = tage(R, G2); k = krypto_tage(R_btc, N_eth); return [x + y for x, y in zip(a, k)]
VAR = {"A Nasdaq + Gold (R 1.250) = bisher": var(1250, 0, 0),
       "B + BTC (R_btc 1.250)": var(1250, 1250, 0),
       "C + BTC + ETH 50 % (nur bei kleinem ETH-Spread)": var(1250, 1250, 50),
       "D alles kleiner: R 1.000, BTC 1.000, ETH 40 %": var(1000, 1000, 40)}
rng = np.random.default_rng(748); tn = 504; starts = [rng.integers(0, len(KAL) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
rows = []
for nm, tg in VAR.items():
    for pess in (True, False):
        A = np.array([(s["netto"], s["platzt_funded"], s["ausz"], s["gekauft"]) for s in (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, pess, 10000) for st_ in starts)])
        ist = ftmo_p(tg, list(KAL), pess, 10000); monate_ist = (KAL[-1] - KAL[0]) / 30.44
        rows.append(dict(Variante=nm, Rechnung="streng" if pess else "mild", Median_Monat=np.median(A[:, 0]) / 24, P5_Monat=np.quantile(A[:, 0], .05) / 24,
                         P95_Monat=np.quantile(A[:, 0], .95) / 24, Konto_geplatzt=100 * np.mean(A[:, 1] > 0), Challenges=np.median(A[:, 3]), Verlust=100 * np.mean(A[:, 0] < 0),
                         Ist_Monat=ist["netto"] / monate_ist, Ist_Challenges=ist["gekauft"]))
pd.set_option("display.width", 250); R_ = pd.DataFrame(rows); print(R_.round(0).to_string(index=False))
# Ohne Prop-Regeln: Monatsergebnis in $ auf 100K (fest), bester/schlechtester Monat, Rueckgang
print()
for nm, tg in VAR.items():
    y = pd.Series([sum(u for u, _ in d) for d in tg], index=T0 + pd.to_timedelta(KAL, unit="D")); mon = y.groupby(y.index.to_period("M")).sum(); eq = y.cumsum()
    print(f"{nm}: Monat Schnitt {mon.mean():,.0f} $ | Median {mon.median():,.0f} $ | bester {mon.max():,.0f} $ ({mon.idxmax()}) | schlechtester {mon.min():,.0f} $ | "
          f"groesster Rueckgang {(eq.cummax()-eq).max():,.0f} $ | schlechtester Tag {y.min():,.0f} $")
R_.to_csv("nacht/r748_ftmo.csv", index=False)
