# r555: fruehere BTC-Ueberlebende auf den neuen Daten (Binance-Spot-1s 2019-26) neu pruefen, mit Kosten + echtem Funding
#  1) CME-Wochenend-Luecke MITGEHEN (r299): Richtung = Kurs So 18:00 NY minus Fr 17:00 NY; Einstieg So 18:00 NY, Stop = Freitagskurs, Ziel k*R, max 5 Tage
#  2) Ichimoku 1D (r301): long ueber Wolke + Tenkan>Kijun, short unter Wolke + Tenkan<Kijun, sonst flach
#  3) Wochenende 60-Min-Bewegung > 2 Sigma mitgehen, 60 Min halten (r300)
# Zufallskontrolle: gleiche Einstiegszeiten mit Muenzwurf-Richtung (500x) -> Rang
import sys; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from btc_lib import kerzen, backtest, kennzahlen, KOSTEN, funding_stunde
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
M = kerzen("1min"); t = M.index; o, h, l, c = (M[x].to_numpy() for x in "ohlc")
f_std = funding_stunde(kerzen("1h").index)
def sim(ein_idx, richt, stop, ziel_r, max_min, kosten):
    """Trade-Simulator auf 1-Min-Kerzen. Stop vor Ziel in derselben Minute (konservativ). Rueckgabe: Rendite je Trade (inkl. Kosten + Funding)."""
    out = []
    for i, s, st in zip(ein_idx, richt, stop):
        e = o[i]; R = abs(e - st)
        if R <= 0 or not np.isfinite(R): out.append(np.nan); continue
        zi = e + s * ziel_r * R if ziel_r else None
        ende = min(i + max_min, len(o) - 1); aus = c[ende]; j_aus = ende
        for j in range(i, ende + 1):
            if (s > 0 and l[j] <= st) or (s < 0 and h[j] >= st): aus = st; j_aus = j; break
            if zi is not None and ((s > 0 and h[j] >= zi) or (s < 0 and l[j] <= zi)): aus = zi; j_aus = j; break
        g = s * (aus / e - 1) - kosten
        fz = f_std[(f_std.index > t[i]) & (f_std.index <= t[j_aus])].sum()     # Funding-Zeitpunkte waehrend der Haltezeit
        out.append(g - s * fz)
    return np.array(out)
def bericht(name, ein_idx, richt, stop, ziel, max_min):
    zeit = t[ein_idx]
    for k in ("V3", "BT12"):
        g = sim(ein_idx, richt, stop, ziel, max_min, KOSTEN[k]); ok = np.isfinite(g); g = g[ok]; jj = zeit[ok].year
        pf = g[g > 0].sum() / -g[g < 0].sum()
        jr = pd.Series(g).groupby(jj).agg(lambda x: x[x > 0].sum() / max(1e-9, -x[x < 0].sum()))
        print(f"{name:44s} [{k}] n={len(g)} Bp/Trade {1e4*g.mean():+6.1f} Treffer {100*(g>0).mean():.0f}% PF {pf:.2f} | PF je Jahr " + " ".join(f"{y%100}:{v:.2f}" for y, v in jr.items()))
    return g
# ---------- 1) CME-Wochenende
ny = t.tz_localize("UTC").tz_convert("America/New_York")
fr = np.where((ny.weekday == 4) & (ny.hour == 17) & (ny.minute == 0))[0]
so = np.where((ny.weekday == 6) & (ny.hour == 18) & (ny.minute == 0))[0]
paare = []
for i in fr:
    j = so[(so > i) & (so < i + 3 * 1440)]
    if len(j): paare.append((i, j[0]))
fi = np.array([p[0] for p in paare]); si = np.array([p[1] for p in paare])
richt = np.sign(o[si] - o[fi]); stop = o[fi]
print("CME-Wochenend-Mitgehen: Wochenenden", len(paare))
for ziel in (1, 2, 3, None):
    g = bericht(f"Wochenende mitgehen Ziel {ziel}R max 5T", si, richt, stop, ziel, 5 * 1440)
