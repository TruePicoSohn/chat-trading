# r872: Devisen-Querschnitt (staerkste vs schwaechste Waehrung) + Zeitreihen-Momentum je Paar, 24 FTMO-Paare. Vorab r872_vorab.json (Commit 346ca9c).
# Aufruf: cd backtest/nacht && python3 r872_fx_quer.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
FX = {"EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8, "USDJPY": 1.3, "EURUSD": 1.1,
      "GBPUSD": 1.3, "AUDUSD": 1.2, "USDCAD": 1.5, "USDCHF": 1.5, "NZDUSD": 1.6, "EURGBP": 1.5, "EURCHF": 1.8, "EURAUD": 2.3, "EURCAD": 2.3,
      "GBPAUD": 2.8, "GBPCAD": 2.8, "GBPCHF": 2.8, "AUDCAD": 2.1, "AUDNZD": 2.3, "AUDCHF": 2.3, "NZDCAD": 2.8}
FIN = 0.00003 * 7                                                                                  # Finanzierung je Bein und Woche
P = {}
for m in FX:
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{m}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in fs]).drop_duplicates("t")
    ny = pd.to_datetime(d.t.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    s = pd.Series(d.c.values, index=(ny + pd.Timedelta(hours=7)).normalize()).groupby(level=0).agg(["last", "size"])
    P[m] = s["last"][(s["size"] > 300) & (s.index.day_of_week < 5)]
P = pd.DataFrame(P).sort_index().ffill(limit=2)
W = P[P.index.day_of_week == 4].dropna(how="any")                                                # Freitags-Schluss (17:00 NY)
W = W[W.index >= "2013-01-01"]; q(f"r872 - {len(W)} Wochen {W.index[0].date()} - {W.index[-1].date()}, 24 Paare")
kost = {m: FX[m] * (0.01 if m.endswith("JPY") else 0.0001) / W[m] for m in FX}                   # je Runde, Kurs zum Zeitpunkt
CUR = ["USD", "EUR", "GBP", "AUD", "NZD", "JPY", "CAD", "CHF"]
gegen_usd = {"USD": None, "EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1), "JPY": ("USDJPY", -1), "CAD": ("USDCAD", -1), "CHF": ("USDCHF", -1)}
LW = np.log(W)
def staerke(k):
    S = pd.DataFrame({c: (0.0 if gegen_usd[c] is None else gegen_usd[c][1] * (LW[gegen_usd[c][0]] - LW[gegen_usd[c][0]].shift(k))) for c in CUR}, index=W.index)
    return S.sub(S.mean(axis=1), axis=0)
def bein(c, i, richt):
    """Rendite + Kosten eines USD-Beins (Waehrung c long bei richt=1) von Woche i zu i+1."""
    if gegen_usd[c] is None: return 0.0, 0.0
    m, s = gegen_usd[c]; r = LW[m].iloc[i + 1] - LW[m].iloc[i]; return richt * s * r, kost[m].iloc[i] + FIN
def quer(k, vorz):
    S = staerke(k); out = {}
    for i in range(k, len(W) - 1):
        z = S.iloc[i]; st, sw = z.idxmax(), z.idxmin()
        if vorz == -1: st, sw = sw, st
        if st + sw in FX: r = LW[st + sw].iloc[i + 1] - LW[st + sw].iloc[i]; c = kost[st + sw].iloc[i] + FIN
        elif sw + st in FX: r = -(LW[sw + st].iloc[i + 1] - LW[sw + st].iloc[i]); c = kost[sw + st].iloc[i] + FIN
        else:
            r1, c1 = bein(st, i, 1); r2, c2 = bein(sw, i, -1); r, c = r1 + r2, c1 + c2
        out[W.index[i + 1]] = (r - c, c)
    x = pd.DataFrame(out, index=["r", "k"]).T; return x.r, x.k
def tsmom(k):
    R = LW.diff(); sig = np.sign(LW - LW.shift(k)); vol = R.rolling(13).std(); w = (sig / vol).div((1 / vol).sum(axis=1), axis=0)   # gleiches Risiko, Summe |w| = 1
    nxt = R.shift(-1); brutto = (w * nxt).sum(axis=1)
    flip = (sig != sig.shift(1)).astype(float) * w.abs(); kk = sum(flip[m] * kost[m] for m in FX) + FIN * w.abs().sum(axis=1)
    x = (brutto - kk).shift(1).dropna(); kk = kk.shift(1).reindex(x.index); x = x[x.index >= W.index[k + 13]]; return x, kk.reindex(x.index)
SER = {}; E = []
for k in (1, 4, 13):
    for vz, tag in ((1, "m"), (-1, "r")): SER[f"Q{k}{tag}"] = quer(k, vz)
for k in (13, 26): SER[f"T{k}"] = tsmom(k)
for nm, (x, kk) in SER.items():
    L, Pm = x.index.year <= 2019, x.index.year > 2019; xl, xp = x[L], x[Pm]
    t = xl.mean() / xl.std() * np.sqrt(len(xl)); shL, shP = xl.mean() / xl.std() * np.sqrt(52), xp.mean() / xp.std() * np.sqrt(52)
    E.append(dict(v=nm, nL=len(xl), nP=len(xp), shL=shL, shP=shP, pfL=pf(xl), pfP=pf(xp), mP=xp.mean() * 100, m2=(xp - kk[Pm]).mean() * 100, p=pw(t),
                  sumL=xl.sum() * 100, sumP=xp.sum() * 100, kost=kk.mean() * 100))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.shP > 0.3) & (E.mP > 0) & (E.m2 > 0)
q(f"  {m} Varianten | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
q("  Var  | Lernen n Sharpe PF  Summe%   p      | Pruefen n Sharpe PF   Mittel%/Wo dopp.Kosten Summe% | Kosten%/Wo | BH ok")
for r in E.itertuples():
    q(f"  {r.v:4s} | {r.nL:4d} {r.shL:+.2f} {r.pfL:.2f} {r.sumL:+6.1f} {r.p:.4f} | {r.nP:4d} {r.shP:+.2f} {r.pfP:.2f} {r.mP:+.3f} {r.m2:+.3f} {r.sumP:+6.1f} | {r.kost:.3f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
pd.DataFrame({k: v[0] for k, v in SER.items()}).to_parquet("r872_serien.parquet"); open("r872_log.txt", "w").write("\n".join(LOG) + "\n")
