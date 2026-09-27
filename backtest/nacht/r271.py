# Runde 271: LIQUIDITY SWEEP (ICT-Modell) MNQ - Pool holen -> zurueck -> Bestaetigung -> Einstieg. Pro Pool und Sitzung der erste Sweep je Seite.
# Pools: Vortag RTH Hoch/Tief, Vorsitzung (Globex) Hoch/Tief, Asien Hoch/Tief (ab 02:00), London Hoch/Tief (ab 08:00), gleiche Hochs/Tiefs (15m-Pivots, Toleranz 0,1 ATR).
# Sweep: Hoch > Pool + Durchstich (1 Tick / 0,1 ATR) und Schluss wieder unter dem Pool innerhalb 1/3/6 Kerzen (1m oder 5m).
# Einstieg: sofort (naechste Minute) | MSS (Schluss unter dem Tief der 5 Kerzen vor dem Sweep, <= 12 Kerzen) | FVG (Displacement-Luecke, Limit am Rand, <= 20 Kerzen).
# Stop: Sweep-Extrem + 2 Ticks. Ziel: 2R / 3R / Gegen-Pool / 16:00. Fenster: London 02:00-05:00, NY-Vormittag 09:30-12:00, RTH 09:30-15:30.
# Kontrollen: gegen (Fortsetzung, gespiegelt) und Muenzwurf. Kosten 2,48 $ + 1 Tick je Seite. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
from numba import prange
t0 = time.time(); TICK, PV = 0.25, 2.0; KOST = (2 * 2.48 + 2 * TICK * PV) / PV
d = markt.lade("MNQ").reset_index(drop=True); T = d.t.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
SES = d.tag.to_numpy().astype(np.int64); J = ny.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
st = np.flatnonzero(np.r_[True, SES[1:] != SES[:-1]]); en = np.r_[st[1:], N]
POOL = {k: (np.full(N, np.nan), np.full(N, np.nan)) for k in ("Vortag RTH", "Vorsitzung", "Asien", "London", "Gleiche Hochs/Tiefs")}
prev = None
for a, b in zip(st, en):
    nm = NM[a:b]; rth = (nm >= 570) & (nm < 960)
    if prev is not None:
        POOL["Vortag RTH"][0][a:b], POOL["Vortag RTH"][1][a:b] = prev[0], prev[1]; POOL["Vorsitzung"][0][a:b], POOL["Vorsitzung"][1][a:b] = prev[2], prev[3]
    asia = (nm >= 1080) | (nm < 120); lon = (nm >= 120) & (nm < 480)
    if asia.any():
        w = (nm >= 120) & (nm < 1080); POOL["Asien"][0][a:b][w] = H[a:b][asia].max(); POOL["Asien"][1][a:b][w] = L[a:b][asia].min()
    if lon.any():
        w = (nm >= 480) & (nm < 1080); POOL["London"][0][a:b][w] = H[a:b][lon].max(); POOL["London"][1][a:b][w] = L[a:b][lon].min()
    prev = (H[a:b][rth].max() if rth.any() else np.nan, L[a:b][rth].min() if rth.any() else np.nan, H[a:b].max(), L[a:b].min())
# gleiche Hochs/Tiefs aus 15m-Pivots (gilt ab Bestaetigung, bis durch ein neueres ersetzt)
k15 = T // 900; B = pd.DataFrame({"k": k15, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
h15, l15, c15, il15 = B.h.to_numpy(), B.l.to_numpy(), B.c.to_numpy(), B.il.to_numpy()
tr = np.maximum(h15 - l15, np.abs(h15 - np.r_[c15[0], c15[:-1]])); a15 = pd.Series(tr).rolling(14).mean().to_numpy()
eqh = np.full(len(h15), np.nan); eql = np.full(len(h15), np.nan); ph = []; pl = []
for j in range(4, len(h15)):
    eqh[j] = eqh[j - 1]; eql[j] = eql[j - 1]
    if h15[j - 2] == max(h15[j - 4:j + 1]):
        p = h15[j - 2]
        if any(abs(p - q) <= 0.1 * a15[j] for i_, q in ph if j - i_ <= 50): eqh[j] = p
        ph.append((j, p))
    if l15[j - 2] == min(l15[j - 4:j + 1]):
        p = l15[j - 2]
        if any(abs(p - q) <= 0.1 * a15[j] for i_, q in pl if j - i_ <= 50): eql[j] = p
        pl.append((j, p))
pos = np.searchsorted(il15, np.arange(N)) - 1                                    # letzte fertige 15m-Kerze
POOL["Gleiche Hochs/Tiefs"] = (np.where(pos >= 0, eqh[np.maximum(pos, 0)], np.nan), np.where(pos >= 0, eql[np.maximum(pos, 0)], np.nan))
print(f"Pools fertig {time.time() - t0:.0f}s", flush=True)

