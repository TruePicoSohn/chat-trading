# Runde 218: NEUE Strategien aus der Internet-Recherche (nicht in der Bibliothek), MNQ 1m-Kerzen 10/2021-09/2026.
# Lernen 2021-23 | Pruefen 2024-25 | Test 2026; bei Richtungs-Strategien zusaetzlich GEGEN-Richtung als Kontrolle. Kosten 2,48 $ + 1 Tick je Seite.
#  N1 Noise-Area-Momentum (Zarattini/Aziz/Barbon)   N2 VWAP-Trend (Concretum)   N3 Initial Balance   N4 Larry-Williams-Volatility-Breakout
#  N5 Crabel NR4/NR7 als Filter   N6 Sweep & Reclaim Vortag/Overnight (Turtle Soup)   N7 Raschke Holy Grail   N8 tradethatswing-ORB
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, itertools
T, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
d = d[d.dt >= "2021-09-01"]
DAY = {}
for k, g in d.groupby("dt"):
    DAY[k] = {c: g[c].to_numpy() for c in ("mi", "o", "h", "l", "c", "v")}
TAGE = [k for k in sorted(DAY) if ((DAY[k]["mi"] >= 570) & (DAY[k]["mi"] < 960)).sum() > 300]
info = {}
for i, k in enumerate(TAGE):
    D = DAY[k]; r = (D["mi"] >= 570) & (D["mi"] < 960)
    info[k] = dict(o=D["o"][r][0], c=D["c"][r][-1], h=D["h"][r].max(), l=D["l"][r].min())
for i, k in enumerate(TAGE):
    if i >= 14: info[k]["atr"] = np.mean([info[x]["h"] - info[x]["l"] for x in TAGE[i - 14:i]])
    if i >= 1: info[k]["vt"] = TAGE[i - 1]
    if i >= 7:
        rg = [info[x]["h"] - info[x]["l"] for x in TAGE[i - 7:i]]; info[k]["nr7"] = rg[-1] == min(rg); info[k]["nr4"] = rg[-1] == min(rg[-4:])
TAGE = [k for k in TAGE if k >= "2021-10-01" and "atr" in info[k]]
def idx(D, m):
    w = np.flatnonzero(D["mi"] >= m); return int(w[0]) if len(w) else -1
