# Gemeinsame Werkzeuge fuer die BTC-Runden r554+ (Daten = Binance-Spot-1s-Kerzen 2019-26, UTC)
# Backtest auf Stundenraster: p[t] wird am SCHLUSS der Kerze t festgelegt (darf Daten bis Schluss t nutzen) und gilt fuer die NAECHSTE Kerze t+1.
# Fuer Uhrzeit-Masken ("halte Kerze t") deshalb halte(maske) benutzen (= maske.shift(-1)). Fehler r554 v1: Masken direkt -> um 1 Stunde verschoben.
import numpy as np, pandas as pd
KOSTEN = {"V3": 3e-4, "BM4": 4e-4, "BT12": 12e-4}     # Rundturn: Vantage-Perpetual-CFD (~15 $ Spread + Schlupf), Binance Maker, Binance Taker+Schlupf
_cache = {}
def kerzen(regel="1h"):
    if regel in _cache: return _cache[regel]
    K = pd.read_parquet("daten/btc_1m.parquet")
    if regel != "1min":
        K = K.resample(regel, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last", "vb": "sum", "vs": "sum", "n": "sum"})
        K["c"] = K.c.ffill(); K["o"] = K.o.fillna(K.c); K["h"] = K.h.fillna(K.c); K["l"] = K.l.fillna(K.c)
    _cache[regel] = K; return K
def halte(maske, index=None):
    """Uhrzeit-Maske (True = Kerze t halten) -> Position im Backtest-Sinn."""
    m = pd.Series(np.asarray(maske, dtype=float), index=index if index is not None else getattr(maske, "index", None))
    return m.shift(-1).fillna(0.0)
def funding_stunde(index):
    """Funding-Satz je Stunden-Zeitstempel (positiv = Long zahlt). 2019 ohne Daten -> Mittelwert 0,01 %."""
    f = pd.read_csv("daten/btc_funding.csv", parse_dates=["zeit"]).set_index("zeit").rate
    f.index = f.index.floor("h"); f = f[~f.index.duplicated()]
    s = pd.Series(0.0, index=index)
    s.loc[s.index.intersection(f.index)] = f.reindex(s.index.intersection(f.index)).to_numpy()
    vor = (s.index < f.index[0]) & (s.index.hour % 8 == 0); s[vor] = 1e-4
    return s
def backtest(p, K, kosten=4e-4, mit_funding=True):
    """p: Position je Stunde (Anteil Kapital, + long / - short), auf K.index. Liefert Stunden-Rendite (einfach, auf Kapital)."""
    p = p.reindex(K.index).fillna(0.0).to_numpy()
    r = K.c.pct_change().fillna(0.0).to_numpy()
    pv = np.r_[0.0, p[:-1]]                          # Position, die waehrend Stunde t gehalten wurde (gesetzt am Ende t-1)
    ret = pv * r - kosten / 2 * np.abs(p - pv)       # halber Rundturn je Positionsaenderung
    if mit_funding:
        f = funding_stunde(K.index).to_numpy()
        ret -= pv * f                               # Funding faellig zum Stundenbeginn t auf die gehaltene Position
    return pd.Series(ret, index=K.index)
def trades(p):
    """Zerlegt Positionsfolge in Trades (Start, Ende, Richtung)."""
    p = np.sign(p.to_numpy()); idx = p.copy(); out = []; i = 0; n = len(p)
    while i < n:
        if p[i] != 0:
            j = i
            while j + 1 < n and p[j + 1] == p[i]: j += 1
            out.append((i, j, p[i])); i = j + 1
        else: i += 1
    return out
def kennzahlen(ret, p=None, name=""):
    eq = (1 + ret).cumprod(); jahre = (ret.index[-1] - ret.index[0]).days / 365.25
    cagr = eq.iloc[-1] ** (1 / jahre) - 1 if eq.iloc[-1] > 0 else -1
    dd = (eq / eq.cummax() - 1).min()
    tag = ret.resample("D").sum(); sharpe = tag.mean() / tag.std() * np.sqrt(365) if tag.std() > 0 else 0
    jr = ret.groupby(ret.index.year).apply(lambda x: (1 + x).prod() - 1)
    d = {"name": name, "CAGR%": round(100 * cagr, 1), "MaxDD%": round(100 * dd, 1), "Sharpe": round(sharpe, 2),
         "Jahre+": f"{(jr > 0).sum()}/{len(jr)}", "Jahre%": " ".join(f"{100*v:+.0f}" for v in jr.values)}
    if p is not None:
        tr = trades(p.reindex(ret.index).fillna(0)); c = (1 + ret).cumprod().to_numpy()
        pnl = []
        for i, j, s in tr:
            a = c[i - 1] if i > 0 else 1.0; pnl.append(c[min(j + 1, len(c) - 1)] / a - 1)
        pnl = np.array(pnl)
        if len(pnl):
            d["Trades/J"] = round(len(pnl) / jahre, 1); d["Bp/Trade"] = round(1e4 * pnl.mean(), 1)
            g, v = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum(); d["PF"] = round(g / v, 2) if v > 0 else 99
    return d
