# Runde 218b: KORREKTUR Holy Grail (r218 N7 hatte Blick in die Zukunft: Einstieg zur Eroeffnung der Ausloese-Kerze).
# Jetzt: Stop-Order am Ausloese-Kurs; Fuellung in der ersten 1m-Minute, deren Hoch (Long) den Kurs erreicht, zu max(Kurs, Eroeffnung dieser Minute) +1 Tick;
# Stop zuerst auch in der Einstiegsminute. Varianten ADX-Schwelle 25/30/35, Ausloesung innerhalb 1/3 Kerzen, Ziel 2R / 16:00.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, itertools
exec(open("nacht/r218.py").read().split("# ---------- N1")[0])
def ema(x, n):
    a = 2 / (n + 1); out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)): out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out
def adx(h, l, c, n=14):
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]; pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum.reduce([h - l, np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]])])
    a_ = ema(tr, 2 * n - 1); pdi = 100 * ema(pdm, 2 * n - 1) / np.maximum(a_, 1e-9); ndi = 100 * ema(ndm, 2 * n - 1) / np.maximum(a_, 1e-9)
    return ema(100 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-9), 2 * n - 1), pdi, ndi
def stop_einstieg(D, m_von, m_bis, dr, trig, sl, tp):
    mi, o, h, l = D["mi"], D["o"], D["h"], D["l"]
    for j in range(len(mi)):
        if mi[j] < m_von: continue
        if mi[j] >= m_bis or mi[j] >= 955: return None
        if (dr == 1 and h[j] >= trig) or (dr == -1 and l[j] <= trig):
            e = (max(trig, o[j]) if dr == 1 else min(trig, o[j])) + dr * T
            for k in range(j, len(mi)):
                if mi[k] >= 960: return ((o[k] - dr * T) - e) * dr * PV - FEE
                if (dr == 1 and l[k] <= sl) or (dr == -1 and h[k] >= sl): return ((min(o[k], sl) if dr == 1 else max(o[k], sl)) - dr * T - e) * dr * PV - FEE
                if tp is not None and k > j and ((dr == 1 and h[k] >= tp + T) or (dr == -1 and l[k] <= tp - T)): return (tp - e) * dr * PV - FEE
            return None
    return None
ERG = {}
for tf in (5, 15):
    rows_ = d.copy(); rows_["b"] = (rows_.t // (tf * 60)).astype(np.int64)
    K = rows_.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), dt=("dt", "first"), mi=("mi", "first"))
    h, l, c = K.h.to_numpy(), K.l.to_numpy(), K.c.to_numpy(); A, pdi, ndi = adx(h, l, c); E = ema(c, 20); Kmi = K.mi.to_numpy(); Kdt = K.dt.to_numpy()
    for thr, nb, (zn, zr), rn in itertools.product((25, 30, 35), (1, 3), (("Ziel 2R", 2.0), ("bis 16:00", None)), ("mit", "gegen")):
        name = f"Holy Grail {tf}m ADX>{thr} Ausloesung {nb} Kerze(n) {zn} {rn}"
        for i in range(30, len(K) - 1):
            if not (570 <= Kmi[i] < 900) or Kdt[i] not in info or Kdt[i] < "2021-10-01" or A[i] <= thr: continue
            dr = 1 if pdi[i] > ndi[i] else -1
            if not ((dr == 1 and l[i] <= E[i] and l[i - 1] > E[i - 1]) or (dr == -1 and h[i] >= E[i] and h[i - 1] < E[i - 1])): continue
            trig = h[i] + T if dr == 1 else l[i] - T; sl0 = l[i] - T if dr == 1 else h[i] + T; sd = abs(trig - sl0)
            if sd < 3: continue
            D = DAY[Kdt[i]]; von = Kmi[i] + tf; bis = von + nb * tf
            if rn == "mit": u = stop_einstieg(D, von, bis, dr, trig, sl0, trig + dr * zr * sd if zr else None)
            else: u = stop_einstieg(D, von, bis, -dr, sl0, sl0 + dr * sd, sl0 - dr * zr * sd if zr else None)   # gegen: Verkauf beim Bruch des Tiefs
            if u is not None: ERG.setdefault(name, []).append((Kdt[i], u))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for n, L_ in ERG.items():
    U = pd.DataFrame(L_, columns=["dt", "usd"]); per = np.where(U.dt < "2024-01-01", 0, np.where(U.dt < "2026-01-01", 1, 2)); r = dict(Strategie=n)
    for p_, nm in enumerate(("21-23", "24-25", "2026")): v = U.usd.to_numpy()[per == p_]; r[f"N {nm}"] = len(v); r[f"PF {nm}"] = round(pf(v), 2) if len(v) else np.nan; r[f"$ {nm}"] = round(v.sum())
    r["Jahre>1"] = int(sum(pf(g.usd.to_numpy()) > 1 for _, g in U.groupby(U.dt.str[:4]))); rows.append(r)
R = pd.DataFrame(rows).sort_values("PF 21-23", ascending=False); pd.set_option("display.width", 250)
print(R.to_string(index=False)); R.to_csv("nacht/r218b_holygrail.csv", index=False); pd.to_pickle(ERG, "nacht/r218b_trades.pkl")
