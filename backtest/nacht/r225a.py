# Runde 225a (VOLUMENPROFIL Vorsitzung: VAH/VAL/POC statt Hoch/Tief, sonst wie r223):
# Runde 223: VORTAGES-/VORWOCHEN-HOCH/-TIEF als Level + Einstieg auf kleinem Zeitrahmen (1m/3m/5m). MNQ 1m 10/2021-09/2026.
# Level: "Vortag RTH" (09:30-16:00), "Vortag Globex" (ganze Vorsitzung 18:00-17:00), "Vorwoche RTH".
# Setups (je Level-Seite, erstes Ereignis je Sitzung): S1 Ausbruch (erster LTF-Schluss jenseits, Kerze kreuzt) -> mit
#   S2 Bruch+Ruecktest (nach Bruch Beruehrung des Levels, dann Schluss wieder jenseits) -> mit
#   S3 Sweep+Schluss zurueck (Docht ueber Level, Schluss innerhalb 6 LTF-Kerzen wieder diesseits) -> Umkehr
#   S4 Sweep+MSS (nach Docht ueber Level Schluss unter Tief der 5 Kerzen vor dem Sweep, innerhalb 12 Kerzen) -> Umkehr
# Stop: "Struktur" (Ausbruchs-/Ruecktest-Tief bzw. Sweep-Extrem, +2 Ticks) oder "fest 30". Ziel 1R/2R/3R/Mitte (Level-Mitte, nur Umkehr)/16:00.
# Fenster: London 02:00-09:30, RTH 09:30-15:30, ganzer Tag. Richtung mit/gegen + Muenzwurf. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools, time
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); loc = ny.dt.tz_localize(None)
d["lm"] = ((loc - pd.Timestamp("2000-01-01")).dt.total_seconds() // 60).astype(np.int64).to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d = d[d.dt >= "2021-08-01"].reset_index(drop=True)
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); LM = d.lm.to_numpy(np.int64); MI = d.mi.to_numpy(np.int64)
SES = ((LM - 18 * 60) // 1440).astype(np.int64); SES -= SES.min()                          # Sitzung 18:00-17:00
DTs = d.dt.to_numpy(); NS = SES.max() + 1
sdate = np.array([""] * NS, dtype=object)
for i in np.flatnonzero(np.r_[True, SES[1:] != SES[:-1]]): sdate[SES[i]] = DTs[min(i + 600, len(DTs) - 1)]   # Datum der Sitzung (Handelstag)
# Levels je Sitzung
rth = (MI >= 570) & (MI < 960)
dfr = pd.DataFrame({"s": SES, "h": H, "l": L, "rth": rth})
R_ = dfr[dfr.rth].groupby("s").agg(h=("h", "max"), l=("l", "min"), n=("h", "size")); G_ = dfr.groupby("s").agg(h=("h", "max"), l=("l", "min"))
rh = np.full(NS, np.nan); rl = np.full(NS, np.nan); gh = np.full(NS, np.nan); gl = np.full(NS, np.nan)
ok_r = R_[R_.n > 300]; rh[ok_r.index] = ok_r.h; rl[ok_r.index] = ok_r.l; gh[G_.index] = G_.h; gl[G_.index] = G_.l
def vorher(a):
    out = np.full(NS, np.nan); last = np.nan
    for s in range(NS):
        out[s] = last
        if np.isfinite(a[s]): last = a[s]
    return out
PDRH, PDRL = vorher(rh), vorher(rl)
PGH = np.full(NS, np.nan); PGL = np.full(NS, np.nan); PGH[1:] = gh[:-1]; PGL[1:] = gl[:-1]
wk = pd.to_datetime(pd.Series(sdate)).dt.to_period("W").astype(str).to_numpy(); PWH = np.full(NS, np.nan); PWL = np.full(NS, np.nan)
wdf = pd.DataFrame({"w": wk, "h": rh, "l": rl}).dropna(); wmax = wdf.groupby("w").h.max(); wmin = wdf.groupby("w").l.min(); wl = list(wmax.index)
for s in range(NS):
    w = wk[s]
    if w in wmax.index and wl.index(w) > 0: pw = wl[wl.index(w) - 1]; PWH[s] = wmax[pw]; PWL[s] = wmin[pw]
atr_s = pd.Series(rh - rl).rolling(14, min_periods=5).mean().shift().to_numpy()
LEV = {"Vortag RTH": (PDRH, PDRL), "Vortag Globex": (PGH, PGL), "Vorwoche RTH": (PWH, PWL)}
V = d.v.to_numpy(np.float64)
from r225_vp import vp_levels
_p, _h, _l = vp_levels(SES, NS, H, L, V, rth); VPR_POC, VPR_VAH, VPR_VAL = vorher(_p), vorher(_h), vorher(_l)
_p, _h, _l = vp_levels(SES, NS, H, L, V, np.ones(len(H), bool)); VPG_VAH = np.r_[np.nan, _h[:-1]]; VPG_VAL = np.r_[np.nan, _l[:-1]]; VPG_POC = np.r_[np.nan, _p[:-1]]
LEV = {"VP Vortag RTH VAH/VAL": (VPR_VAH, VPR_VAL), "VP Vorsitzung Globex VAH/VAL": (VPG_VAH, VPG_VAL),
       "VP Vortag RTH POC (+-0)": (VPR_POC, VPR_POC)}

def ltf(tf):
    k = LM // tf; st = np.flatnonzero(np.r_[True, (k[1:] != k[:-1]) | (SES[1:] != SES[:-1])]); en = np.r_[st[1:], len(k)]
    return st, en, O[st], np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), C[en - 1], SES[st], MI[st]
