# Runde 262: FVG/IFVG hoeherer Zeitrahmen -> Einstieg 1m/5m (Runde 219) fuer MARKT (ES/MGC/MCL/BTC), Markt-RTH, feste Punkte skaliert.
# Runde 219: FVG / IFVG auf HOEHEREM Zeitrahmen (15m, 1h, 4h, Tag) -> Einstieg auf NIEDRIGEM Zeitrahmen (1m / 5m). MNQ 1m-Kerzen 10/2021-09/2026.
# Zonen: bullische FVG (Tief[i] > Hoch[i-2]) = Unterstuetzung, bearische = Widerstand; nur der ERSTE Test (frische Zone), max. Alter je Zeitrahmen.
# IFVG-Variante: Zone wurde vorher mit Schluss durchbrochen (invertiert) -> beim ersten Ruecktest in die Gegenrichtung handeln.
# Einstieg:  A "Limit" = Kauf an der Zonenkante (1 Tick durch), Stop hinter der Zone
#            B "LTF-MSS" = nach dem Antippen Schluss ueber das hoechste Hoch der 5 LTF-Kerzen vor dem Tipp, Stop unter dem Tief seit Tipp
#            C "LTF-IFVG" = nach dem Antippen wird eine gegenlaeufige LTF-FVG mit Schluss durchbrochen, Stop unter dem Tief seit Tipp
# Ziel 2R / 3R / Tagesschluss 16:00 (bzw. naechstes 16:00). Sitzung: nur Einstiege 09:30-15:30 oder rund um die Uhr. Richtung mit / gegen (Kontrolle).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools, time
import os
M = os.environ.get("MARKT", "ES"); import markt as _mk; TK, PVc = _mk.SPEC[M]; FEEc = 2.48
SK = {"ES": 0.208, "MGC": 0.084, "MCL": 0.007, "BTC": 5.685, "MNQ": 1.0}[M]; R0, R1 = {"MGC": (500, 795), "MCL": (540, 855)}.get(M, (570, 930)); EXM = {"MGC": 810, "MCL": 870}.get(M, 960)
T, PV, FEE = TK, PVc, FEEc
d = markt.lade(M).reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
loc = ny.dt.tz_localize(None); d["lm"] = ((loc - pd.Timestamp("2000-01-01")).dt.total_seconds() // 60).astype(np.int64).to_numpy()
d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d = d[d.dt >= "2021-08-01"].reset_index(drop=True)
O, H, L, C = (d[c].to_numpy(np.float64) for c in "ohlc"); LM = d.lm.to_numpy(np.int64); MI = d.mi.to_numpy(np.int64)
DT = d.dt.to_numpy(); JAHR = np.array([int(x[:4]) for x in DT]); PER = np.where(DT < "2024-01-01", 0, np.where(DT < "2026-01-01", 1, 2))
def htf(tfmin):
    if tfmin == 1440: key = ((LM - 18 * 60) // 1440)                                        # Sitzung 18:00-17:00
    elif tfmin == 240: key = ((LM - 18 * 60) // 240)
    else: key = LM // tfmin
    idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)]
    h = np.maximum.reduceat(H, idx); l = np.minimum.reduceat(L, idx); c = C[end - 1]
    return idx, end, h, l, c
def ltf_arrays(tf):
    key = LM // tf; idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)]
    m2k = np.repeat(np.arange(len(idx)), end - idx)        # 1m-Zeile -> LTF-Kerze
    return idx, end, O[idx], np.maximum.reduceat(H, idx), np.minimum.reduceat(L, idx), C[end - 1], m2k
@numba.njit
def exit_sim(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * TK
    if dr * (e - sl) <= 0: return np.nan
    n = len(O)
    for j in range(i, n):
        if MI[j] == EXM or (j > i and MI[j] > EXM and MI[j - 1] < EXM): return ((O[j] - dr * TK) - e) * dr * PVc - FEEc
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * TK - e) * dr * PVc - FEEc
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + TK) or (dr == -1 and L[j] <= tp - TK)): return (tp - e) * dr * PVc - FEEc
    return np.nan