@numba.njit
def sweeps(o, h, l, c, ses, mpe, ph, pl, atr, pen_art, nback, conf, w0, w1, tick):
    """Signale auf LTF-Kerzen: (Kerze, Richtung, Stop, Limit-Preis oder nan, Gegen-Pool)."""
    n = len(c); J_ = []; D_ = []; S_ = []; LP = []; TG = []
    cur = -1; fertig = np.zeros(2, np.bool_); aktiv = np.zeros(2, np.int64) - 1; ext = np.zeros(2); ref = np.zeros(2)
    for j in range(6, n):
        if ses[j] != cur: cur = ses[j]; fertig[:] = False; aktiv[:] = -1
        if not (w0 <= mpe[j] < w1): continue
        for sd in range(2):                                                          # sd 0 = Hoch-Pool (-> short), 1 = Tief-Pool (-> long)
            lv = ph[j] if sd == 0 else pl[j]
            if fertig[sd] or lv != lv: continue
            pen = tick if pen_art == 0 else 0.1 * atr[j]
            if aktiv[sd] < 0:
                if (sd == 0 and h[j] > lv + pen) or (sd == 1 and l[j] < lv - pen):
                    aktiv[sd] = j; ext[sd] = h[j] if sd == 0 else l[j]
                    ref[sd] = np.min(l[j - 5:j]) if sd == 0 else np.max(h[j - 5:j])
                else: continue
            ext[sd] = max(ext[sd], h[j]) if sd == 0 else min(ext[sd], l[j])
            if (sd == 0 and c[j] < lv) or (sd == 1 and c[j] > lv):                  # zurueck unter/ueber den Pool
                fertig[sd] = True
                if j - aktiv[sd] >= nback: continue
                dr = -1 if sd == 0 else 1; stop = ext[sd] + (tick * 2 if sd == 0 else -tick * 2); tg = pl[j] if sd == 0 else ph[j]
                if conf == 0: J_.append(j); D_.append(dr); S_.append(stop); LP.append(np.nan); TG.append(tg); continue
                for k in range(j, min(j + 20, n)):
                    if ses[k] != cur: break
                    if (dr == -1 and h[k] >= stop) or (dr == 1 and l[k] <= stop): break
                    if conf == 1 and k <= j + 12 and ((dr == -1 and c[k] < ref[sd]) or (dr == 1 and c[k] > ref[sd])):
                        J_.append(k); D_.append(dr); S_.append(stop); LP.append(np.nan); TG.append(tg); break
                    if conf == 2 and k >= 2 and ((dr == -1 and h[k] < l[k - 2]) or (dr == 1 and l[k] > h[k - 2])):
                        J_.append(k); D_.append(dr); S_.append(stop); LP.append(h[k] if dr == -1 else l[k]); TG.append(tg); break
            elif j - aktiv[sd] >= nback: fertig[sd] = True                            # nicht rechtzeitig zurueck -> Pool gilt als gebrochen
    return np.array(J_, np.int64), np.array(D_, np.int64), np.array(S_), np.array(LP), np.array(TG)

