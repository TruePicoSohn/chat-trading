# Runde 225b (VOLUMENPROFIL Vorsitzung, Kette wie r224):
# Runde 224: KETTE Tages-Level -> FVG auf mittlerem Zeitrahmen (3/5/15m) -> Ruecklauf in die FVG -> 1m-IFVG -> Einstieg.
# Umkehr (Sweep des Levels) und Fortsetzung (Schluss jenseits des Levels). Stop Struktur (Extrem seit Sweep/Bruch) oder hinter FVG-Zone.
# Ziel 1R/2R/3R/Gegenlevel/16:00. Richtung mit/gegen + Muenzwurf. Lernen 21-23 | Pruefen 24-25 | Test 2026.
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
def aus(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * 0.25
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return ((O[j] - dr * 0.25) - e) * dr * 2.0 - 2.48
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * 0.25 - e) * dr * 2.0 - 2.48
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): return (tp - e) * dr * 2.0 - 2.48
    return np.nan

@numba.njit
def kette(O, H, L, C, MI, SES, mst, men, mh, ml, msess, HI, LO, modus, fen, stopart):
    """modus 0 = Umkehr nach Sweep, 1 = Fortsetzung nach Bruch. Liefert (einstieg, richtung, stop, level)."""
    out = []; n = len(O); nm = len(mst); km = 0
    i = 0
    while i < n:
        s = SES[i]; i0 = i
        while i < n and SES[i] == s: i += 1
        hi = HI[s]; lo = LO[s]
        if not (hi == hi) or not (lo == lo): continue
        while km < nm and msess[km] < s: km += 1
        for seite in (1, -1):
            lev = hi if seite == 1 else lo; tr = -seite if modus == 0 else seite
            j = i0; t0 = -1; ext = 0.0
            while j < i:
                m = MI[j]; inw = (fen == 0 and (m >= 1080 or m < 930)) or (fen == 1 and m >= 120 and m < 570) or (fen == 2 and m >= 570 and m < 930)
                if inw and ((modus == 0 and ((seite == 1 and H[j] > lev) or (seite == -1 and L[j] < lev))) or
                            (modus == 1 and ((seite == 1 and C[j] > lev) or (seite == -1 and C[j] < lev)))):
                    t0 = j; ext = H[j] if tr == -1 else L[j]; break
                j += 1
            if t0 < 0: continue
            # mittlerer Zeitrahmen: FVG in Handelsrichtung, Mittel-Kerze beginnt nach t0, innerhalb 12 Kerzen
            k = km
            while k < nm and mst[k] <= t0: k += 1
            zb = 0.0; zt = 0.0; kz = -1
            for q in range(k + 2, min(k + 14, nm)):
                if msess[q] != s: break
                if tr == -1 and mh[q] < ml[q - 2]: zb = mh[q]; zt = ml[q - 2]; kz = q; break
                if tr == 1 and ml[q] > mh[q - 2]: zb = mh[q - 2]; zt = ml[q]; kz = q; break
            if kz < 0: continue
            for jj in range(t0, men[kz]): ext = max(ext, H[jj]) if tr == -1 else min(ext, L[jj])
            # Ruecklauf in die Zone (1m), max 120 Min
            tap = -1
            for jj in range(men[kz], min(men[kz] + 120, i)):
                ext = max(ext, H[jj]) if tr == -1 else min(ext, L[jj])
                if (tr == -1 and H[jj] >= zb) or (tr == 1 and L[jj] <= zt): tap = jj; break
            if tap < 0: continue
            # 1m-IFVG: gegenlaeufige 1m-FVG nach dem Tipp wird per Schluss durchbrochen, max 60 Min
            inv = 0.0; ok = False; ein = -1; ext2 = ext
            for jj in range(tap, min(tap + 60, i - 1)):
                ext2 = max(ext2, H[jj]) if tr == -1 else min(ext2, L[jj])
                if (tr == -1 and C[jj] > zt + (zt - zb) + 5) or (tr == 1 and C[jj] < zb - (zt - zb) - 5): break
                if jj >= tap + 2:
                    if tr == -1 and L[jj] > H[jj - 2]: inv = H[jj - 2]; ok = True
                    if tr == 1 and H[jj] < L[jj - 2]: inv = L[jj - 2]; ok = True
                if ok and ((tr == -1 and C[jj] < inv) or (tr == 1 and C[jj] > inv)): ein = jj + 1; break
            if ein < 0 or MI[ein] >= 955: continue
            if stopart == 0: sl = ext2 + 0.5 if tr == -1 else ext2 - 0.5
            else: sl = zt + 0.5 if tr == -1 else zb - 0.5
            out.append((ein, tr, sl, lev))
    return out

pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
PER_s = np.where(sdate < "2024-01-01", 0, np.where(sdate < "2026-01-01", 1, 2)); rng = np.random.default_rng(0)
def mtf(tf):
    k = LM // tf; st = np.flatnonzero(np.r_[True, (k[1:] != k[:-1]) | (SES[1:] != SES[:-1])]); en = np.r_[st[1:], len(k)]
    return st, en, np.maximum.reduceat(H, st), np.minimum.reduceat(L, st), SES[st]
MT = {tf: mtf(tf) for tf in (3, 5, 15)}
rows = []; t0 = time.time()
MN = {0: "Umkehr nach Sweep", 1: "Fortsetzung nach Bruch"}; FN = {0: "ganzer Tag", 1: "London", 2: "RTH"}
for (ln, (HI, LO)), modus, tf, fen, stopart in itertools.product(LEV.items(), (0, 1), (3, 5, 15), (0, 1, 2), (0, 1)):
    mst, men, mh, ml, ms = MT[tf]
    sig = kette(O, H, L, C, MI, SES, mst, men, mh, ml, ms, HI, LO, modus, fen, stopart)
    sig = [x for x in sig if x[0] < len(O) and sdate[SES[x[0]]] >= "2021-10-01"]
    if len(sig) < 40: continue
    coin = rng.random(len(sig)) < 0.5
    for zn in ("1R", "2R", "3R", "Gegenlevel", "16:00"):
        res = {"mit": [], "gegen": [], "zufall": []}; per = []
        for n_, (i, dr, sl, lev) in enumerate(sig):
            s = SES[i]; e = O[i] + dr * 0.25; dist = abs(e - sl)
            if not (4 <= dist <= 150): continue
            zr = {"1R": 1.0, "2R": 2.0, "3R": 3.0}.get(zn, 0.0)
            gl = LO[s] if dr == -1 else HI[s]
            if zn == "Gegenlevel" and dr * (gl - e) <= dist: continue
            tp = e + dr * zr * dist if zr else (gl if zn == "Gegenlevel" else 0.0)
            a = aus(O, H, L, MI, i, dr, e - dr * dist, tp)
            tp2 = e - dr * zr * dist if zr else (e - (gl - e) if zn == "Gegenlevel" else 0.0)
            b = aus(O, H, L, MI, i, -dr, e + dr * dist, tp2 if tp2 > 0 else 0.0)
            if a != a or b != b: continue
            res["mit"].append(a); res["gegen"].append(b); res["zufall"].append(a if coin[n_] else b); per.append(PER_s[s])
        per = np.array(per)
        for rn, v in res.items():
            v = np.array(v); r = dict(Level=ln, Kette=MN[modus], MittelTF=f"{tf}m", Fenster=FN[fen], Stop=["Struktur", "FVG-Zone"][stopart], Ziel=zn, Richtung=rn)
            for p_, nm in enumerate(("21-23", "24-25", "2026")): w = v[per == p_]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan; r[f"$ {nm}"] = round(w.sum())
            rows.append(r)
print(f"{len(rows)} Zeilen in {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r225b_vp_kette.csv", index=False)
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 300)
for rn in ("mit", "gegen", "zufall"):
    X = R[R.Richtung == rn]; a = (X["N 21-23"] >= 40) & (X["PF 21-23"] >= 1.15); b = a & (X["N 24-25"] >= 30) & (X["PF 24-25"] >= 1.1); c = b & (X["N 2026"] >= 10) & (X["PF 2026"] >= 1.05)
    print(f"{rn:7s}: {len(X)} Varianten | Lernen PF>=1,15: {a.sum()} | +Pruefen >=1,1: {b.sum()} | +Test 2026: {c.sum()} | Median-PF {X['PF 21-23'].median():.2f} / {X['PF 24-25'].median():.2f} / {X['PF 2026'].median():.2f}")
print("\nMedian-PF je Level x Kette x Mittel-TF (mit):"); print(R[R.Richtung == "mit"].groupby(["Level", "Kette", "MittelTF"])[["N 21-23", "PF 21-23", "PF 24-25", "PF 2026"]].median().round(2).to_string())
X = R[(R.Richtung != "zufall") & (R["N 21-23"] >= 40) & (R["PF 21-23"] >= 1.15) & (R["N 24-25"] >= 30) & (R["PF 24-25"] >= 1.1) & (R["N 2026"] >= 10) & (R["PF 2026"] >= 1.05)]
print(f"\nBestehen ALLE DREI (echt): {len(X)}"); print(X.sort_values("PF 24-25", ascending=False).head(30).to_string(index=False))
