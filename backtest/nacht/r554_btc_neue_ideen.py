# r554: neue BTC-Ideen aus der Netzrecherche (20.11.2026), Binance-Spot-1s 2019-01 .. 2026-10, Stundenraster, ohne Vorgriff
#  A  Uhrzeit-Saisonalitaet (Quantpedia: 21-23 UTC stark, Daten 2015-22 -> 2023-26 = ECHTER Aussertest ihrer Behauptung)
#  B  NYSE offen (10-16 ET) vs. geschlossen (Quantpedia: seit 2021 Rendite v. a. ausserhalb)
#  C  Wochenende (Fr 16 ET -> Mo 10 ET)
#  D  Intraday-Zeitreihen-Momentum (Shen/Urquhart/Wang 2022: erste halbe Stunde -> letzte halbe Stunde)
#  E  MAX/Donchian (Quantpedia: Kauf am 20-Tage-Hoch haelt im Aussertest)
#  F  Trend mit Volatilitaets-Steuerung
import sys; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from btc_lib import kerzen, backtest, kennzahlen, KOSTEN
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 60)
K = kerzen("1h"); r = K.c.pct_change().fillna(0)
zeilen = []
def lauf(name, p, kost=("V3", "BM4", "BT12")):
    for k in kost:
        zeilen.append(kennzahlen(backtest(p, K, KOSTEN[k]), p, f"{name} [{k}]"))
# ---------- A
print("A: mittlere Stundenrendite (Bp) je UTC-Stunde, 2019-22 | 2023-26, t-Wert")
h = r.index.hour; früh = r.index.year <= 2022
tab = pd.DataFrame({"19-22": r[früh].groupby(h[früh]).mean() * 1e4, "t19-22": r[früh].groupby(h[früh]).apply(lambda x: x.mean() / x.std() * np.sqrt(len(x))),
                    "23-26": r[~früh].groupby(h[~früh]).mean() * 1e4, "t23-26": r[~früh].groupby(h[~früh]).apply(lambda x: x.mean() / x.std() * np.sqrt(len(x)))}).round(2)
print(tab.T.to_string())
for a, b in [(21, 23), (22, 24), (21, 24), (20, 23)]:
    p = pd.Series(((h >= a) & (h < b)).astype(float), index=K.index); lauf(f"A long {a}-{b} UTC", p)
# nur Tage mit hoher Vola (Vortag-Schwankung > Median der letzten 90 Tage) - Quantpedia-Variante
tv = r.groupby(r.index.floor("D")).std(); hoch = (tv > tv.rolling(90).median()).shift(1)   # Vortag
hv = hoch.reindex(K.index.floor("D")).fillna(False).to_numpy()
p = pd.Series(((h >= 21) & (h < 23) & hv).astype(float), index=K.index); lauf("A long 21-23 UTC nur Hoch-Vola-Tage", p)
# ---------- B / C
et = K.index.tz_localize("UTC").tz_convert("America/New_York"); wt = et.weekday; eh = et.hour
offen = (wt < 5) & (eh >= 10) & (eh < 16)
print("\nB: Summe Log-Rendite je Jahr (%): NYSE offen 10-16 ET | geschlossen | davon Wochenende")
lr = np.log1p(r)
wend = ((wt == 4) & (eh >= 16)) | (wt == 5) | (wt == 6) | ((wt == 0) & (eh < 10))
print(pd.DataFrame({"offen": lr[offen].groupby(r.index.year[offen]).sum() * 100, "geschlossen": lr[~offen].groupby(r.index.year[~offen]).sum() * 100,
                    "Wochenende": lr[wend].groupby(r.index.year[wend]).sum() * 100}).round(1).T.to_string())
lauf("B long nur NYSE geschlossen", pd.Series((~offen).astype(float), index=K.index))
lauf("B long nur NYSE offen", pd.Series(offen.astype(float), index=K.index))
lauf("C long nur Wochenende", pd.Series(wend.astype(float), index=K.index))
lauf("Kaufen+Halten", pd.Series(1.0, index=K.index), ("BT12",))
# ---------- D (30-Minuten-Raster)
K30 = kerzen("30min"); r30 = K30.c.pct_change()
print("\nD: Intraday-Momentum (30-Min-Raster). Signal-Fenster -> Handelsfenster; Brutto-Bp je Trade, Treffer, t-Wert, je Jahr")
tag = K30.index.floor("D"); hm = K30.index.hour * 60 + K30.index.minute
def fenster_rendite(K30, von, bis):     # Rendite vom Schluss der Kerze vor 'von' bis Schluss der Kerze vor 'bis' (Minuten UTC, gleicher Tag)
    c = K30.c; s = c[hm == von - 30] if von > 0 else c[hm == 0].shift(0)
    return None
