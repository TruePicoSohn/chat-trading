# r873: Monatsende-Absicherungsfluesse (Melvin & Prins 2015) zum 16:00-London-Fixing. Vorab r873_vorab.json (Commit 74e3a3a).
# Aufruf: cd backtest/nacht && python3 r873_monatsende.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
PIPS = {"EURUSD": 1.1, "GBPUSD": 1.3, "USDJPY": 1.3, "AUDUSD": 1.2}
IDX = {"EURUSD": "GRXEUR", "GBPUSD": "UKXGBP", "USDJPY": "JPXJPY", "AUDUSD": "AUXAUD"}
D = {}
for m in list(PIPS) + list(IDX.values()) + ["SPXUSD"]:
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{m}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in fs]).drop_duplicates("t").sort_values("t"); D[m] = (d.t.values.astype(np.int64), d.o.values)
def px(m, ts):
    t, o = D[m]; s = int(ts.timestamp()); i = np.searchsorted(t, s); return o[i] if i < len(t) and t[i] - s <= 600 else np.nan
def pv(m, ts):
    t, o = D[m]; s_ = int(ts.timestamp()); i = np.searchsorted(t, s_, 'right') - 1; return o[i] if i >= 0 and s_ - t[i] <= 8 * 3600 else np.nan   # letzter Kurs davor (Index-Pausen)
LON, NY = "Europe/London", "America/New_York"
zt = lambda tag, hh, mm, tz: pd.Timestamp(tag.year, tag.month, tag.day, hh, mm, tz=tz)
tage = pd.bdate_range("2013-01-01", "2026-10-31"); R = {w: {} for w in ("W1", "W2", "W3")}; RP = {p: {} for p in PIPS}; K2 = {w: {} for w in ("W1", "W2", "W3")}
monate = pd.Series(tage, index=tage).groupby(tage.to_period("M"))
liste = list(monate)
for k in range(1, len(liste)):
    _, g = liste[k]; _, g0 = liste[k - 1]
    kand = [d for d in g[::-1] if np.isfinite(px("EURUSD", zt(d, 16, 0, LON)))]
    if len(kand) < 2: continue
    T, T1 = kand[0], kand[1]; M0 = next((d for d in g0[::-1] if np.isfinite(pv("SPXUSD", zt(d, 16, 59, NY)))), None)
    if M0 is None: continue
    spx = np.log(pv("SPXUSD", zt(T1, 16, 59, NY)) / pv("SPXUSD", zt(M0, 16, 59, NY)))
    w = {"W1": [], "W2": [], "W3": []}; kk = {"W1": [], "W2": [], "W3": []}
    for p, ix in IDX.items():
        rel = np.log(pv(ix, zt(T1, 16, 59, NY)) / pv(ix, zt(M0, 16, 59, NY))) - spx
        if not np.isfinite(rel) or rel == 0: continue
        pos = int(np.sign(rel)) * (1 if p == "USDJPY" else -1); pip = 0.01 if p.endswith("JPY") else 0.0001
        for nm, (a, b, r_) in {"W1": (zt(T, 13, 0, LON), zt(T, 16, 0, LON), 1), "W2": (zt(T1, 16, 0, LON), zt(T, 16, 0, LON), 1), "W3": (zt(T, 16, 0, LON), zt(T, 17, 0, NY), -1)}.items():
            e, x = px(p, a), px(p, b)
            if not (np.isfinite(e) and np.isfinite(x)): continue
            c = PIPS[p] * pip / e + (0.00003 if nm == "W2" else 0.0); r = r_ * pos * (x / e - 1) - c
            w[nm].append(r); kk[nm].append(c)
            if nm == "W1": RP[p][T] = r
    for nm in w:
        if w[nm]: R[nm][T] = np.mean(w[nm]); K2[nm][T] = np.mean(kk[nm])
E = []
for nm, ser in [(f"Korb {w_}", (pd.Series(R[w_]), pd.Series(K2[w_]))) for w_ in R] + [(f"W1 {p}", (pd.Series(RP[p]), None)) for p in PIPS]:
    x, kk = ser; x = x.sort_index(); L, P = x.index.year <= 2019, x.index.year > 2019; xl, xp = x[L], x[P]
    t = xl.mean() / xl.std() * np.sqrt(len(xl)); kp = kk.reindex(xp.index) if kk is not None else PIPS[nm.split()[1]] * (0.01 if nm.endswith("JPY") else 0.0001) / {"EURUSD": 1.15, "GBPUSD": 1.3, "USDJPY": 125.0, "AUDUSD": 0.72}[nm.split()[1]]
    E.append(dict(v=nm, nL=len(xl), nP=len(xp), pfL=pf(xl), pfP=pf(xp), mL=xl.mean() * 1e4, mP=xp.mean() * 1e4, m2=(xp - kp).mean() * 1e4, p=pw(t), tref=(xp > 0).mean()))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.m2 > 0)
q(f"r873 - Monatsende-Absicherungsfluesse, {m} Hypothesen | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}  (Mittel in Basispunkten je Trade)")
for r in E.itertuples():
    q(f"  {r.v:11s} | Lernen n {r.nL:3d} PF {r.pfL:.2f} Mittel {r.mL:+5.1f} bp p {r.p:.4f} | Pruefen n {r.nP:3d} PF {r.pfP:.2f} Mittel {r.mP:+5.1f} bp dopp.Kosten {r.m2:+5.1f} Treffer {r.tref:.0%} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
pd.DataFrame({k: pd.Series(v) for k, v in R.items()}).to_parquet("r873_serien.parquet"); open("r873_log.txt", "w").write("\n".join(LOG) + "\n")
