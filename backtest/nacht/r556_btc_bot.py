# r556: BTC-Bot = Kombination der Bausteine, die r554/r555 bestanden haben (keine weitere Auswahl):
#  T  Tages-Trend NUR LONG als Ensemble ALLER getesteten Regeln (SMA20/50/100, Donchian 10/5, 20/10, 20/20, 55/20, Ichimoku) -> Anteil long = Mittel,
#     Volatilitaets-Ziel 50 %/Jahr (max. 2x)
#  W  CME-Wochenend-Mitgehen (So 18:00 NY in Richtung Fr17->So18, Stop Freitagskurs, Ziel 2R, max 5 Tage), Groesse 1x
#  U  Long 21-23 UTC (Quantpedia, Aussertest 2023-26 bestanden), Groesse 1x
# Kosten: V3 = Vantage-Perpetual-CFD (3 Bp Rundturn) / BT12 = Binance-Futures Taker+Schlupf; Funding echt (Binance).
# Ausgabe: Kennzahlen je Baustein und kombiniert, Monatsrenditen, 500-EUR-Konto mit Hebel 1/2/3/5, Monate mit Auszahlung.
import sys; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from btc_lib import kerzen, backtest, kennzahlen, KOSTEN, halte, funding_stunde
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
K = kerzen("1h"); D = kerzen("1D")
tp = lambda p: p.shift(1).reindex(K.index.floor("D")).fillna(0).set_axis(K.index)
# ---- T
c = D.c; sig = []
for n in (20, 50, 100): sig.append((c > c.rolling(n).mean()).astype(float))
for ne, na in [(10, 5), (20, 10), (20, 20), (55, 20)]:
    hi, lo = c.rolling(ne).max(), c.rolling(na).min(); p = np.zeros(len(c)); cv = c.to_numpy()
    for i in range(1, len(c)): p[i] = 1 if cv[i] >= hi.iloc[i] else (0 if cv[i] <= lo.iloc[i] else p[i - 1])
    sig.append(pd.Series(p, index=c.index))
ten = (D.h.rolling(9).max() + D.l.rolling(9).min()) / 2; kij = (D.h.rolling(26).max() + D.l.rolling(26).min()) / 2
sa = ((ten + kij) / 2).shift(26); sb = ((D.h.rolling(52).max() + D.l.rolling(52).min()) / 2).shift(26)
sig.append(((c > np.maximum(sa, sb)) & (ten > kij)).astype(float))
ens = pd.concat(sig, axis=1).mean(axis=1)
rv = c.pct_change().rolling(30).std() * np.sqrt(365); w = (0.5 / rv).clip(upper=2.0)
pT = tp((ens * w).fillna(0))
# ---- U
h = K.index.hour; pU = halte((h >= 21) & (h < 23), K.index)
# ---- W (auf 1-Min-Kerzen, Rendite je Trade dem Ausstiegstag zugeordnet)
M = kerzen("1min"); t = M.index; o, hh, ll, cc = (M[x].to_numpy() for x in "ohlc")
ny = t.tz_localize("UTC").tz_convert("America/New_York")
fr = np.where((ny.day_of_week == 4) & (ny.hour == 17) & (ny.minute == 0))[0]; so = np.where((ny.day_of_week == 6) & (ny.hour == 18) & (ny.minute == 0))[0]
fstd = funding_stunde(K.index)
def wochenende(kosten, ziel=2):
    rows = []
    for i in fr:
        j = so[(so > i) & (so < i + 3 * 1440)]
        if not len(j): continue
        e_i = j[0]; e = o[e_i]; s = np.sign(e - o[i]); st = o[i]; R = abs(e - st)
        if R <= 0: continue
        zi = e + s * ziel * R; ende = min(e_i + 5 * 1440, len(o) - 1); aus, ja = cc[ende], ende
        for k in range(e_i, ende + 1):
            if (s > 0 and ll[k] <= st) or (s < 0 and hh[k] >= st): aus, ja = st, k; break
            if (s > 0 and hh[k] >= zi) or (s < 0 and ll[k] <= zi): aus, ja = zi, k; break
        fz = fstd[(fstd.index > t[e_i]) & (fstd.index <= t[ja])].sum()
        rows.append((t[ja].floor("D"), s * (aus / e - 1) - kosten - s * fz))
    x = pd.DataFrame(rows, columns=["tag", "r"]).groupby("tag").r.sum()
    return x