d = pd.DataFrame({"c": K30.c, "o": K30.o, "hm": hm, "tag": tag})
def rendite(von, bis):
    """Rendite von Minute 'von' bis Minute 'bis' (UTC, gleicher Tag), Kurs = Eroeffnung der Kerze bei 'von' bzw. 'bis' (bis=1440 -> Schluss 23:30-Kerze)."""
    a = d[d.hm == von].set_index("tag").o
    b = d[d.hm == bis].set_index("tag").o if bis < 1440 else d[d.hm == 1410].set_index("tag").c
    return (b / a - 1).dropna()
for name, sig, han in [("00:00-00:30 -> 23:30-24:00", (0, 30), (1410, 1440)), ("00:00-23:30 -> 23:30-24:00", (0, 1410), (1410, 1440)),
                       ("13:30-14:00 -> 19:30-20:00 (US)", (810, 840), (1170, 1200)), ("13:30-19:30 -> 19:30-20:00 (US)", (810, 1170), (1170, 1200)),
                       ("00:00-12:00 -> 12:00-24:00", (0, 720), (720, 1440)), ("00:00-01:00 -> 23:00-24:00", (0, 60), (1380, 1440))]:
    s = rendite(*sig); t = rendite(*han); j = s.index.intersection(t.index); s, t = np.sign(s[j]), t[j]
    g = s * t
    jr = g.groupby(g.index.year).mean() * 1e4
    print(f"  {name:36s} Brutto {1e4*g.mean():+6.2f} Bp  Treffer {100*(g>0).mean():.0f}%  t {g.mean()/g.std()*np.sqrt(len(g)):+5.2f}  n {len(g)}  je Jahr: " + " ".join(f"{v:+.1f}" for v in jr.values))
# ---------- E Donchian / MAX (Tagesentscheid um 00:00 UTC)
D1 = kerzen("1D")
def tages_pos(pos_tag):      # Tagesposition (berechnet mit Schluss Tag t) -> gilt ab Tag t+1 00:00 fuer 24 Stunden
    return pos_tag.shift(1).reindex(K.index.floor("D")).fillna(0).set_axis(K.index)
for n_ein, n_aus in [(20, 10), (10, 5), (55, 20), (20, 20)]:
    hi = D1.c.rolling(n_ein).max(); lo = D1.c.rolling(n_aus).min(); lo_e = D1.c.rolling(n_ein).min(); hi_a = D1.c.rolling(n_aus).max()
    pl, ps = np.zeros(len(D1)), np.zeros(len(D1)); c = D1.c.to_numpy()
    for i in range(1, len(D1)):
        pl[i] = 1 if c[i] >= hi.iloc[i] else (0 if c[i] <= lo.iloc[i] else pl[i - 1])
        ps[i] = -1 if c[i] <= lo_e.iloc[i] else (0 if c[i] >= hi_a.iloc[i] else ps[i - 1])
    lauf(f"E Donchian {n_ein}/{n_aus} long", tages_pos(pd.Series(pl, index=D1.index)), ("BT12",))
    lauf(f"E Donchian {n_ein}/{n_aus} long+short", tages_pos(pd.Series(pl + ps, index=D1.index)), ("BT12",))
# ---------- F Trend + Vola-Steuerung
rv = D1.c.pct_change().rolling(30).std() * np.sqrt(365)
for sma in (20, 50, 100):
    t = np.sign(D1.c / D1.c.rolling(sma).mean() - 1)
    lauf(f"F SMA{sma} long", tages_pos((t > 0).astype(float)), ("BT12",))
    lauf(f"F SMA{sma} long+short", tages_pos(t.fillna(0)), ("BT12",))
    w = (0.5 / rv).clip(upper=2.0)
    lauf(f"F SMA{sma} long Vola-Ziel 50%", tages_pos(((t > 0) * w).fillna(0)), ("BT12",))
    lauf(f"F SMA{sma} L/S Vola-Ziel 50%", tages_pos((t * w).fillna(0)), ("BT12",))
print()
print(pd.DataFrame(zeilen).to_string(index=False))
