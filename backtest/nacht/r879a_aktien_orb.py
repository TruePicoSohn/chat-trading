# r879 A: ORB 5 Min auf grossen US-Aktien "im Spiel" (relatives Volumen). Vorab r879_vorab.json (Commit d6de483). Aufruf: cd backtest/nacht && python3 r879a_aktien_orb.py
import numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
AKT = "AAPL AMD AMZN AVGO COST GOOGL META MSFT NFLX NVDA TSLA".split(); K1, K2 = 0.0003, 0.0015; Z = []
for s in AKT:
    d = pd.read_parquet(f"/home/user/btc/massive/aktien/{s}_1m.parquet").sort_values("t").drop_duplicates("t")
    et = pd.to_datetime(d.t.values, unit="ms").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); mi = (et.hour * 60 + et.minute).to_numpy()
    sel = (mi >= 570) & (mi < 960); o, h, l, c, v = (d[x].to_numpy(float)[sel] for x in "ohlcv"); mm = mi[sel]; dat = et[sel].normalize()
    gr = np.r_[0, np.flatnonzero(np.diff(dat.asi8)) + 1, len(mm)]; sp, vv = [], []
    for a, b in zip(gr[:-1], gr[1:]):
        m_ = mm[a:b]
        if b - a < 300 or m_[0] != 570: continue
        i0 = a + int(np.searchsorted(m_, 575)); ie = a + int(np.searchsorted(m_, 955))
        if mm[i0] != 575 or ie >= b or mm[ie] != 955: sp.append(h[a:b].max() - l[a:b].min()); continue
        v5 = v[a:i0].sum()
        if len(sp) >= 14:
            atr = np.mean(sp[-14:]); rv = v5 / np.mean(vv[-14:]); body = c[i0 - 1] - o[a]
            if body != 0 and abs(body) > 0.05 * atr:
                dd = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * atr
                x, _, _, _ = walk(o, h, l, c, i0, 1, dd, e, e - dd * R, e + dd * 10 * R, ie)
                Z.append(dict(tag=dat[a], s=s, rv=rv, r=dd * (x - e) / R, k=e / R))
        sp.append(h[a:b].max() - l[a:b].min()); vv.append(v5)
T = pd.DataFrame(Z); T["r1"] = T.r - K1 * T.k; T["r2"] = T.r - K2 * T.k; T["dbl"] = T.r - 2 * K1 * T.k
T["rang"] = T.groupby("tag").rv.rank(ascending=False)
V = {"S1": T, "S2": T[T.rv >= 1], "S3": T[T.rv >= 2], "S4": T[(T.rv >= 1) & (T.rang <= 3)]}
grenze = pd.Timestamp("2025-12-01"); E = []
q(f"r879 A - ORB 5 Min auf {len(AKT)} Aktien, {T.tag.nunique()} Tage, Kosten je Trade im Schnitt {(K1 * T.k).mean():.3f} R (0,03 %) / {(K2 * T.k).mean():.3f} R (0,15 %)")
for nm, x in V.items():
    L, P = x[x.tag < grenze], x[x.tag >= grenze]; t = L.r1.mean() / L.r1.std() * np.sqrt(len(L))
    E.append(dict(v=nm, nL=len(L), nP=len(P), pfL=pf(L.r1), pfP=pf(P.r1), mP=P.r1.mean(), p2=pf(P.dbl), pH=pf(P.r2), p=pw(t), proTag=len(x) / T.tag.nunique()))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0)
for r in E.itertuples():
    q(f"  {r.v}: Trades/Tag {r.proTag:.1f} | Lernen n {r.nL} PF {r.pfL:.2f} p {r.p:.4f} | Pruefen n {r.nP} PF {r.pfP:.2f} Mittel {r.mP:+.3f} R doppelte Kosten {r.p2:.2f} | bei 0,15 % Kosten PF {r.pH:.2f} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
nq = pd.read_parquet("r870_R.parquet").base
for nm in ("S2", "S4"):
    tg = V[nm].groupby("tag").r1.sum(); j = tg.index.intersection(nq.index); q(f"  Korrelation Tages-R {nm} vs Nasdaq-ORB: {tg[j].corr(nq[j]):.2f} (gemeinsame Tage {len(j)})")
T.to_parquet("r879a_trades.parquet"); open("r879a_log.txt", "w").write("\n".join(LOG) + "\n")
