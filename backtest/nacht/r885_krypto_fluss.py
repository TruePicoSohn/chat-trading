# r885: neue BTC/ETH-Orderflow-Ideen ueber 7 Jahre + BTC-Fluss als ORB-Hilfe. Vorab r885_vorab.json (Commit 3a162a6). Aufruf: cd backtest/nacht && python3 r885_krypto_fluss.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
KOST, NACHT = 0.0009, 0.0005
def lade(sym):
    T = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        if int(f[-11:-7]) < 2018: continue
        z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 8, 9]); d.columns = ["t", "o", "c", "v", "n", "tb"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); T.append(d)
    K = pd.concat(T).drop_duplicates("t").sort_values("t")
    K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return K
def stunden(K):
    H = K.resample("1h").agg({"o": "first", "c": "last", "v": "sum", "tb": "sum", "n": "sum"}).dropna(); H = H[H.v > 0]
    H["imb"] = (2 * H.tb - H.v) / H.v; H["kr"] = np.sign(H.c - H.o)
    for k, x in (("zs", np.log(H.v / H.n.clip(lower=1))), ("zn", np.log(H.n.clip(lower=1))), ("zi", H.imb)):
        H[k] = (x - x.rolling(720, min_periods=360).mean().shift(1)) / x.rolling(720, min_periods=360).std().shift(1)
    return H
def halten(H, sig, n):
    """sig je Stunde (Schluss) -> Einstieg naechste Eroeffnung, n Stunden halten, nicht ueberlappend. Rueckgabe Serie % netto (Index Einstiegszeit)."""
    o = H.o.values; idx = H.index; out = {}; i = 0; s = sig.values
    while i < len(H) - n - 1:
        if s[i] == 0 or np.isnan(s[i]): i += 1; continue
        e, x = o[i + 1], o[i + 1 + n]; t0, t1 = idx[i + 1], idx[i + 1 + n]
        naechte = ((t1 + pd.Timedelta(hours=7)).normalize() - (t0 + pd.Timedelta(hours=7)).normalize()).days
        out[t0] = s[i] * (x / e - 1) - KOST - NACHT * naechte; i += 1 + n
    return pd.Series(out, dtype=float)
def fenster(K, von, bis, ueber_nacht):
    """Fluss je NY-Tag im Fenster [von, bis) (Minuten), ueber_nacht: Fenster beginnt am Vorabend."""
    mi = K.index.hour * 60 + K.index.minute; tag = K.index.normalize() + (pd.Timedelta(days=1) if False else pd.Timedelta(0))
    sel = ((mi >= von) | (mi < bis)) if ueber_nacht else ((mi >= von) & (mi < bis))
    X = K[sel].copy(); X["tag"] = X.index.normalize() + np.where((X.index.hour * 60 + X.index.minute) >= von, pd.Timedelta(days=1), pd.Timedelta(0)) if ueber_nacht else X.index.normalize()
    g = X.groupby("tag").agg(v=("v", "sum"), tb=("tb", "sum")); return (2 * g.tb - g.v) / g.v
def us_sitzung(K):
    mi = K.index.hour * 60 + K.index.minute; X = K[(mi >= 570) & (mi < 960)]
    g = X.groupby(X.index.normalize()).agg(o=("o", "first"), c=("c", "last"), n_=("o", "size")); g = g[g.n_ > 350]; return g.c / g.o - 1