@numba.njit
def zonen_lauf(O, H, L, C, MI, zs, zd, zlo, zhi, maxalter, modus, lidx, lend, lo_, lh, ll, lc, m2k, rth, zielR):
    """zs: 1m-Startzeile (erste Minute NACH Bildung), zd: Richtung (+1 = Unterstuetzung/long), zlo/zhi Zone. Liefert je Zone Ergebnis fuer 'mit' und 'gegen'."""
    nz = len(zs); out = np.full((nz, 2), np.nan); ein = np.full(nz, -1)
    n = len(O)
    for z in range(nz):
        s = zs[z]; dr = zd[z]; lo = zlo[z]; hi = zhi[z]
        if hi - lo < 1.0 * SK: continue
        tap = -1
        for j in range(s, min(s + maxalter, n)):
            if (dr == 1 and L[j] <= hi) or (dr == -1 and H[j] >= lo): tap = j; break
            # Zone bereits ueberrannt ohne Tipp? (nicht moeglich ohne Tipp) -> weiter
        if tap < 0: continue
        if rth and not (MI[tap] >= R0 and MI[tap] < R1): continue
        ei = -1; sl = 0.0
        if modus == 0:                                    # Limit an der Kante
            e_lim = hi if dr == 1 else lo
            if (dr == 1 and L[tap] <= e_lim - TK) or (dr == -1 and H[tap] >= e_lim + TK):
                sl = (lo - 2 * TK) if dr == 1 else (hi + 2 * TK); dist = abs(e_lim - sl)
                if dist < 4 * SK or dist > 200 * SK: continue
                # Limit-Fuellung in Minute tap: Stop in derselben Minute zuerst (konservativ)
                if (dr == 1 and L[tap] <= sl) or (dr == -1 and H[tap] >= sl): r_mit = (sl - dr * TK - e_lim) * dr * PVc - FEEc
                else:
                    tp = e_lim + dr * zielR * dist if zielR > 0 else 0.0
                    r_mit = exit_sim(O, H, L, MI, tap + 1, dr, sl, tp) if tap + 1 < n else np.nan
                    if r_mit == r_mit: r_mit += (O[tap + 1] + dr * 0.25 - e_lim) * dr * 2.0 * 0   # Einstieg zum Limitkurs (Naeherung: Weg ab naechster Minute)
                out[z, 0] = r_mit; ein[z] = tap
                # gegen: Gegenrichtung ab naechster Minute, gleicher Abstand
                if tap + 1 < n:
                    e2 = O[tap + 1]; sl2 = e2 + dr * dist; tp2 = e2 - dr * zielR * dist if zielR > 0 else 0.0
                    out[z, 1] = exit_sim(O, H, L, MI, tap + 1, -dr, sl2, tp2)
            continue
        # LTF-Bestaetigung
        k0 = m2k[tap]; ext = L[tap] if dr == 1 else H[tap]
        ref = -1e18 if dr == 1 else 1e18
        for q in range(max(0, k0 - 5), k0):
            ref = max(ref, lh[q]) if dr == 1 else min(ref, ll[q])
        inv_lvl = 0.0; inv_ok = False
        for k in range(k0, min(k0 + 60, len(lc))):
            ext = min(ext, ll[k]) if dr == 1 else max(ext, lh[k])
            if (dr == 1 and lc[k] < lo - 0.5 * (hi - lo) - 5 * SK) or (dr == -1 and lc[k] > hi + 0.5 * (hi - lo) + 5 * SK): break      # Zone klar durchbrochen -> Abbruch
            if modus == 1:
                if (dr == 1 and lc[k] > ref) or (dr == -1 and lc[k] < ref):
                    ei = lend[k]; break
            else:
                if k >= k0 + 2 and ((dr == 1 and lh[k] < ll[k - 2]) or (dr == -1 and ll[k] > lh[k - 2])):
                    inv_lvl = ll[k - 2] if dr == 1 else lh[k - 2]; inv_ok = True
                if inv_ok and ((dr == 1 and lc[k] > inv_lvl) or (dr == -1 and lc[k] < inv_lvl)):
                    ei = lend[k]; break
        if ei < 0 or ei >= n: continue
        sl = ext - dr * 2 * TK; e = O[ei] + dr * TK; dist = abs(e - sl)
        if dist < 4 * SK or dist > 200 * SK: continue
        tp = e + dr * zielR * dist if zielR > 0 else 0.0
        out[z, 0] = exit_sim(O, H, L, MI, ei, dr, sl, tp)
        tp2 = e - dr * zielR * dist if zielR > 0 else 0.0
        out[z, 1] = exit_sim(O, H, L, MI, ei, -dr, e + dr * dist, tp2); ein[z] = ei
    return out, ein
