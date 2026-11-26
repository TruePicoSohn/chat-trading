# r629: Kapitulations-Kauf (r627 H4, Regel unveraendert) auf 2017-08..2020-12. Vorab: nacht/r629_vorab.json (Commit 3b50129, vor dem Lauf).
# Daten: Binance BTCUSDT 1-Min 2017-08..2026-10 (2017-08..2018-12 neu von data.binance.vision, im Datenrepo TruePicoSohn/BTC).
# Selbsttest: derselbe Code muss auf 2021-2026 die r627-H4-Trades treffen.
import io, glob, zipfile, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
b = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r615_btc_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0], b)
teile = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    with zipfile.ZipFile(f) as zf: teile.append(pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]))
K = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna()
t = K[0].astype("int64").to_numpy(); t = np.where(t > 10**14, t // 1_000_000, t // 1000)
K = pd.DataFrame({"t": t, "o": K[1].values, "h": K[2].values, "l": K[3].values, "c": K[4].values}).drop_duplicates("t").sort_values("t")
t = K.t.to_numpy(); D = b["arrays"](t, K.o.values, K.h.values, K.l.values, K.c.values); b["setze"](D)
O, C, TAG, JA = D["O"], D["C"], D["TAG"], D["JA"]
luecken = np.diff(t)[np.diff(t) != 60]
print(f"BTC 1-Min: {len(t):,} Minuten, {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}; Luecken {len(luecken)} (Summe {luecken.sum() / 3600:.0f} h, groesste {luecken.max() / 3600:.1f} h)")

lc = np.log(C); lr = np.r_[np.nan, np.diff(lc)]; lr[np.r_[False, np.diff(t) != 60]] = np.nan
sig = pd.Series(lr).rolling(43200, min_periods=30000).std().shift(1).to_numpy()
z = np.full(len(t), np.nan); ok = (t[60:] - t[:-60]) == 3600; z[60:][ok] = (lc[60:][ok] - lc[:-60][ok]) / (np.sqrt(60) * sig[60:][ok])

def lauf(maske, d, halten=60, stop=None):
    out = []; frei = -1
    for i in np.flatnonzero(maske):
        if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(t, t[je] + 60 * halten))
        if jx >= len(t) or t[jx] != t[je] + 60 * halten: continue
        if stop: p = b["ausstieg"](je, O[je], d, O[je] * (1 - d * stop / 100), np.nan, jx)[0]
        else: p = d * (O[jx] - O[je])
        out.append(dict(tag=int(TAG[je]), jahr=int(JA[je]), ts=int(t[je]), e=O[je], brutto=p / O[je] * 1e4)); frei = jx
    return pd.DataFrame(out)

def kennz(X, kost, von, bis):
    X = X[(X.ts >= pd.Timestamp(von).timestamp()) & (X.ts < pd.Timestamp(bis).timestamp())]; n = X.brutto.values - kost
    if len(X) == 0: return dict(N=0, PF=np.nan)
    tage = np.arange((pd.Timestamp(von) - pd.Timestamp("2000-01-01")).days, (pd.Timestamp(bis) - pd.Timestamp("2000-01-01")).days)
    y = pd.Series(n).groupby(X.tag.values).sum().reindex(tage, fill_value=0.0)
    return dict(N=len(X), PF=round(n[n > 0].sum() / -n[n < 0].sum(), 2), brutto_Bp=round(X.brutto.mean(), 1), netto_Bp=round(n.mean(), 1), Treffer=round(100 * (n > 0).mean()),
                Sharpe=round(y.mean() / y.std() * np.sqrt(365), 2), maxDD_Bp=round((y.cumsum() - y.cumsum().cummax()).min()))

pd.set_option("display.width", 250)
# Selbsttest gegen r627
alt = pd.read_csv("nacht/r627_trades_H4.csv"); neu = lauf((JA >= 2021) & (JA <= 2026) & (z <= -4), 1)
gleich = len(alt) == len(neu) and np.allclose(alt.brutto.values, neu.brutto.values)
print(f"SELBSTTEST 2021-26: r627 {len(alt)} Trades, r629-Code {len(neu)} Trades -> {'IDENTISCH' if gleich else 'ABWEICHUNG'}")
if not gleich:
    print(f"  gemeinsame Einstiegszeiten: {len(set(np.round(alt.e.values, 2)) & set(np.round(neu.e.values, 2)))}; PF r629 2 Bp: {kennz(neu, 2, '2021-01-01', '2024-01-01')['PF']} / {kennz(neu, 2, '2024-01-01', '2026-11-01')['PF']}")