@numba.njit
def signale(st, en, lo_, lh, ll, lc, ls, lmi, HI, LO, setup, fen):
    out = []                                 # (einstieg_1m, richtung, level, extrem)
    nb = len(st); k = 0
    while k < nb:
        s = ls[k]; k0 = k
        while k < nb and ls[k] == s: k += 1
        hi = HI[s]; lo = LO[s]
        if not (hi == hi) or not (lo == lo): continue
        for seite in (1, -1):
            lev = hi if seite == 1 else lo; phase = 0; kb = -1; ext = 0.0; swing = 0.0
            for j in range(k0, k):
                m = lmi[j]
                inw = (fen == 0 and (m >= 1080 or m < 930)) or (fen == 1 and m >= 120 and m < 570) or (fen == 2 and m >= 570 and m < 930)
                if setup <= 2:
                    if phase == 0:
                        if inw and ((seite == 1 and lc[j] > lev and ll[j] <= lev) or (seite == -1 and lc[j] < lev and lh[j] >= lev)):
                            if setup == 1: out.append((en[j], seite, lev, ll[j] if seite == 1 else lh[j])); break
                            phase = 1; kb = j
                    elif phase == 1:
                        if j - kb > 60 or not inw: break
                        if (seite == 1 and ll[j] <= lev) or (seite == -1 and lh[j] >= lev): phase = 2; ext = ll[j] if seite == 1 else lh[j]
                        if phase == 2 and ((seite == 1 and lc[j] > lev) or (seite == -1 and lc[j] < lev)): out.append((en[j], seite, lev, ext)); break
                    elif phase == 2:
                        if j - kb > 60 or not inw: break
                        ext = min(ext, ll[j]) if seite == 1 else max(ext, lh[j])
                        if (seite == 1 and lc[j] < lev - 30) or (seite == -1 and lc[j] > lev + 30): break
                        if (seite == 1 and lc[j] > lev) or (seite == -1 and lc[j] < lev): out.append((en[j], seite, lev, ext)); break
                else:
                    if phase == 0:
                        if inw and ((seite == 1 and lh[j] > lev) or (seite == -1 and ll[j] < lev)):
                            phase = 1; kb = j; ext = lh[j] if seite == 1 else ll[j]
                            swing = 1e18 if seite == 1 else -1e18
                            for q in range(max(k0, j - 5), j): swing = min(swing, ll[q]) if seite == 1 else max(swing, lh[q])
                            if setup == 3 and ((seite == 1 and lc[j] < lev) or (seite == -1 and lc[j] > lev)): out.append((en[j], -seite, lev, ext)); break
                    else:
                        ext = max(ext, lh[j]) if seite == 1 else min(ext, ll[j])
                        if setup == 3:
                            if j - kb > 6: break
                            if (seite == 1 and lc[j] < lev) or (seite == -1 and lc[j] > lev): out.append((en[j], -seite, lev, ext)); break
                        else:
                            if j - kb > 12: break
                            if (seite == 1 and lc[j] < swing) or (seite == -1 and lc[j] > swing): out.append((en[j], -seite, lev, ext)); break
    return out