ALTER = {15: 1440, 60: 3 * 1440, 240: 10 * 1440, 1440: 30 * 1440}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; t0 = time.time(); LTF = {tf: ltf_arrays(tf) for tf in (1, 5)}
for htfm in (15, 60, 240, 1440):
    idx, end, h, l, c = htf(htfm)
    zs, zd, zlo, zhi, zinv = [], [], [], [], []
    for i in range(2, len(idx)):
        s = end[i]
        if s >= len(O): continue
        if l[i] > h[i - 2]: zs.append(s); zd.append(1); zlo.append(h[i - 2]); zhi.append(l[i]); zinv.append(0)
        if h[i] < l[i - 2]: zs.append(s); zd.append(-1); zlo.append(h[i]); zhi.append(l[i - 2]); zinv.append(0)
    # IFVG: Zone mit Schluss durchbrochen -> Richtung umkehren, Start ab Durchbruch
    Z = pd.DataFrame(dict(s=zs, d=zd, lo=zlo, hi=zhi))
    ifv = []
    for r in Z.itertuples():
        seg = C[r.s:min(r.s + ALTER[htfm], len(C))]
        br = np.flatnonzero(seg < r.lo) if r.d == 1 else np.flatnonzero(seg > r.hi)
        if len(br): ifv.append((r.s + br[0] + 1, -r.d, r.lo, r.hi))
    I = pd.DataFrame(ifv, columns=["s", "d", "lo", "hi"])
    for art, ZZ in (("FVG", Z), ("IFVG", I)):
        ZZ = ZZ[ZZ.s < len(O)]
        for modus, ltf, rth, zr in itertools.product((0, 1, 2), (1, 5), (1, 0), (2.0, 3.0, 0.0)):
            if modus == 0 and ltf == 5: continue
            li, le, lo_, lh, ll, lc, m2k = LTF[ltf]
            out, ein = zonen_lauf(O, H, L, C, MI, ZZ.s.to_numpy(np.int64), ZZ.d.to_numpy(np.int64), ZZ.lo.to_numpy(), ZZ.hi.to_numpy(),
                                  ALTER[htfm], modus, li, le, lo_, lh, ll, lc, m2k, rth, zr)
            ok = ein >= 0
            for ri, rn in ((0, "mit"), (1, "gegen")):
                v = out[ok, ri]; p_ = PER[ein[ok]]; m = ~np.isnan(v); v, p_ = v[m], p_[m]
                if len(v) < 30: continue
                r = dict(HTF={15: "15m", 60: "1h", 240: "4h", 1440: "Tag"}[htfm], Art=art, Einstieg=["Limit Kante", "LTF-MSS", "LTF-IFVG"][modus], LTF=f"{ltf}m",
                         Sitzung="RTH" if rth else "24h", Ziel=f"{zr:g}R" if zr else "16:00", Richtung=rn)
                for pp, nm in enumerate(("21-23", "24-25", "2026")):
                    w = v[p_ == pp]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan; r[f"$ {nm}"] = round(w.sum())
                rows.append(r)
        print(f"  {htfm}m {art}: {len(ZZ)} Zonen, {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv(f"nacht/r262_{M}_fvg.csv", index=False)
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 400)
for rn in ("mit", "gegen"):
    X = R[R.Richtung == rn]; a = (X["N 21-23"] >= 60) & (X["PF 21-23"] >= 1.15); b = a & (X["PF 24-25"] >= 1.1); c = b & (X["N 2026"] >= 15) & (X["PF 2026"] >= 1.05)
    print(f"{rn:6s}: {len(X)} Varianten | Lernen PF>=1,15: {a.sum()} | + Pruefen >=1,1: {b.sum()} | + Test 2026: {c.sum()} | Median-PF 21-23 {X['PF 21-23'].median():.2f}")
print("\nJe HTF/Art/Einstieg Median-PF (mit):"); print(R[R.Richtung == "mit"].groupby(["HTF", "Art", "Einstieg"])[["PF 21-23", "PF 24-25", "PF 2026"]].median().round(2).to_string())
X = R[(R["N 21-23"] >= 60) & (R["PF 21-23"] >= 1.15) & (R["PF 24-25"] >= 1.1)].sort_values("PF 24-25", ascending=False)
print("\nBestehen Lernen + Pruefen:"); print(X.head(40).to_string(index=False))
