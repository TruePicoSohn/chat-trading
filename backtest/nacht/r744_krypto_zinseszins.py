# r744: Zinseszins fuer BTC Vormittag und ETH Kapitulation (beschreibend, keine neue Regel).
# Grundlage: Tagesergebnisse aus r742 (% vom Konto, Einstellungen wie in den EAs: BTC 0,5 % Risiko Teil 1, ETH 20 % Positionswert).
# Faktor k = Groesse x k (BTC: Risiko 0,5 % x k, ETH: Positionswert 20 % x k). Zinseszins = Groesse taeglich vom aktuellen Konto.
import pandas as pd, numpy as np
S = pd.read_csv("nacht/r742_tage.csv", index_col=0, parse_dates=True).fillna(0.0)
JAHRE = (S.index[-1] - S.index[0]).days / 365.25
def kz(x, k):
    r = k * x / 100.0
    eq = (1 + r).cumprod(); dd = 1 - eq / eq.cummax()
    mon = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    jahr = (1 + r).groupby(r.index.year).prod() - 1
    lin = 100 * r.sum() / JAHRE
    return dict(Endfaktor=round(eq.iloc[-1], 2), je_Jahr_ZZ=round(100 * (eq.iloc[-1] ** (1 / JAHRE) - 1), 1), je_Jahr_ohne=round(lin, 1),
                Rueckgang=round(100 * dd.max(), 1), schl_Monat=round(100 * mon.min(), 1), schl_Tag=round(100 * r.min(), 1),
                Jahre=" | ".join(f"{j}: {100*v:+.0f}" for j, v in jahr.items()))
zeilen = []
for nm, x in [("BTC Vormittag", S["BTC Vormittag"]), ("ETH Kapitulation", S["ETH Kapitulation"]),
              ("BTC + ETH", S["BTC Vormittag"] + S["ETH Kapitulation"])]:
    for k in [1, 2, 3, 4]:
        zeilen.append(dict(Bot=nm, Faktor=f"x{k}", **kz(x, k)))
for k in [1, 2, 3]:
    x = S["Nasdaq V2"] + S["Gold"] + k * (S["BTC Vormittag"] + S["ETH Kapitulation"])
    zeilen.append(dict(Bot="alle 4 (Krypto x k)", Faktor=f"x{k}", **kz(x, 1)))
T = pd.DataFrame(zeilen)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
print(f"Zeitraum {S.index[0].date()}..{S.index[-1].date()} ({JAHRE:.1f} Jahre). Endfaktor = Konto am Ende / Start, mit Zinseszins.\n")
print(T.to_string(index=False))
print("\nGroesse je Faktor: BTC Risiko Teil 1 = 0,5 % x k (Teil 2 gleiche Lots, ohne Stop); ETH Positionswert = 20 % x k vom Konto.")