tage = pd.date_range(K.index[0].floor("D"), K.index[-1].floor("D"), freq="D")
def tagesreihe(ret_h): return ret_h.groupby(ret_h.index.floor("D")).apply(lambda x: (1 + x).prod() - 1).reindex(tage).fillna(0)
def kz_tag(r, name):
    eq = (1 + r).cumprod(); j = len(r) / 365.25; cagr = eq.iloc[-1] ** (1 / j) - 1; dd = (eq / eq.cummax() - 1).min()
    mo = (1 + r).groupby(r.index.to_period("M")).prod() - 1; jr = (1 + r).groupby(r.index.year).prod() - 1
    return {"name": name, "CAGR%": round(100 * cagr, 1), "MaxDD%": round(100 * dd, 1), "Sharpe": round(r.mean() / r.std() * np.sqrt(365), 2),
            "Monate+%": round(100 * (mo > 0).mean()), "Monat Median%": round(100 * mo.median(), 1), "schlechtester Monat%": round(100 * mo.min(), 1),
            "Jahre%": " ".join(f"{100*v:+.0f}" for v in jr.values)}
erg = {}; zeilen = []
for k in ("V3", "BT12"):
    rT = tagesreihe(backtest(pT, K, KOSTEN[k])); rU = tagesreihe(backtest(pU, K, KOSTEN[k])); rW = wochenende(KOSTEN[k]).reindex(tage).fillna(0)
    for name, r in [("T Trend-Ensemble long, Vola-Ziel", rT), ("U 21-23 UTC long", rU), ("W Wochenend-Mitgehen 2R", rW),
                    ("BOT = T + W + U", rT + rW + rU), ("BOT ohne U (T + W)", rT + rW)]:
        zeilen.append(kz_tag(r, f"{name} [{k}]")); erg[(name, k)] = r
    print(f"Korrelation Tagesrenditen [{k}]:", pd.DataFrame({"T": rT, "W": rW, "U": rU}).corr().round(2).to_dict())
bh = tagesreihe(backtest(pd.Series(1.0, index=K.index), K, KOSTEN["BT12"])); zeilen.append(kz_tag(bh, "Kaufen+Halten Perp"))
print(pd.DataFrame(zeilen).to_string(index=False))
# ---- 500-EUR-Konto: jeden Monat mit 500 starten, Gewinn auszahlen (Verlust = nachschiessen), Hebel L (= alle Positionen x L)
print("\n500-EUR-Konto, jeden Monat Neustart mit 500 EUR: Auszahlung je Monat = Gewinn (Verlust = Nachschuss). Hebel L multipliziert alle Positionen.")
for (name, k) in [("BOT = T + W + U", "V3"), ("BOT ohne U (T + W)", "BT12"), ("BOT = T + W + U", "BT12")]:
    r = erg[(name, k)]
    for L in (1, 2, 3, 5, 10):
        mo = r.groupby(r.index.to_period("M")).apply(lambda x: (1 + L * x).clip(lower=0).prod() - 1)   # Konto kann nicht unter 0
        e = 500 * mo
        pleite = (mo <= -0.999).sum()
        print(f"  {name} [{k}] Hebel {L:2d}: Monat Mittel {e.mean():+7.0f} EUR | Median {e.median():+6.0f} | Monate mit Auszahlung {100*(e>0).mean():.0f}% | "
              f"Monate >= 2000 EUR: {(e >= 2000).sum()}/{len(e)} | schlechtester {e.min():+5.0f} | Totalverlust-Monate {pleite}")
# ---- Zinseszins: 500 EUR einmal einzahlen, nichts auszahlen -> wann waere 2.000 EUR/Monat (Mittel) erreichbar?
print("\nZinseszins ab 500 EUR (ohne Auszahlung), Hebel L:")
for (name, k) in [("BOT = T + W + U", "V3"), ("BOT ohne U (T + W)", "BT12")]:
    r = erg[(name, k)]
    for L in (1, 2, 3):
        eq = 500 * (1 + L * r).clip(lower=0).cumprod(); dd = (eq / eq.cummax() - 1).min()
        print(f"  {name} [{k}] Hebel {L}: Ende {eq.iloc[-1]:,.0f} EUR nach {len(r)/365.25:.1f} Jahren | MaxDD {100*dd:.0f}% | Konto je Jahresende: " +
              " ".join(f"{v:,.0f}" for v in eq.groupby(eq.index.year).last().values))