ST = {}
D = {s: lade(s) for s in ("BTC", "ETH")}; Hs = {s: stunden(D[s]) for s in D}
for s in D:
    H = Hs[s]
    ST[f"W4_{s}"] = halten(H, H.kr.where(H.zs > 3, 0), 4); ST[f"W24_{s}"] = halten(H, H.kr.where(H.zs > 3, 0), 24); ST[f"N4_{s}"] = halten(H, H.kr.where(H.zn > 3, 0), 4)
    us = us_sitzung(D[s]); us = us[us.index.day_of_week < 5]
    for nm, (von, bis, un) in (("S_ASIA", (1200, 120, True)), ("S_EU", (180, 480, False))):
        f = fenster(D[s], von, bis, un); hi, lo = f.rolling(250, min_periods=120).quantile(0.8).shift(1), f.rolling(250, min_periods=120).quantile(0.2).shift(1)
        sg = pd.Series(np.where(f > hi, 1, np.where(f < lo, -1, 0)), index=f.index).reindex(us.index).fillna(0)
        ST[f"{nm}_{s}"] = (sg * us - KOST * (sg != 0))[sg != 0]
    td = (D[s].index + pd.Timedelta(hours=6)).normalize(); Dd = D[s].groupby(td).agg(o=("o", "first"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum"))
    fl7 = (2 * Dd.tb - Dd.v).rolling(7).sum() / Dd.v.rolling(7).sum(); s20 = Dd.c.rolling(20).mean()
    pos = pd.Series(np.where((fl7 > 0) & (Dd.c > s20), 1, np.where((fl7 < 0) & (Dd.c < s20), -1, 0)), index=Dd.index).shift(1)   # Signal am Schluss -> naechster Tag
    r = pos * (Dd.c / Dd.o - 1); wechsel = (pos != pos.shift(1)) & (pos != 0)
    ST[f"T_{s}"] = (r - KOST * wechsel - NACHT * (pos != 0))[pos != 0]
B, E_ = Hs["BTC"], Hs["ETH"].reindex(Hs["BTC"].index)
ST["E_ETH2BTC"] = halten(B, pd.Series(np.where((E_.zi > 2) & (B.zi < 0), 1, np.where((E_.zi < -2) & (B.zi > 0), -1, 0)), index=B.index), 4)
mi = D["BTC"].index.hour * 60 + D["BTC"].index.minute; dw = D["BTC"].index.day_of_week
we = D["BTC"][((dw == 4) & (mi >= 1020)) | (dw == 5) | ((dw == 6) & (mi < 1080))]
wtag = (we.index + pd.Timedelta(hours=7)).normalize(); wtag = wtag + pd.to_timedelta((7 - wtag.day_of_week) % 7, unit="D")   # -> Montag
g = we.groupby(wtag).agg(v=("v", "sum"), tb=("tb", "sum")); wef = np.sign(2 * g.tb - g.v)
us = us_sitzung(D["BTC"]); mon = us[us.index.day_of_week == 0]; sg = wef.reindex(mon.index).fillna(0)
ST["WE_BTC"] = (sg * mon - KOST * (sg != 0))[sg != 0]
# ---------- Auswertung Strategien
E = []
for nm, x in ST.items():
    x = x.dropna().sort_index(); j = x.index.year; L, P = (j >= 2019) & (j <= 2022), j >= 2023
    if L.sum() < 30 or P.sum() < 15: q(f"  {nm}: zu wenige ({L.sum()}/{P.sum()})"); continue
    xl, xp = x[L], x[P]; t = xl.mean() / xl.std() * np.sqrt(len(xl))
    E.append(dict(v=nm, nL=len(xl), nP=len(xp), pfL=pf(xl), pfP=pf(xp), mL=xl.mean() * 100, mP=xp.mean() * 100, p2=pf(xp - KOST), p=pw(t), sumP=xp.sum() * 100))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0)
q(f"r885 - Strategien: {m} | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()}")
for r in E.itertuples():
    q(f"  {r.v:12s} | Lernen n {r.nL:4d} PF {r.pfL:.2f} Mittel {r.mL:+.3f} % p {r.p:.4f} | Pruefen n {r.nP:4d} PF {r.pfP:.2f} Mittel {r.mP:+.3f} % dopp.K {r.p2:.2f} Summe {r.sumP:+.1f} % | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
# ---------- ORB-Hilfe
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]; O = O[O.index >= "2019-01-01"]
fN = fenster(D["BTC"], 1200, 570, True); fV = fenster(D["BTC"], 540, 570, False)
O["fN"], O["fV"], O["fW"] = np.sign(fN.reindex(O.index)), np.sign(fV.reindex(O.index)), np.sign(wef.reindex(O.index))
H2 = []
for k, ag in (("O_NACHT", O.fN == O.d), ("O_VOR", O.fV == O.d), ("O_WE", (O.fW == O.d) & (O.index.day_of_week == 0))):
    Bx = O if k != "O_WE" else O[O.index.day_of_week == 0]; ag = ag.reindex(Bx.index).fillna(False).values.astype(bool)
    y = Bx.index.year; L, P = y <= 2022, y >= 2023; a1, b1, a2, b2 = Bx.R[L & ag], Bx.R[L & ~ag], Bx.R[P & ag], Bx.R[P & ~ag]
    t1 = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); t2 = (a2.mean() - b2.mean()) / sqrt(a2.var() / len(a2) + b2.var() / len(b2)); w = Bx.R * np.where(ag, 1.5, 0.5)
    H2.append(dict(k=k, p=pw(t1), p2=pw(t2), ok2=(a2.mean() > b2.mean()) and pw(t2) < 0.05 and sh(w[P]) > sh(Bx.R[P]) and pf(a2) > pf(Bx.R[P]),
                   txt=f"Lernen {a1.mean():+.3f}/{b1.mean():+.3f} (n {len(a1)}/{len(b1)}) p {pw(t1):.4f} | Pruefen {a2.mean():+.3f}/{b2.mean():+.3f} (n {len(a2)}/{len(b2)}) p {pw(t2):.4f} | Sharpe {sh(Bx.R[P]):.3f}->{sh(w[P]):.3f}"))
H2 = pd.DataFrame(H2).sort_values("p").reset_index(drop=True); m2 = len(H2); H2["bh"] = H2.p <= 0.10 * (np.arange(m2) + 1) / m2; H2["bh"] = H2.bh[::-1].cummax()[::-1]
q("\n  ORB-Hilfe (zustimmend / Rest, R je Trade):")
for r in H2.itertuples(): q(f"  {r.k:8s} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if (r.bh and r.ok2) else 'nicht'}")
pd.concat(ST, names=["v", "t"]).rename("r").reset_index().to_parquet("r885_serien.parquet"); open("r885_log.txt", "w").write("\n".join(LOG) + "\n")
