# Runde 539: Kurzfristige Tages-Mean-Reversion (Connors-Stil) - Vantage-tauglich (haelt 1-10 Tage), mehr Trades pro Monat.
# Daten aus Ticks (1-s-Balken): NAS100 2017-26, S&P 500 2018-26 (Schluss 16:00 NY, Eroeffnung 09:30), Gold 2009-26 (Schluss 16:50, Eroeffnung 18:00 Vortag ~ naechster Handelstag).
# Regeln (nur Long, nur ueber SMA200): R1 RSI(2) < 10 / 5 / 15 -> raus wenn Schluss > SMA5 (max 10 Tage); R2 drei tiefere Schluesse -> raus beim ersten hoeheren Schluss;
# R3 "Double 7": Schluss auf 7-Tage-Tief -> raus bei 7-Tage-Hoch (max 10 Tage). Einstieg am Signal-Schluss (MOC) ODER naechste Eroeffnung.
# Kosten: Spread je Runde (NQ 2 Pkt, SPX 0,8 Pkt, Gold 0,35 $) + Finanzierung 4 %/Jahr. Kontrolle: Zufallseinstiege ueber SMA200 mit gleicher Haltedauer (500x).
import numpy as np, pandas as pd
M = {"NAS100": ([f"NQH{j}" for j in range(17, 27)], 2.0, (570, 960)), "SP500": ([f"SPH{j}" for j in range(18, 27)], 0.8, (570, 960)),
     "Gold": ([f"XAUH{j:02d}" for j in range(9, 27)], 0.35, (None, 1010))}
rng = np.random.default_rng(539)
def tagesdaten(qs, auf_min, zu_min):
    teile = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        mi = (ny.hour * 60 + ny.minute).to_numpy(); c = k.c.to_numpy()
        if auf_min is None:   # Gold: Handelstag ab 18:00, Eroeffnung = erster Kurs des Handelstags
            tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy(); df = pd.DataFrame({"t": tag, "mi": mi, "c": c})
            o = df.groupby("t").c.first(); cl = df[(df.mi < zu_min) | (df.mi >= 1080)]; cl = cl[cl.mi < zu_min].groupby("t").c.last()
        else:
            tag = ny.strftime("%Y-%m-%d").to_numpy(); df = pd.DataFrame({"t": tag, "mi": mi, "c": c})
            o = df[df.mi >= auf_min].groupby("t").c.first(); cl = df[df.mi < zu_min].groupby("t").c.last()
        teile.append(pd.concat([o.rename("o"), cl.rename("c")], axis=1))
    D = pd.concat(teile).dropna(); D = D[~D.index.duplicated(keep="last")].sort_index(); D.index = pd.to_datetime(D.index); return D[D.index.day_of_week < 5]
def rsi2(c):
    d = c.diff(); g = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); v = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); return 100 - 100 / (1 + g / v.replace(0, np.nan))
def handel(D, sig, ausstieg, moc, spread):
    c, o = D.c.to_numpy(), D.o.to_numpy(); n = len(c); tr = []; i = 0
    while i < n - 2:
        if not sig[i]: i += 1; continue
        e_i = i if moc else i + 1; e = c[i] if moc else o[i + 1]; j = e_i if moc else e_i
        x_i = None
        for jj in range(max(e_i, i) + (0 if not moc else 1), min(n, e_i + 11)):
            if ausstieg(jj) or jj == e_i + 10: x_i = jj; break
        if x_i is None: break
        tage = (D.index[x_i] - D.index[e_i]).days
        tr.append(((c[x_i] - e - spread) / e - 0.04 / 365 * tage, D.index[e_i], x_i - e_i)); i = x_i + 1
    return tr
if __name__ == "__main__":
    for name, (qs, spread, (auf, zu)) in M.items():
        D = tagesdaten(qs, auf, zu); c = D.c; s200 = c.rolling(200).mean(); s5 = c.rolling(5).mean(); r = rsi2(c); ok = (c > s200).to_numpy()
        lo7 = c.rolling(7).min(); hi7 = c.rolling(7).max(); dn = (c < c.shift(1)) & (c.shift(1) < c.shift(2)) & (c.shift(2) < c.shift(3))
        cv, s5v, rv, hi7v = c.to_numpy(), s5.to_numpy(), r.to_numpy(), hi7.to_numpy()
        REG = {"RSI2<10": ((r < 10).to_numpy() & ok, lambda j: cv[j] > s5v[j]), "RSI2<5": ((r < 5).to_numpy() & ok, lambda j: cv[j] > s5v[j]),
               "RSI2<15": ((r < 15).to_numpy() & ok, lambda j: cv[j] > s5v[j]), "3 Down": (dn.to_numpy() & ok, lambda j: cv[j] > cv[j - 1]),
               "Double7": ((c <= lo7).to_numpy() & ok, lambda j: cv[j] >= hi7v[j])}
        bh = (c.iloc[-1] / c.iloc[200] - 1)
        print(f"\n===== {name} {D.index[200]:%Y-%m}..{D.index[-1]:%Y-%m} (Kaufen+Halten {bh:+.0%}) =====")
        for rn, (sig, aus) in REG.items():
            for moc in (True, False):
                T = handel(D, sig, aus, moc, spread)
                if len(T) < 10: continue
                R = np.array([t[0] for t in T]); jahre = pd.Series(R).groupby([t[1].year for t in T]).sum(); mon = pd.Series(R).groupby([t[1].to_period("M") for t in T]).sum()
                hold = np.array([t[2] for t in T]); zz = []
                kand = np.flatnonzero(ok[:-12])
                for _ in range(500):
                    w = rng.choice(kand, len(T)); h = rng.choice(hold, len(T))
                    zz.append(np.mean((cv[np.minimum(w + h, len(cv) - 1)] - cv[w] - spread) / cv[w] - 0.04 / 365 * h * 1.4))
                pf = R[R > 0].sum() / -R[R < 0].sum()
                print(f"  {rn:8s} {'MOC' if moc else 'Eroeff.'}: {len(R):3d} Tr ({len(R) / (len(D) / 252):.0f}/J), Schnitt {R.mean() * 100:+.2f} %, Treffer {(R > 0).mean():.0%}, PF {pf:.2f}, "
                      f"Jahre plus {(jahre > 0).sum()}/{len(jahre)}, Monate mit Trade plus {(mon > 0).mean():.0%}, Haltedauer {hold.mean():.1f} T | Rang gegen Zufall {np.mean(np.array(zz) < R.mean()):.0%}", flush=True)
