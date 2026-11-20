# Runde 552: VORGRIFF-PRUEFUNG der Index-Mean-Reversion (r539-r542): Ausstiegsbedingung "Schluss > SMA5" wurde zum selben Schluss ausgefuehrt.
# Hier strenger: Bedingung mit dem Kurs um 15:55 NY pruefen und um 15:55 aussteigen (machbar) ODER Ausstieg zur naechsten Eroeffnung. Einstieg naechste Eroeffnung.
# Gleich fuer das Signal: RSI2 mit 15:55-Kurs statt Schluss (Einstieg dann zum 16:00-Schluss). NQ 2017-26, SPX 2018-26, aus Ticks.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r539_tages_meanrev import M, rsi2
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def tag(qs):
    teile = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        mi = (ny.hour * 60 + ny.minute).to_numpy(); d = ny.strftime("%Y-%m-%d").to_numpy(); df = pd.DataFrame({"d": d, "mi": mi, "c": k.c.to_numpy()})
        o = df[df.mi >= 570].groupby("d").c.first(); p1555 = df[df.mi < 955].groupby("d").c.last(); cl = df[df.mi < 960].groupby("d").c.last()
        teile.append(pd.concat([o.rename("o"), p1555.rename("p"), cl.rename("c")], axis=1))
    D = pd.concat(teile).dropna(); D = D[~D.index.duplicated(keep="last")].sort_index(); D.index = pd.to_datetime(D.index); return D[D.index.day_of_week < 5]
for name, key, spread in (("NAS100", "NAS100", 2.0), ("US500", "SP500", 0.8)):
    D = tag(M[key][0]); o, p, c = D.o.to_numpy(), D.p.to_numpy(), D.c.to_numpy(); n = len(c)
    sma200 = D.c.rolling(200).mean().to_numpy(); s5_alt = D.c.rolling(5).mean().to_numpy()
    s4 = D.c.rolling(4).sum().shift(1).to_numpy()   # Summe der 4 Vortagesschluesse -> SMA5 mit heutigem 15:55-Kurs = (s4 + p) / 5
    r_alt = rsi2(D.c).to_numpy()
    # RSI2 mit 15:55-Kurs: Wilder-Glaettung bis gestern + heutige Aenderung p - c_gestern
    d = D.c.diff(); ag = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean().shift(1).to_numpy(); al = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False).mean().shift(1).to_numpy()
    ch = p - np.r_[np.nan, c[:-1]]; ag2 = 0.5 * ag + 0.5 * np.clip(ch, 0, None); al2 = 0.5 * al + 0.5 * np.clip(-ch, 0, None); r_1555 = 100 - 100 / (1 + ag2 / np.where(al2 > 0, al2, np.nan))
    for variante in ("alt: Signal Schluss, Kauf naechste Eroeffnung, raus Schluss>SMA5 zum Schluss",
                     "streng A: Signal Schluss, Kauf naechste Eroeffnung, raus naechste Eroeffnung",
                     "streng B: Signal Schluss, Kauf naechste Eroeffnung, Pruefung 15:55, raus 15:55",
                     "streng C: Signal 15:55, Kauf 16:00-Schluss, Pruefung 15:55, raus 15:55"):
        T = []; i = 200
        while i < n - 2:
            sig = (r_1555[i] < 15 and p[i] > sma200[i - 1]) if variante.startswith("streng C") else (r_alt[i] < 15 and c[i] > sma200[i])
            if not sig: i += 1; continue
            if variante.startswith("streng C"): e_i, e = i, c[i]; start = i + 1
            else: e_i, e = i + 1, o[i + 1]; start = i + 1
            x = None; xp = None
            for j in range(start, min(n - 1, start + 11)):
                if variante.startswith("alt"):
                    if c[j] > s5_alt[j] or j == start + 10: x, xp = j, c[j]; break
                elif variante.startswith("streng A"):
                    if c[j] > s5_alt[j] or j == start + 10: x, xp = j + 1, o[j + 1]; break
                else:
                    if (s4[j] + p[j]) / 5 < p[j] or j == start + 10: x, xp = j, p[j]; break
            if x is None: break
            T.append(((xp - e - spread) / e - 0.04 / 365 * (D.index[x] - D.index[e_i]).days, D.index[e_i].year)); i = x + 1
        R = np.array([t[0] for t in T]); j = pd.Series(R).groupby([t[1] for t in T]).sum()
        print(f"{name} {variante:80s}: {len(R):3d} Tr, Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf(R):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}", flush=True)
