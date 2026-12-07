# r943: Krypto-ORB 09:30 NY + ER5. Vorab r943_vorab.json. Aufruf: cd backtest/nacht && python3 r943_krypto_orb.py
import glob, zipfile, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
s85 = open("r885_krypto_fluss.py").read(); exec(s85[:s85.index("def stunden")])
LOG.clear(); E = {}; KO = 0.0009
for sym in ("BTC", "ETH"):
    D = lade(sym); D["h"] = np.nan
    z = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        if int(f[-11:-7]) < 2019: continue
        zz = zipfile.ZipFile(f); d = pd.read_csv(zz.open(zz.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]); d.columns = ["t", "o", "h", "l", "c"]
        d = d[pd.to_numeric(d.t, errors="coerce").notna()].astype(float); d["t"] = (np.where(d.t > 1e14, d.t / 1e6, d.t / 1e3)).astype(np.int64); z.append(d)
    K = pd.concat(z).drop_duplicates("t").sort_values("t"); ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    K.index = ny; K["m"] = ny.hour * 60 + ny.minute; Z = []; sp = []; ers = []
    for tag, g in K[(K.m >= 570) & (K.m < 960)].groupby(K[(K.m >= 570) & (K.m < 960)].index.normalize()):
        if tag.day_of_week >= 5 or len(g) < 380: continue
        m, o, h, l, c = g.m.values, g.o.values, g.h.values, g.l.values, g.c.values
        if m[0] == 570 and (m == 575).any() and (m == 955).any():
            i0 = int(np.flatnonzero(m == 575)[0]); iend = int(np.flatnonzero(m == 955)[0]); body = c[i0 - 1] - o[0]
            weg = abs(c[0] - o[0]) + np.abs(np.diff(c[:i0])).sum(); er = abs(body) / weg if weg > 0 else np.nan
            rel = er / np.mean(ers[-20:]) if len(ers) >= 15 and np.isfinite(er) else np.nan
            if len(sp) >= 14 and abs(body) > 0.05 * np.mean(sp[-14:]):
                A = float(np.mean(sp[-14:])); d = 1 if body > 0 else -1; e = o[i0]; R = 0.25 * A
                x, _, _, _ = walk(o, h, l, c, i0, 1, d, e, e - d * R, e + d * 2 * R, iend); Z.append(dict(tag=tag, rel=rel, r1=(d * (x - e) - KO * e) / R, r2=(d * (x - e) - 2 * KO * e) / R))
            if np.isfinite(er): ers.append(er)
        sp.append(h.max() - l.min())
    R_ = pd.DataFrame(Z).set_index("tag")
    for v, X in (("ER5", R_[R_.rel > 1]), ("ohne", R_)):
        j = X.index.year; L, P = j <= 2022, j >= 2023; x = X.r1
        E[(sym, v)] = dict(pfL=pf(x[L]), pfP=pf(x[P]), nL=L.sum(), nP=P.sum(), p2=pf(X.r2[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))))
        e_ = E[(sym, v)]; q(f"  {sym} {v:4s}: n {len(x):4d} | PF Lernen {e_['pfL']:.2f} Pruefen {e_['pfP']:.2f} dopp.K {e_['p2']:.2f} | p {e_['p']:.4f}")
F = {k[0]: v for k, v in E.items() if k[1] == "ER5"}; ks = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ks, 1):
    if F[k]["p"] <= 0.10 * i / len(ks): bh = set(ks[:i])
OK = [k for k in F if k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and F[k]["p2"] > 1 and min(F[k]["nL"], F[k]["nP"]) >= 40]
q(f"r943 - Krypto-ORB 09:30 + ER5 | BESTANDEN: {OK or 'keine'}")
open("r943_log.txt", "w").write("\n".join(LOG) + "\n")
