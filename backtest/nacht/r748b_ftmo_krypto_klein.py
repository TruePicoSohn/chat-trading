# r748b: Nachbesserung r748. Problem: ETH mit 50 % Positionswert kann an einem Tag -8.000 $ verlieren (> 5.000 Tagesgrenze) und BTC Teil 2 hat keinen Stop.
# -> kleinere Krypto-Groessen; "offenes Risiko" fuer die strenge Rechnung aus dem schlimmsten echten Teil-2-Verlust (BTC) bzw. -16 % (ETH).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; src = open("nacht/r748_ftmo_alle_bots.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("VAR = {")], g)
KAL, tage, G2, ftmo_p, S, pos, T0 = g["KAL"], g["tage"], g["G2"], g["ftmo_p"], g["S"], g["pos"], g["T0"]
# schlimmster BTC-Tag in Einheiten von R_btc (Teil 1 + Teil 2 zusammen), aus r742: Tages-% / 0,5
wb = -(S["BTC Vormittag"] / 0.5).min(); we = -(S["ETH Kapitulation"] / 20).min()
print(f"schlimmster BTC-Tag = {wb:.2f} x R_btc | schlimmster ETH-Tag = {100*we:.1f} % vom Positionswert")
def krypto_tage(R_btc, N_eth):
    out = [[] for _ in KAL]
    for p, b, e in zip(pos, S["BTC Vormittag"].values, S["ETH Kapitulation"].values):
        if b != 0 and R_btc > 0: out[p].append((b / 0.5 * R_btc, wb * R_btc))
        if e != 0 and N_eth > 0: out[p].append((e / 100 * 100000 * N_eth / 20, 0.16 * N_eth / 100 * 100000))
    return out
def var(R, R_btc, N_eth): return [x + y for x, y in zip(tage(R, G2), krypto_tage(R_btc, N_eth))]
VAR = {"A Nasdaq + Gold (R 1.250)": var(1250, 0, 0),
       "B + BTC klein (625)": var(1250, 625, 0),
       "C + BTC klein (625) + ETH 10 %": var(1250, 625, 10),
       "D + BTC (1.000)": var(1250, 1000, 0),
       "E R 1.000 + BTC 1.000 + ETH 10 %": var(1000, 1000, 10)}
rng = np.random.default_rng(7482); tn = 504; starts = [rng.integers(0, len(KAL) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
rows = []
for nm, tg in VAR.items():
    for pess in (True, False):
        A = np.array([(s["netto"], s["platzt_funded"], s["ausz"], s["gekauft"]) for s in (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, pess, 10000) for st_ in starts)])
        ist = ftmo_p(tg, list(KAL), pess, 10000); monate_ist = (KAL[-1] - KAL[0]) / 30.44
        rows.append(dict(Variante=nm, Rechnung="streng" if pess else "mild", Median_Monat=np.median(A[:, 0]) / 24, P5_Monat=np.quantile(A[:, 0], .05) / 24,
                         P95_Monat=np.quantile(A[:, 0], .95) / 24, Konto_geplatzt=100 * np.mean(A[:, 1] > 0), Challenges=np.median(A[:, 3]), Verlust=100 * np.mean(A[:, 0] < 0),
                         Ist_Monat=ist["netto"] / monate_ist, Ist_Challenges=ist["gekauft"]))
pd.set_option("display.width", 250); R_ = pd.DataFrame(rows); print(R_.round(0).to_string(index=False))
print()
for nm, tg in VAR.items():
    y = pd.Series([sum(u for u, _ in d) for d in tg], index=T0 + pd.to_timedelta(KAL, unit="D")); mon = y.groupby(y.index.to_period("M")).sum(); eq = y.cumsum()
    print(f"{nm}: Monat Schnitt {mon.mean():,.0f} $ | Median {mon.median():,.0f} $ | bester {mon.max():,.0f} $ | schlechtester {mon.min():,.0f} $ | "
          f"Rueckgang {(eq.cummax()-eq).max():,.0f} $ | schlechtester Tag {y.min():,.0f} $")
R_.to_csv("nacht/r748b_ftmo.csv", index=False)