# Zufallskontrolle (Ziel 2R, V3): Muenzwurf-Richtung, Stop gleich weit
rng = np.random.default_rng(1); echt = np.nanmean(sim(si, richt, stop, 2, 5 * 1440, KOSTEN["V3"]))
zuf = []
for _ in range(200):
    rr = rng.choice([-1, 1], len(si)); st = o[si] - rr * np.abs(o[si] - o[fi])
    zuf.append(np.nanmean(sim(si, rr, st, 2, 5 * 1440, KOSTEN["V3"])))
print(f"  Zufallskontrolle 2R: echt {1e4*echt:+.1f} Bp, Zufall Mittel {1e4*np.mean(zuf):+.1f} Bp, Rang {100*(np.array(zuf) < echt).mean():.0f}%")
# Nur long / nur short
for s in (1, -1):
    m = richt == s; bericht(f"  nur {'long' if s>0 else 'short'} Ziel 2R", si[m], richt[m], stop[m], 2, 5 * 1440)
# ---------- 2) Ichimoku 1D
K = kerzen("1h"); D = kerzen("1D")
ten = (D.h.rolling(9).max() + D.l.rolling(9).min()) / 2; kij = (D.h.rolling(26).max() + D.l.rolling(26).min()) / 2
sa = ((ten + kij) / 2).shift(26); sb = ((D.h.rolling(52).max() + D.l.rolling(52).min()) / 2).shift(26)
ob, un = np.maximum(sa, sb), np.minimum(sa, sb)
pos = pd.Series(np.where((D.c > ob) & (ten > kij), 1, np.where((D.c < un) & (ten < kij), -1, 0)), index=D.index)
tp = lambda p: p.shift(1).reindex(K.index.floor("D")).fillna(0).set_axis(K.index)
zeilen = []
for name, p in [("Ichimoku 1D long+short", pos), ("Ichimoku 1D nur long", pos.clip(lower=0)), ("Ichimoku 1D nur short", pos.clip(upper=0))]:
    for k in ("V3", "BT12"):
        zeilen.append(kennzahlen(backtest(tp(p), K, KOSTEN[k]), tp(p), f"{name} [{k}]"))
# Nachbarschaft Ichimoku (Perioden skaliert 0,5..2)
for fak in (0.5, 0.75, 1.5, 2.0):
    a, b, cc = int(9 * fak), int(26 * fak), int(52 * fak)
    te = (D.h.rolling(a).max() + D.l.rolling(a).min()) / 2; ki = (D.h.rolling(b).max() + D.l.rolling(b).min()) / 2
    A = ((te + ki) / 2).shift(b); B = ((D.h.rolling(cc).max() + D.l.rolling(cc).min()) / 2).shift(b)
    p = pd.Series(np.where((D.c > np.maximum(A, B)) & (te > ki), 1, np.where((D.c < np.minimum(A, B)) & (te < ki), -1, 0)), index=D.index)
    zeilen.append(kennzahlen(backtest(tp(p), K, KOSTEN["V3"]), tp(p), f"Ichimoku x{fak} L/S [V3]"))
zeilen.append(kennzahlen(backtest(pd.Series(1.0, index=K.index), K, KOSTEN["BT12"]), None, "Kaufen+Halten Perp [BT12]"))
print(pd.DataFrame(zeilen).to_string(index=False))
# ---------- 3) Wochenend-Sprung > 2 Sigma mitgehen
H = kerzen("1h"); rh = H.c.pct_change(); sig = rh.rolling(24 * 30).std()
nyh = H.index.tz_localize("UTC").tz_convert("America/New_York")
we = (nyh.weekday == 5) | (nyh.weekday == 6)
for z in (2.0, 2.5, 3.0):
    sel = np.where(we & (np.abs(rh) > z * sig).to_numpy())[0]
    ein = M.index.get_indexer(H.index[sel] + pd.Timedelta(hours=1))
    m = ein >= 0; ein, sel = ein[m], sel[m]
    s = np.sign(rh.to_numpy()[sel]); st = o[ein] * (1 - s * 0.05)     # 5-%-Notstop
    bericht(f"Wochenende 60-Min > {z} Sigma mitgehen 60 Min", ein, s, st, None, 60)