def trade(D, i, dr, sl, tp=None, ende=960):
    """Einstieg Eroeffnung Minute i (+1 Tick), Stop-Kurs sl, Ziel-Kurs tp (oder None), raus 'ende'. -> USD"""
    mi, o, h, l = D["mi"], D["o"], D["h"], D["l"]
    if i < 0 or i >= len(mi) or mi[i] >= ende: return None
    e = o[i] + dr * T
    if dr * (e - sl) <= 0: return None
    for j in range(i, len(mi)):
        if mi[j] >= ende: return ((o[j] - dr * T) - e) * dr * PV - FEE
        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): return ((min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T - e) * dr * PV - FEE
        if tp is not None and j > i and ((dr == 1 and h[j] >= tp + T) or (dr == -1 and l[j] <= tp - T)): return (tp - e) * dr * PV - FEE
    return ((D["c"][-1] - dr * T) - e) * dr * PV - FEE
ERG = {}
def rec(name, dt, usd):
    if usd is not None: ERG.setdefault(name, []).append((dt, usd))
def vwap(D, i0, i1):
    tp = (D["h"][i0:i1] + D["l"][i0:i1] + D["c"][i0:i1]) / 3; v = D["v"][i0:i1].astype(float)
    return np.cumsum(tp * v) / np.maximum(np.cumsum(v), 1)
# ---------- N1 Noise-Area-Momentum
MOVES = {}
for k in TAGE:
    D = DAY[k]; o0 = info[k]["o"]; arr = np.full(391, np.nan)
    for m in range(571, 961):
        i = idx(D, m)
        if i > 0 and D["mi"][i] == m: arr[m - 570] = abs(D["o"][i] / o0 - 1)     # Eroeffnung Minute m = Schluss m-1
    MOVES[k] = arr
for N, frq, ex in itertools.product((14, 30, 90), (15, 30, 60), ("Grenze", "VWAP", "Grenze+VWAP")):
    for di, k in enumerate(TAGE):
        if di < N: continue
        D = DAY[k]; o0 = info[k]["o"]; pc = info[info[k]["vt"]]["c"] if info[k]["vt"] in info else o0
        sig = np.nanmean(np.stack([MOVES[x] for x in TAGE[di - N:di]]), axis=0)
        i0 = idx(D, 570); VW = vwap(D, i0, len(D["mi"])); pos = 0; e = 0.0; usd = 0.0; nt = 0
        for m in range(570 + frq, 960, frq):
            i = idx(D, m)
            if i <= 0 or D["mi"][i] != m: continue
            px = D["o"][i]; s = sig[m - 570]; ub = max(o0, pc) * (1 + s); lb = min(o0, pc) * (1 - s); vw = VW[i - 1 - i0] if i - 1 >= i0 else px
            if pos == 1:
                st = ub if ex == "Grenze" else vw if ex == "VWAP" else max(ub, vw)
                if px < st: usd += (px - T - e) * PV - FEE; pos = 0
            elif pos == -1:
                st = lb if ex == "Grenze" else vw if ex == "VWAP" else min(lb, vw)
                if px > st: usd += (e - px - T) * PV - FEE; pos = 0
            if pos == 0 and m <= 930:
                if px > ub: pos = 1; e = px + T; nt += 1
                elif px < lb: pos = -1; e = px - T; nt += 1
        if pos != 0:
            i = idx(D, 960); px = D["o"][i] if i > 0 else D["c"][-1]; usd += ((px - pos * T) - e) * pos * PV - FEE
        if nt: rec(f"N1 Noise-Area N{N} alle {frq}min Stop {ex}", k, usd)
print("N1 fertig", flush=True)
# ---------- N2 VWAP-Trend
for frq, start in itertools.product((5, 15, 30, 60), (575, 600)):
    for k in TAGE:
        D = DAY[k]; i0 = idx(D, 570); VW = vwap(D, i0, len(D["mi"])); pos = 0; e = 0.0; usd = 0.0; nt = 0
        for m in range(start, 960, frq):
            i = idx(D, m)
            if i <= i0 or D["mi"][i] != m: continue
            px = D["o"][i]; want = 1 if D["c"][i - 1] > VW[i - 1 - i0] else -1
            if want != pos:
                if pos != 0: usd += ((px - pos * T) - e) * pos * PV - FEE
                pos = want; e = px + pos * T; nt += 1
        i = idx(D, 960); px = D["o"][i] if i > 0 else D["c"][-1]; usd += ((px - pos * T) - e) * pos * PV - FEE
        rec(f"N2 VWAP-Trend alle {frq}min ab {start//60}:{start%60:02d}", k, usd)
print("N2 fertig", flush=True)
# ---------- N3 Initial Balance 09:30-10:30
for k in TAGE:
    D = DAY[k]; r = (D["mi"] >= 570) & (D["mi"] < 630)
    if r.sum() < 55: continue
    H, L = D["h"][r].max(), D["l"][r].min(); w = H - L; a = info[k]["atr"]; kl = "eng" if w < 0.5 * a else "weit" if w > 1.0 * a else "normal"
    for m in range(634, 900, 5):
        i = idx(D, m)
        if i < 0 or D["mi"][i] != m: continue
        c = D["c"][i]; dr = 1 if c > H else -1 if c < L else 0
        if dr == 0: continue
        for zn, tpf in (("Ziel 0,5 IB", 0.5), ("Ziel 1,0 IB", 1.0), ("bis 16:00", None)):
            for sn, slp in (("Stop IB-Mitte", (H + L) / 2), ("Stop andere IB-Seite", L if dr == 1 else H)):
                ex = (H if dr == 1 else L) + dr * tpf * w if tpf else None
                for rn, dd in (("mit", dr), ("gegen", -dr)):
                    if rn == "gegen": sl2 = c + dd * -1 * abs(c - slp) if False else c - dd * abs(c - slp); tp2 = c + dd * abs(ex - c) if ex else None
                    else: sl2, tp2 = slp, ex
                    u = trade(D, i + 1, dd, sl2, tp2)
                    rec(f"N3 IB-Ausbruch {rn} {zn} {sn} [alle]", k, u); rec(f"N3 IB-Ausbruch {rn} {zn} {sn} [IB {kl}]", k, u)
        break
print("N3 fertig", flush=True)
# ---------- N4 Larry-Williams Volatility Breakout
for k in TAGE:
    D = DAY[k]; vt = info[k]["vt"]; rg = info[vt]["h"] - info[vt]["l"]; o0 = info[k]["o"]; i0 = idx(D, 570)
    for kf in (0.25, 0.5, 0.75):
        up, dn = o0 + kf * rg, o0 - kf * rg
        for j in range(i0, len(D["mi"])):
            if D["mi"][j] >= 900: break
            dr = 1 if D["h"][j] >= up else -1 if D["l"][j] <= dn else 0
            if dr == 0: continue
            gate = up if dr == 1 else dn
            for sn, sd in (("Stop = Eroeffnung", abs(gate - o0)), ("Stop 0,5x Abstand", 0.5 * abs(gate - o0))):
                for zn, zr in (("bis 16:00", None), ("Ziel 1R", 1.0), ("Ziel 2R", 2.0)):
                    for rn, dd in (("mit", dr), ("gegen", -dr)):
                        e = gate + dd * T; sl = e - dd * sd; tp = e + dd * zr * sd if zr else None
                        # Einstieg zum Gate (Stop-Order) in Minute j: Weg ab Minute j, konservativ Stop zuerst
                        u = None
                        for jj in range(j, len(D["mi"])):
                            if D["mi"][jj] >= 960: u = ((D["o"][jj] - dd * T) - e) * dd * PV - FEE; break
                            if (dd == 1 and D["l"][jj] <= sl) or (dd == -1 and D["h"][jj] >= sl): u = (sl - dd * T - e) * dd * PV - FEE; break
                            if tp is not None and jj > j and ((dd == 1 and D["h"][jj] >= tp + T) or (dd == -1 and D["l"][jj] <= tp - T)): u = (tp - e) * dd * PV - FEE; break
                        tag = "NR7" if info[k].get("nr7") else "NR4" if info[k].get("nr4") else "normal"
                        rec(f"N4 LW-Breakout k{kf} {rn} {sn} {zn} [alle]", k, u); rec(f"N4 LW-Breakout k{kf} {rn} {sn} {zn} [{tag}]", k, u)
            break
print("N4 fertig", flush=True)
# ---------- N5 NR4/NR7 als Filter fuer ORB Pro (P) und ORB 09:30 15m
for k in TAGE:
    D = DAY[k]; tag = "NR7" if info[k].get("nr7") else "NR4" if info[k].get("nr4") else "normal"
    for bn, (a, b) in (("09:15-09:30", (555, 570)), ("09:30-09:45", (570, 585))):
        r = (D["mi"] >= a) & (D["mi"] < b)
        if r.sum() < 12: continue
        H, L = D["h"][r].max(), D["l"][r].min()
        for m in range(b + 4, 959, 5):
            i = idx(D, m)
            if i < 0 or D["mi"][i] != m: continue
            dr = 1 if D["c"][i] > H else -1 if D["c"][i] < L else 0
            if dr == 0: continue
            e = D["o"][i + 1] + dr * T if i + 1 < len(D["mi"]) else None
            if e is None: break
            u = trade(D, i + 1, dr, e - dr * 30)
            rec(f"N5 ORB {bn} Stop30 [alle]", k, u); rec(f"N5 ORB {bn} Stop30 [{tag}]", k, u); break
print("N5 fertig", flush=True)
# ---------- N6 Sweep & Reclaim (Vortag / Overnight)
for k in TAGE:
    D = DAY[k]; vt = info[k]["vt"]; pdh, pdl = info[vt]["h"], info[vt]["l"]
    on = (D["mi"] < 570); onh, onl = (D["h"][on].max(), D["l"][on].min()) if on.sum() > 100 else (np.nan, np.nan)
    for lev_n, (HI, LO) in (("Vortag", (pdh, pdl)), ("Overnight", (onh, onl))):
        if not np.isfinite(HI): continue
        done = False; i0 = idx(D, 570)
        for j in range(i0, len(D["mi"])):
            if D["mi"][j] >= 900 or done: break
            for side, lev in ((-1, HI), (1, LO)):
                if (side == -1 and D["h"][j] > lev) or (side == 1 and D["l"][j] < lev):
                    ext = D["h"][j] if side == -1 else D["l"][j]
                    for q in range(j, min(j + 30, len(D["mi"]) - 1)):
                        ext = max(ext, D["h"][q]) if side == -1 else min(ext, D["l"][q])
                        if (side == -1 and D["c"][q] < lev) or (side == 1 and D["c"][q] > lev):
                            e = D["o"][q + 1] + side * T; sl = ext - side * -1 * 0 + (T if side == -1 else -T)
                            sd = abs(e - sl)
                            for zn, zr in (("Ziel 1R", 1.0), ("Ziel 2R", 2.0), ("bis 16:00", None)):
                                for rn, dd in (("Umkehr", side), ("Fortsetzung", -side)):
                                    u = trade(D, q + 1, dd, e - dd * sd, e + dd * zr * sd if zr else None)
                                    rec(f"N6 Sweep {lev_n} {rn} {zn}", k, u)
                            break
                    done = True; break
print("N6 fertig", flush=True)
# ---------- N7 Raschke Holy Grail (5m/15m, RTH)
def ema(x, n):
    a = 2 / (n + 1); out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)): out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out