@numba.njit(parallel=True)
def handel(E, D, S, LPx, TG, flips, zarten, O, H, L, C, NM, SES, PER, kost, tick):
    nq = flips.shape[0] * len(zarten); out = np.zeros((nq, 3, 3)); brut = np.zeros((nq, 2)); n = len(C)
    for q in prange(nq):
        fl = flips[q // len(zarten)]; za = zarten[q % len(zarten)]; frei = 0
        for z in range(len(E)):
            i0 = E[z]
            if i0 < frei or i0 >= n: continue
            dd0 = D[z]; f = -1; px = 0.0
            if LPx[z] != LPx[z]: f = i0; px = O[i0]
            else:
                for k in range(i0, min(i0 + 20, n)):
                    if SES[k] != SES[i0] or NM[k] >= 960: break
                    if (dd0 == 1 and L[k] <= S[z]) or (dd0 == -1 and H[k] >= S[z]): break
                    if (dd0 == 1 and L[k] < LPx[z] - tick / 2) or (dd0 == -1 and H[k] > LPx[z] + tick / 2): f = k; px = min(LPx[z], O[k]) if dd0 == 1 else max(LPx[z], O[k]); break
            if f < 0: continue
            dist = abs(px - S[z])
            if dist < 4 * tick or dd0 * (px - S[z]) <= 0: continue
            dd = dd0 * fl[z]; st = px - dd * dist
            if za == 0: tp = px + dd * 2 * dist
            elif za == 1: tp = px + dd * 3 * dist
            elif za == 2:
                tp = TG[z] if fl[z] == 1 else px + dd * abs(TG[z] - px)
                if tp != tp or dd * (tp - px) < dist * 0.5: continue
            else: tp = np.nan
            k = f; aus = np.nan
            while True:
                if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
                if tp == tp and k > f and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
                if k + 1 >= n or SES[k + 1] != SES[f] or (NM[k + 1] >= 960 and NM[k + 1] < 1080): aus = C[k]; break
                k += 1
            g = dd * (aus - px); r = g - kost; p = PER[f]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            if g > 0: brut[q, 0] += g
            else: brut[q, 1] -= g
            frei = k + 1
    return out, brut

FEN = {"London 02-05": (120, 300), "NY-Vormittag": (570, 720), "RTH": (570, 930)}; ZN = ["2R", "3R", "Gegen-Pool", "16:00"]; ZA = np.array([0, 1, 2, 3], np.int64)
rng = np.random.default_rng(4); rows = []
for tf in (1, 5):
    k = T // (tf * 60); Bk = pd.DataFrame({"k": k, "o": O, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
    o, h, l, c, il = (Bk[x].to_numpy() for x in ("o", "h", "l", "c", "il")); ses = SES[il]; mpe = (NM[il] + 1) % 1440
    trk = np.maximum(h - l, np.abs(h - np.r_[c[0], c[:-1]])); atr = pd.Series(trk).rolling(14).mean().bfill().to_numpy()
    for pn, (PHm, PLm) in POOL.items():
        ph, pl = PHm[il], PLm[il]
        for pen_art, nback, conf in itertools.product((0, 1), (1, 3, 6), (0, 1, 2)):
            for fen, (w0, w1) in FEN.items():
                Jx, Dx, Sx, LPx, TGx = sweeps(o, h, l, c, ses, mpe, ph, pl, atr, pen_art, nback, conf, w0, w1, TICK)
                if len(Jx) < 60: continue
                E = np.minimum(il[Jx] + 1, N - 1); nz = len(E)
                flips = np.vstack([np.ones(nz, np.int64), -np.ones(nz, np.int64), rng.choice(np.array([-1, 1]), nz)])
                out, brut = handel(E, Dx, Sx, LPx, TGx, flips, ZA, O, H, L, C, NM, SES, PER, KOST, TICK)
                for q in range(out.shape[0]):
                    a = out[q]; z = dict(Pool=pn, TF=tf, Durchstich=["1 Tick", "0,1 ATR"][pen_art], Zurueck_in=nback, Einstieg=["sofort", "MSS", "FVG-Limit"][conf], Fenster=fen,
                                         Ziel=ZN[q % 4], Modus=["Regel (Umkehr)", "gegen (Fortsetzung)", "Muenze"][q // 4])
                    for p_, lab in enumerate("LPT"): z[f"N_{lab}"] = int(a[p_, 2]); z[f"PF_{lab}"] = a[p_, 0] / max(a[p_, 1], 1e-9)
                    z["N"] = int(a[:, 2].sum()); z["PF"] = a[:, 0].sum() / max(a[:, 1].sum(), 1e-9); z["PF_brutto"] = brut[q, 0] / max(brut[q, 1], 1e-9); rows.append(z)
    print(f"  TF {tf}m fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1) & (R.N_L >= 30) & (R.N_P >= 20) & (R.N_T >= 10)
R["robust"] = R.besteht & (R.PF_L > 1.1) & (R.PF_P > 1.1); R.to_csv("nacht/r271_sweep.csv.gz", index=False, float_format="%.3f")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
print(f"\n##### Liquidity Sweep MNQ: {(R.Modus == 'Muenze').sum()} Varianten je Modus")
print(R.groupby("Modus").agg(bestanden=("besteht", "mean"), robust=("robust", "sum"), Median_PF=("PF", "median"), Median_PF_brutto=("PF_brutto", "median")).round(3).to_string())
for dim in ("Pool", "Einstieg", "Fenster", "Ziel", "TF", "Zurueck_in"):
    x = R.pivot_table(index=dim, columns="Modus", values="besteht", aggfunc="mean").round(3); print(f"\n=== nach {dim}"); print(x.to_string())
for mod in R.Modus.unique():
    y = R[(R.Modus == mod) & (R.N_L >= 40) & (R.N_P >= 25) & (R.N_T >= 10)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
    print(f"Auswahl-Test {mod}: Top-20 nach Lernen+Pruefen -> PF 2026 Median {y.PF_T.median():.2f}, Anteil > 1: {(y.PF_T > 1).mean():.0%}")
X = R[(R.Modus == "Regel (Umkehr)") & R.robust].sort_values("PF", ascending=False)
print(f"\nRobuste Umkehr-Varianten: {len(X)}"); print(X.head(10)[["Pool", "TF", "Durchstich", "Zurueck_in", "Einstieg", "Fenster", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T"]].round(2).to_string(index=False))
