# r833: Fixing-Fluesse. F1 Tokio-Fix Monatsletzter auf Yen-Kreuzen (short 00:55-02:55 UTC), F2 London-Fix Monatsletzter 15-16 Uhr London, Richtung Melvin/Prins.
# Vorab r833_vorab.json (Commit 3e0b3da). Aufruf: cd backtest/nacht && python3 r833_fixing.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s): print(s, flush=True); LOG.append(s)
def lade(sym):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    return pd.Series(K.o.to_numpy(), index=pd.to_datetime(K.t.to_numpy(), unit="s"))          # Eroeffnung je Minute, Index UTC
def kurs(s, ts, tol=5):                                                                         # Eroeffnung der Minute ts (oder bis tol Min. spaeter)
    i = s.index.searchsorted(ts)
    return s.iloc[i] if i < len(s) and (s.index[i] - ts) <= pd.Timedelta(minutes=tol) else np.nan
def monatsletzte(idx):                                                                          # letzter Wochentag je Monat, an dem es Daten gibt
    d = pd.Series(idx.normalize().unique()); d = d[d.dt.weekday < 5]
    return d.groupby(d.dt.to_period("M")).max().tolist()
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
ERG = {}
def auswerten(nm, tage, pips):
    tage = pd.DatetimeIndex(tage); x = np.array(pips, float); ok = ~np.isnan(x); tage, x = tage[ok], x[ok]
    L, P = tage.year <= 2019, tage.year >= 2020; t_ = x.mean() / x.std(ddof=1) * np.sqrt(len(x))
    ERG[nm] = dict(nL=L.sum(), nP=P.sum(), pfL=pf(x[L]), pfP=pf(x[P]), mL=x[L].mean(), mP=x[P].mean(), p=pw(t_))
    e = ERG[nm]; q(f"  {nm:22s} Lernen n {e['nL']:3d} PF {e['pfL']:5.2f} {e['mL']:+6.2f} Pips | Pruefen n {e['nP']:3d} PF {e['pfP']:5.2f} {e['mP']:+6.2f} Pips | t {t_:+.2f} p {e['p']:.4f}")
q("r833 - Fixing-Fluesse (netto Pips je Trade, Lernen 2013-19 / Pruefen 2020-26)")
q("\nF1 Tokio-Fix Monatsletzter, Verkauf 00:55 UTC, raus 02:55 UTC:")
F1 = {"EURJPY": 1.5, "GBPJPY": 2.5, "AUDJPY": 1.5, "CADJPY": 2.0, "CHFJPY": 2.5, "NZDJPY": 2.5, "USDJPY": 1.0}
for sym, kost in F1.items():
    s = lade(sym); tg, px = [], []
    for d in monatsletzte(s.index):
        e, x = kurs(s, d + pd.Timedelta(hours=0, minutes=55)), kurs(s, d + pd.Timedelta(hours=2, minutes=55))
        tg.append(d); px.append((e - x) / 0.01 - kost)
    auswerten(f"F1 {sym}" + (" (Kontrolle)" if sym == "USDJPY" else ""), tg, px)
q("\nF2 London-Fix Monatsletzter 15:00-16:00 London, Richtung Melvin/Prins (Ausland > S&P -> USD kaufen):")
IDX = {k: lade(k) for k in ("SPXUSD", "GRXEUR", "UKXGBP")}
def lon(d, hh): return pd.Timestamp(d.date()).replace(hour=hh).tz_localize("Europe/London").tz_convert("UTC").tz_localize(None)
F2 = {"GBPUSD": (-1, 0.0001, 1.0), "AUDUSD": (-1, 0.0001, 1.2), "NZDUSD": (-1, 0.0001, 1.2), "USDJPY": (1, 0.01, 1.2), "USDCHF": (1, 0.0001, 1.2), "USDCAD": (1, 0.0001, 1.2)}
ml = monatsletzte(IDX["SPXUSD"].index); sig = {}
for a, b in zip(ml[:-1], ml[1:]):
    r = {k: kurs(v, lon(b, 15)) / kurs(v, lon(a, 15)) - 1 for k, v in IDX.items()}
    if all(np.isfinite(list(r.values()))): sig[b] = 1 if (r["GRXEUR"] + r["UKXGBP"]) / 2 - r["SPXUSD"] > 0 else -1
q(f"  Signale: {len(sig)} Monate, USD kaufen {sum(v == 1 for v in sig.values())}x")
for sym, (usd_seite, pip, kost) in F2.items():
    s = lade(sym); tg, px = [], []
    for d, sg in sig.items():
        e, x = kurs(s, lon(d, 15)), kurs(s, lon(d, 16))
        tg.append(d); px.append(sg * usd_seite * (x - e) / pip - kost)
    auswerten(f"F2 {sym}", tg, px)
T = [k for k in ERG if "Kontrolle" not in k]; ps = sorted(T, key=lambda k: ERG[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if ERG[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in T if k in bh and min(ERG[k]["nL"], ERG[k]["nP"]) >= 40 and min(ERG[k]["pfL"], ERG[k]["pfP"]) > 1.2 and min(ERG[k]["mL"], ERG[k]["mP"]) > 0]
q(f"\n  BH-FDR q 0,10: {sorted(bh) or 'keine'}")
q(f"=============== ERGEBNIS r833: bestanden {OK or 'keine'}")
open("r833_log.txt", "w").write("\n".join(LOG) + "\n")