def adx(h, l, c, n=14):
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]; pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum.reduce([h - l, np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]])])
    atr_ = ema(tr, 2 * n - 1); pdi = 100 * ema(pdm, 2 * n - 1) / np.maximum(atr_, 1e-9); ndi = 100 * ema(ndm, 2 * n - 1) / np.maximum(atr_, 1e-9)
    dx = 100 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-9); return ema(dx, 2 * n - 1), pdi, ndi
for tf in (5, 15):
    rows = d[(d.dt >= "2021-09-01")].copy(); rows["b"] = (rows.t // (tf * 60)).astype(np.int64)
    K = rows.groupby("b").agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), dt=("dt", "first"), mi=("mi", "first"))
    h, l, c = K.h.to_numpy(), K.l.to_numpy(), K.c.to_numpy(); A, pdi, ndi = adx(h, l, c); E = ema(c, 20); Kmi = K.mi.to_numpy(); Kdt = K.dt.to_numpy()
    for i in range(30, len(K) - 3):
        if not (570 <= Kmi[i] < 900) or Kdt[i] not in info or Kdt[i] < "2021-10-01": continue
        if A[i] <= 30: continue
        dr = 1 if pdi[i] > ndi[i] else -1
        touch = (dr == 1 and l[i] <= E[i] and l[i - 1] > E[i - 1]) or (dr == -1 and h[i] >= E[i] and h[i - 1] < E[i - 1])
        if not touch: continue
        trig = h[i] + T if dr == 1 else l[i] - T; sl = l[i] - T if dr == 1 else h[i] + T
        D = DAY[Kdt[i]]; tstart = (Kmi[i] + tf)
        for q in range(i + 1, i + 4):                      # Ausloesung in den naechsten 3 Kerzen
            if (dr == 1 and h[q] >= trig) or (dr == -1 and l[q] <= trig):
                j = idx(D, int(Kmi[q]))
                for zn, zr in (("Ziel 2R", 2.0), ("bis 16:00", None)):
                    sd = abs(trig - sl); u = trade(D, j, dr, trig - dr * sd, trig + dr * zr * sd if zr else None)
                    if u is not None: u -= 0.0
                    rec(f"N7 Holy Grail {tf}m {zn}", Kdt[i], u)
                break
