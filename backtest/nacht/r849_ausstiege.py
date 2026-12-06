# r849: enger Stop + grosses Ziel auf bewaehrte Signale (Kern A, Kern B, Gold-Nachtsignal) + Ausstiegs-Varianten fuer ORB 5 Min. Vorab r849_vorab.json (Commit b4c9d27).
# Aufruf: cd backtest/nacht && python3 r849_ausstiege.py
import glob, numpy as np, pandas as pd, numba
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
@numba.njit(cache=True)
def aus(m, o, h, l, c, i0, e, d, R, tgt, be, tr_ab, tr_d, t_aus, inbar):
    """Ab Kerze i0 (Einstieg e): Stop/Ziel/Stop-auf-Einstieg/Nachzieh-Stop; Zeitausstieg zur Eroeffnung der ersten Kerze mit m >= t_aus. Rueckgabe Punkte."""
    sl = e - d * R; tp = e + d * tgt * R if tgt > 0 else 0.0; best = e
    if inbar == 1:                                                        # Einstieg in der Kerze: Gegen-Extrem jenseits Stop -> gestoppt (pessimistisch)
        if (d == 1 and l[i0] <= sl) or (d == -1 and h[i0] >= sl): return -R
        best = h[i0] if d == 1 else l[i0]; i0 += 1
    for i in range(i0, len(m)):
        if m[i] >= t_aus: return d * (o[i] - e)
        a, b = (h[i], l[i]) if h[i] - o[i] < o[i] - l[i] else (l[i], h[i])
        for k in range(4):
            if k == 0 and i == i0 and inbar == 0: continue
            p = o[i] if k == 0 else (a if k == 1 else (b if k == 2 else c[i]))
            if (d == 1 and p <= sl) or (d == -1 and p >= sl): return d * ((p if k == 0 else sl) - e)
            if tgt > 0 and ((d == 1 and p >= tp) or (d == -1 and p <= tp)): return d * ((p if k == 0 else tp) - e)
            if (d == 1 and p > best) or (d == -1 and p < best): best = p
            fav = d * (best - e)
            if be > 0 and fav >= be * R:
                if (d == 1 and e > sl) or (d == -1 and e < sl): sl = e
            if tr_ab > 0 and fav >= tr_ab * R:
                ns = best - d * tr_d
                if (d == 1 and ns > sl) or (d == -1 and ns < sl): sl = ns
    return d * (c[len(m) - 1] - e)
RASTER = [(s, t) for s in (0.10, 0.15, 0.20) for t in (5.0, 10.0, 0.0)]
def lade(muster):
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).drop_duplicates("t").sort_values("t")
    K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return K[["o", "h", "l", "c"]]
ERG = {}
# ---------------- Nasdaq: KA, KB, ORB-Ausstiege
K = lade("/home/user/btc/databento/NQ_1m/*.parquet"); mi = K.index.hour * 60 + K.index.minute
R_ = K[(mi >= 540) & (mi < 960)].copy(); R_["m"] = (R_.index.hour * 60 + R_.index.minute).astype(np.int64)
sp, vH, vL, Z = [], None, None, []
for tag, g in R_.groupby(R_.index.normalize()):
    rth = g[g.m >= 570]
    if len(rth) < 300: continue
    if len(sp) >= 14 and rth.m.iloc[0] <= 571:
        atr = float(np.mean(sp[-14:])); m, o, h, l, c = rth.m.values, rth.o.values, rth.h.values, rth.l.values, rth.c.values; z = {"tag": tag}
        # KA
        i15 = np.searchsorted(m, 585); i14 = i15 - 1
        if i15 < len(m) and m[i15] == 585 and m[0] == 570:
            mv = c[i14] - o[0]
            if abs(mv) > 0.15 * atr:
                d = 1 if mv > 0 else -1; e = o[i15]
                z["KA|Basis"] = (aus(m, o, h, l, c, i15, e, d, 0.25 * atr, 2.0, 0.0, 0.0, 0.0, 955, 0) - 0.00006 * e) / (0.1 * atr)
                for s, t in RASTER: z[f"KA|{s}/{t}"] = (aus(m, o, h, l, c, i15, e, d, s * atr, t, 0.0, 0.0, 0.0, 955, 0) - 0.00006 * e) / (0.1 * atr)
        # KB (Tick 0,25)
        pre = g[g.m < 570]
        sperrH = len(pre) > 0 and pre.c.iloc[-1] >= vH; sperrL = len(pre) > 0 and pre.c.iloc[-1] <= vL
        for i in range(len(m)):
            if m[i] >= 720: break
            dl = 0
            if not sperrH and h[i] >= vH + 0.25: dl = 1; trig = vH + 0.25
            elif not sperrL and l[i] <= vL - 0.25: dl = -1; trig = vL - 0.25
            if dl != 0:
                e = max(trig, o[i]) if dl == 1 else min(trig, o[i]); Rb = min(max(0.3 * atr, 4.0), 150.0)
                z["KB|Basis"] = (aus(m, o, h, l, c, i, e, dl, Rb, 2.0, 0.0, 0.0, 0.0, 955, 1) - 0.00006 * e) / (0.1 * atr)
                for s, t in RASTER: z[f"KB|{s}/{t}"] = (aus(m, o, h, l, c, i, e, dl, s * atr, t, 0.0, 0.0, 0.0, 955, 1) - 0.00006 * e) / (0.1 * atr)
                break
        # ORB 5 Min Ausstiege
        i5 = np.searchsorted(m, 575)
        if i5 < len(m) and m[i5] == 575 and m[0] == 570:
            body = c[i5 - 1] - o[0]
            if body != 0 and abs(body) > 0.10 * atr:
                d = 1 if body > 0 else -1; e = o[i5]; R0 = 0.10 * atr
                for nm, (be, ta, td, ta_) in {"Basis": (0, 0, 0, 955), "E1": (1, 0, 0, 955), "E2": (2, 0, 0, 955), "E3": (0, 3, 0.2 * atr, 955), "E4": (0, 0, 0, 720), "E5": (0, 0, 0, 810)}.items():
                    z[f"ORB|{nm}"] = (aus(m, o, h, l, c, i5, e, d, R0, 10.0, be, ta, td, ta_, 0) - 0.00006 * e) / R0
        Z.append(z)
    sp.append(rth.h.max() - rth.l.min()); vH, vL = rth.h.max(), rth.l.min()