@numba.njit
def aus(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * 0.25
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return ((O[j] - dr * 0.25) - e) * dr * 2.0 - 2.48
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * 0.25 - e) * dr * 2.0 - 2.48
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): return (tp - e) * dr * 2.0 - 2.48
    return np.nan
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
PER_s = np.where(sdate < "2024-01-01", 0, np.where(sdate < "2026-01-01", 1, 2)); rng = np.random.default_rng(0)
rows = []; t0 = time.time(); LT = {tf: ltf(tf) for tf in (1, 3, 5)}
SN = {1: "S1 Ausbruch", 2: "S2 Bruch+Ruecktest", 3: "S3 Sweep+Schluss zurueck", 4: "S4 Sweep+MSS"}; FN = {0: "ganzer Tag", 1: "London", 2: "RTH"}
for (ln, (HI, LO)), setup, tf, fen in itertools.product(LEV.items(), (1, 2, 3, 4), (1, 3, 5), (0, 1, 2)):
    st, en, lo_, lh, ll, lc, ls, lmi = LT[tf]
    sig = signale(st, en, lo_, lh, ll, lc, ls, lmi, HI, LO, setup, fen)
    sig = [x for x in sig if x[0] < len(O) and sdate[SES[x[0]]] >= "2021-10-01" and MI[x[0]] != 960]
    if len(sig) < 50: continue
    coin = rng.random(len(sig)) < 0.5
    for stp, zn in itertools.product(("Struktur", "fest 30"), ("1R", "2R", "3R", "Mitte", "16:00")):
        if zn == "Mitte" and setup <= 2: continue
        res = {"mit": [], "gegen": [], "zufall": []}; per = []
        for n_, (i, dr, lev, ext) in enumerate(sig):
            s = SES[i]; e = O[i] + dr * 0.25
            dist = (abs(e - ext) + 0.5) if stp == "Struktur" else 30.0
            if not (4 <= dist <= 150): continue
            mitte = (HI[s] + LO[s]) / 2
            zr = {"1R": 1.0, "2R": 2.0, "3R": 3.0}.get(zn, 0.0)
            tp = e + dr * zr * dist if zr else (mitte if zn == "Mitte" else 0.0)
            if zn == "Mitte" and dr * (mitte - e) <= 0: continue
            a = aus(O, H, L, MI, i, dr, e - dr * dist, tp)
            tp2 = e - dr * zr * dist if zr else (e - (mitte - e) if zn == "Mitte" else 0.0)
            b = aus(O, H, L, MI, i, -dr, e + dr * dist, tp2 if tp2 > 0 else 0.0)
            if a != a or b != b: continue
            res["mit"].append(a); res["gegen"].append(b); res["zufall"].append(a if coin[n_] else b); per.append(PER_s[s])
        per = np.array(per)
        for rn, v in res.items():
            v = np.array(v); r = dict(Level=ln, Setup=SN[setup], LTF=f"{tf}m", Fenster=FN[fen], Stop=stp, Ziel=zn, Richtung=rn)
            for p_, nm in enumerate(("21-23", "24-25", "2026")): w = v[per == p_]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan; r[f"$ {nm}"] = round(w.sum())
            rows.append(r)
print(f"{len(rows)} Zeilen in {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r225a_vp_level.csv", index=False)
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 300)
for rn in ("mit", "gegen", "zufall"):
    X = R[R.Richtung == rn]; a = (X["N 21-23"] >= 60) & (X["PF 21-23"] >= 1.15); b = a & (X["N 24-25"] >= 40) & (X["PF 24-25"] >= 1.1); c = b & (X["N 2026"] >= 15) & (X["PF 2026"] >= 1.05)
    print(f"{rn:7s}: {len(X)} Varianten | Lernen PF>=1,15: {a.sum()} | +Pruefen >=1,1: {b.sum()} | +Test 2026: {c.sum()} | Median-PF 21-23 {X['PF 21-23'].median():.2f} / 24-25 {X['PF 24-25'].median():.2f} / 2026 {X['PF 2026'].median():.2f}")
print("\nMedian-PF je Level x Setup (mit):"); print(R[R.Richtung == "mit"].groupby(["Level", "Setup"])[["PF 21-23", "PF 24-25", "PF 2026"]].median().round(2).to_string())
X = R[(R.Richtung != "zufall") & (R["N 21-23"] >= 60) & (R["PF 21-23"] >= 1.15) & (R["N 24-25"] >= 40) & (R["PF 24-25"] >= 1.1) & (R["N 2026"] >= 15) & (R["PF 2026"] >= 1.05)]
print(f"\nBestehen ALLE DREI (echt): {len(X)}"); print(X.sort_values("PF 24-25", ascending=False).head(40).to_string(index=False))