print("N7 fertig", flush=True)
# ---------- N8 tradethatswing-ORB (15-Min-Range, 5m-Schluss, Ziel 50 % Range, Stop andere Seite max 50 Pkt, Range <= 0,8 %)
for k in TAGE:
    D = DAY[k]; r = (D["mi"] >= 570) & (D["mi"] < 585)
    if r.sum() < 13: continue
    H, L = D["h"][r].max(), D["l"][r].min(); w = H - L
    if w / info[k]["o"] > 0.008: continue
    for m in range(589, 959, 5):
        i = idx(D, m)
        if i < 0 or D["mi"][i] != m: continue
        dr = 1 if D["c"][i] > H else -1 if D["c"][i] < L else 0
        if dr == 0: continue
        e = D["o"][i + 1] + dr * T if i + 1 < len(D["mi"]) else None
        if e is None: break
        sd = min(abs(e - (L if dr == 1 else H)), 50.0)
        u = trade(D, i + 1, dr, e - dr * sd, e + dr * 0.5 * w)
        rec("N8 tsw-ORB beide Richtungen", k, u)
        if dr == 1: rec("N8 tsw-ORB nur long (Tag ausgelassen wenn zuerst unten)", k, u)
        break
print("N8 fertig", flush=True)
# ---------- Auswertung
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for n, L_ in ERG.items():
    U = pd.DataFrame(L_, columns=["dt", "usd"]); per = np.where(U.dt < "2024-01-01", 0, np.where(U.dt < "2026-01-01", 1, 2)); r = dict(Strategie=n)
    for p_, nm in enumerate(("21-23", "24-25", "2026")): v = U.usd.to_numpy()[per == p_]; r[f"N {nm}"] = len(v); r[f"PF {nm}"] = round(pf(v), 2) if len(v) else np.nan; r[f"$ {nm}"] = round(v.sum())
    j = U.dt.str[:4]; r["Jahre>1"] = int(sum(pf(g.usd.to_numpy()) > 1 for _, g in U.groupby(j))); rows.append(r)
R = pd.DataFrame(rows); R.to_csv("nacht/r218_internet.csv", index=False); pd.to_pickle(ERG, "nacht/r218_trades.pkl")
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 70)
ok = (R["N 21-23"] >= 60) & (R["PF 21-23"] >= 1.15) & (R["PF 24-25"] >= 1.1) & (R["N 2026"] >= 15) & (R["PF 2026"] >= 1.05)
print(f"\n{len(R)} Varianten | bestehen alle drei Zeitraeume: {ok.sum()}")
R["fam"] = R.Strategie.str[:2]
print("\nJe Strategie: beste Variante nach Lernen 2021-23 (mind. 60 Trades) und wie sie spaeter laeuft:")
print(R[R["N 21-23"] >= 60].sort_values("PF 21-23", ascending=False).groupby("fam").head(3).sort_values("fam").drop(columns="fam").to_string(index=False))
print("\nAlle, die alle drei Zeitraeume bestehen:"); print(R[ok].sort_values("PF 24-25", ascending=False).drop(columns="fam").to_string(index=False))