N = pd.DataFrame(Z).set_index("tag")
# ---------------- Gold: Nachtsignal (20:00 Vorabend -> 08:20)
G = lade("/home/user/btc/histdata/XAUUSD_1m/*.parquet"); td = (G.index + pd.Timedelta(hours=6)).normalize()
D = G.groupby(td).agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); D = D[D.index.day_of_week < 5]
tr = np.maximum(D.H - D.L, np.maximum((D.H - D.C.shift()).abs(), (D.L - D.C.shift()).abs())); D["atr"] = tr.rolling(20).mean().shift(1)
o, h, l, c = (G[k].to_numpy() for k in "ohlc"); mm = (G.index.hour * 60 + G.index.minute).to_numpy().astype(np.int64); gi = G.index
def idx(ts):
    i = gi.searchsorted(ts); return i if i < len(gi) and (gi[i] - ts) <= pd.Timedelta(minutes=5) else -1
ZG = []
for d0, row in D.dropna().iterrows():
    i20, i0820, i1625 = idx(d0 - pd.Timedelta(hours=4)), idx(d0 + pd.Timedelta(hours=8, minutes=20)), idx(d0 + pd.Timedelta(hours=16, minutes=25))
    if min(i20, i0820, i1625) < 0 or not (i20 < i0820 < i1625): continue
    mv = c[i0820 - 1] - o[i20]
    if abs(mv) <= 0.5 * row.atr: continue
    dd = 1 if mv > 0 else -1; e = o[i0820]; seg = slice(i0820, i1625 + 1); mseg = np.arange(i1625 + 1 - i0820, dtype=np.int64); te = len(mseg) - 1
    z = {"tag": d0, "GNF|Basis": (aus(mseg, o[seg], h[seg], l[seg], c[seg], 0, e, dd, 0.5 * row.atr, 0.0, 0.0, 0.0, 0.0, te, 0) - 0.00012 * e) / (0.1 * row.atr)}
    for s, t in RASTER: z[f"GNF|{s}/{t}"] = (aus(mseg, o[seg], h[seg], l[seg], c[seg], 0, e, dd, s * row.atr, t, 0.0, 0.0, 0.0, te, 0) - 0.00012 * e) / (0.1 * row.atr)
    ZG.append(z)
GG = pd.DataFrame(ZG).set_index("tag")
q("r849 - Ausstiegs-Struktur auf bewaehrte Signale, Ergebnis in R (Einheit 0,1 ATR, damit Varianten vergleichbar); Auswahl im LERNEN, Bestaetigung im PRUEFEN")
for sig, T_, grenze in (("KA", N, 2017), ("KB", N, 2017), ("ORB", N, 2017), ("GNF", GG, 2017)):
    cols = [cc for cc in T_.columns if cc.startswith(sig + "|")]; L = T_.index.year <= grenze; P = ~L
    tab = {cc.split("|")[1]: (pf(T_[cc][L].dropna()), pf(T_[cc][P].dropna()), T_[cc][L].sum(), T_[cc][P].sum(), T_[cc].notna().sum()) for cc in cols}
    for k, (a1, a2, s1, s2, n) in tab.items(): q(f"  {sig:3s} {k:10s} n {n:4d} | PF Lernen {a1:.2f} ({s1:+6.0f}) | Pruefen {a2:.2f} ({s2:+6.0f})")
    kand = max((k for k in tab if k != "Basis"), key=lambda k: tab[k][0]); b, w = tab["Basis"], tab[kand]
    ok = w[1] > b[1] and w[3] > b[3]; ERG[sig] = (kand, ok)
    q(f"  -> {sig}: Lern-Bester {kand} | Pruefen PF {w[1]:.2f} vs Basis {b[1]:.2f}, Summe {w[3]:+.0f} vs {b[3]:+.0f} R -> {'BESSER' if ok else 'nicht besser'}\n")
q(f"=============== ERGEBNIS r849: " + ", ".join(f"{s}: {k} {'uebernehmen (FTMO pruefen)' if ok else 'bleibt'}" for s, (k, ok) in ERG.items()))
N.to_parquet("r849_nasdaq.parquet"); GG.to_parquet("r849_gold.parquet"); open("r849_log.txt", "w").write("\n".join(LOG) + "\n")