im = (t < pd.Timestamp("2021-01-01").timestamp())
X = lauf(im & (z <= -4), 1)
X.to_csv("nacht/r629_trades_2017_2020.csv", index=False)
ZR = (("2017-08..2018-12 (NIE gesehen)", "2017-08-01", "2019-01-01"), ("2019-2020 (in r241 gesehen)", "2019-01-01", "2021-01-01"), ("2017-08..2020-12 gesamt", "2017-08-01", "2021-01-01"))
print("\nKapitulations-Kauf z <= -4, 60 Min:")
for nm, v, bi in ZR:
    print(f"  {nm:<32} " + " | ".join(f"{k} Bp: " + str(kennz(X, k, v, bi)) for k in (2.0, 4.0)))
print("  10 Bp: " + " | ".join(f"{nm.split()[0]} PF {kennz(X, 10.0, v, bi)['PF']}" for nm, v, bi in ZR))
jahre = {j: kennz(X, 2.0, f"{j}-01-01", f"{j + 1}-01-01") for j in range(2017, 2021)}
for j, v in jahre.items(): print(f"  {j}: {v}")
plus = sum(1 for v in jahre.values() if v["N"] and v["netto_Bp"] > 0)
g2, g4, s2 = kennz(X, 2.0, "2017-08-01", "2021-01-01"), kennz(X, 4.0, "2017-08-01", "2021-01-01"), kennz(X, 2.0, "2017-08-01", "2019-01-01")
best = g2["PF"] >= 1.15 and g4["PF"] > 1.0 and plus >= 3 and g2["N"] >= 100; streng = best and s2["PF"] >= 1.15
print(f"\nURTEIL: {'BESTANDEN' if best else 'NICHT BESTANDEN'} (PF 2 Bp {g2['PF']}, PF 4 Bp {g4['PF']}, Jahre im Plus {plus}/4, N {g2['N']}); streng (2017-18 allein >= 1,15): {'ja' if streng else 'nein'} (PF {s2['PF']})")

print("\nNur Information (2017-08..2020-12, 2 Bp):")
for nm, Y in (("nach Anstieg z>=+4 LONG", lauf(im & (z >= 4), 1)), ("nach Anstieg z>=+4 SHORT", lauf(im & (z >= 4), -1)), ("nach Absturz z<=-4 SHORT", lauf(im & (z <= -4), -1)),
              ("Regel mit Notfall-Stop 3 %", lauf(im & (z <= -4), 1, stop=3.0))):
    k = kennz(Y, 2.0, "2017-08-01", "2021-01-01"); print(f"  {nm:<28} PF {k['PF']}, netto {k['netto_Bp']} Bp, N {k['N']}, Sharpe {k['Sharpe']}")
n = X.brutto - 2.0; tg = n.groupby(X.tag).sum().sort_values(ascending=False); k5 = max(1, int(round(0.05 * len(tg))))
pfo = lambda v: v[v > 0].sum() / -v[v < 0].sum()
print(f"  Klumpen: {len(X)} Trades an {len(tg)} Tagen; ohne beste {k5} Tage PF {pfo(tg.iloc[k5:]):.2f}; schlechtester Trade {n.min():.0f} Bp, bester {n.max():.0f} Bp")
# Gesamtbild 2017-2026 je Jahr (2 Bp)
A = lauf(z <= -4, 1)
print("\nGesamtbild 2017-08..2026-10 je Jahr (2 Bp): " + " | ".join(f"{j}: PF {kennz(A, 2.0, f'{j}-01-01', f'{j + 1}-01-01')['PF']} ({kennz(A, 2.0, f'{j}-01-01', f'{j + 1}-01-01')['N']})" for j in range(2017, 2027)))
