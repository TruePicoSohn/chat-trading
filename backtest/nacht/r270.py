# Runde 270: 4h-Breaker (B4) und Tages-IFVG 24h (I24) aus r269 exakt nachgerechnet und zum MNQ-Sitzungsplan (Lucid 50K) hinzugefuegt.
# Runde 269: Konfluenz-Test HTF-Zonen -> LTF-Einstieg (Basis r262/r219), Markt per MARKT.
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
M = "MNQ"; import markt as _mk; TK, PVc = _mk.SPEC[M]; FEEc = 2.48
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
    nz = len(zs); out = np.full((nz, 2), np.nan); ein = np.full(nz, -1); sls = np.full(nz, np.nan)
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
        out[z, 1] = exit_sim(O, H, L, MI, ei, -dr, e + dr * dist, tp2); ein[z] = ei; sls[z] = sl
    return out, ein, sls

# ======================= Runde 269: KONFLUENZ - Zonen hoeherer Zeitrahmen (Order Block, OB+Strukturbruch, OB+FVG, FVG, Support/Resistance und ihre
# INVERTIERTEN Versionen = Breaker / IFVG / S-R-Flip) -> Einstieg auf 1m/5m (Limit an der Zone, LTF-Strukturbruch MSS, LTF-IFVG). Richtung mit/gegen.
ALTER = {60: 3 * 1440, 240: 10 * 1440, 1440: 30 * 1440}
@numba.njit
def ob_zonen(o, h, l, c, atr, kd, art):
    n = len(c); I = []; D = []; LO = []; HI = []; swh = np.nan; swl = np.nan
    for j in range(5, n - 1):
        if h[j - 2] > h[j - 3] and h[j - 2] > h[j - 4] and h[j - 2] > h[j - 1] and h[j - 2] > h[j]: swh = h[j - 2]
        if l[j - 2] < l[j - 3] and l[j - 2] < l[j - 4] and l[j - 2] < l[j - 1] and l[j - 2] < l[j]: swl = l[j - 2]
        a = atr[j - 1]
        if not (a > 0): continue
        for dd in (1, -1):
            if dd * (c[j] - o[j]) < kd * a: continue
            ob = -1
            for q in range(j - 1, max(j - 6, 0), -1):
                if dd * (c[q] - o[q]) < 0: ob = q; break
            if ob < 0 or (dd == 1 and c[j] <= h[ob]) or (dd == -1 and c[j] >= l[ob]): continue
            if art == 1 and not ((dd == 1 and c[j] > swh) or (dd == -1 and c[j] < swl)): continue
            fert = j
            if art == 2:
                if not ((dd == 1 and l[j + 1] > h[j - 1]) or (dd == -1 and h[j + 1] < l[j - 1])): continue
                fert = j + 1
            I.append(fert); D.append(dd); LO.append(l[ob]); HI.append(h[ob])
    return np.array(I, np.int64), np.array(D, np.int64), np.array(LO), np.array(HI)
@numba.njit
def sr_zonen(h, l, atr, tol):
    n = len(h); I = []; D = []; LO = []; HI = []; PH = np.full(n, np.nan); PL = np.full(n, np.nan)
    for j in range(4, n):
        a = atr[j - 1]
        if not (a > 0): continue
        if h[j - 2] > h[j - 3] and h[j - 2] > h[j - 4] and h[j - 2] > h[j - 1] and h[j - 2] > h[j]:
            p = h[j - 2]; PH[j - 2] = p
            for q in range(max(0, j - 52), j - 4):
                if PH[q] == PH[q] and abs(PH[q] - p) <= tol * a:
                    I.append(j); D.append(-1); LO.append(min(p, PH[q]) - 0.1 * a); HI.append(max(p, PH[q]) + 0.1 * a); break
        if l[j - 2] < l[j - 3] and l[j - 2] < l[j - 4] and l[j - 2] < l[j - 1] and l[j - 2] < l[j]:
            p = l[j - 2]; PL[j - 2] = p
            for q in range(max(0, j - 52), j - 4):
                if PL[q] == PL[q] and abs(PL[q] - p) <= tol * a:
                    I.append(j); D.append(1); LO.append(min(p, PL[q]) - 0.1 * a); HI.append(max(p, PL[q]) + 0.1 * a); break
    return np.array(I, np.int64), np.array(D, np.int64), np.array(LO), np.array(HI)
def invertieren(Z, alter):
    out = []
    for r in Z.itertuples():
        seg = C[r.s:min(r.s + alter, len(C))]; br = np.flatnonzero(seg < r.lo) if r.d == 1 else np.flatnonzero(seg > r.hi)
        if len(br): out.append((r.s + br[0] + 1, -r.d, r.lo, r.hi))
    return pd.DataFrame(out, columns=["s", "d", "lo", "hi"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

# ---- Runde 270: neue Kandidaten aus r269 exakt nachrechnen (mit Ausstiegszeit und Tages-Tief) und zum MNQ-Plan hinzufuegen
LTF = {tf: ltf_arrays(tf) for tf in (1, 5)}
def kandidat(htfm, art_fn, modus, ltf, rth):
    idx, end, h, l, c = htf(htfm); o = O[idx]
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).rolling(14).mean().to_numpy()
    Z = art_fn(idx, end, h, l, c, o, atr); Z = Z[(Z.s < len(O)) & (Z.hi - Z.lo >= 1.0)]
    li, le, lo2, lh, ll, lc, m2k = LTF[ltf]
    out, ein, sls = zonen_lauf(O, H, L, C, MI, Z.s.to_numpy(np.int64), Z.d.to_numpy(np.int64), Z.lo.to_numpy(), Z.hi.to_numpy(), ALTER[htfm], modus, li, le, lo2, lh, ll, lc, m2k, rth, 0.0)
    rows = []; dz = Z.d.to_numpy()
    for z in np.flatnonzero(ein >= 0):
        ei = ein[z]; dr = int(dz[z]); sl = sls[z]; e = O[ei] + dr * TK; worst = 0.0; j = ei
        while j < len(O):
            if MI[j] == 960 or (j > ei and MI[j] > 960 and MI[j - 1] < 960): x = O[j] - dr * TK; break
            if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): x = (min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * TK; break
            worst = min(worst, ((L[j] if dr == 1 else H[j]) - e) * dr * PVc - FEEc); j += 1
        else: continue
        u = (x - e) * dr * PVc - FEEc; ses = pd.Timestamp(DT[ei]) + pd.Timedelta(days=1 if MI[ei] >= 1080 else 0)
        while ses.weekday() >= 5: ses += pd.Timedelta(days=1)
        m_ein = int(MI[ei]) - (1440 if MI[ei] >= 1080 else 0)
        rows.append((ses.strftime("%Y-%m-%d"), m_ein, int(MI[j]), dr, u, -min(worst, u)))
    return rows
def breaker(idx, end, h, l, c, o, atr):
    zi, zd, lo_, hi_ = ob_zonen(o, h, l, c, atr, 1.5, 0); Z = pd.DataFrame(dict(s=end[zi], d=zd, lo=lo_, hi=hi_)); return invertieren(Z[Z.s < len(O)], ALTER[240])
def ifvg_tag(idx, end, h, l, c, o, atr):
    fz = [(end[i], 1, h[i - 2], l[i]) for i in range(2, len(idx)) if end[i] < len(O) and l[i] > h[i - 2]] + [(end[i], -1, h[i], l[i - 2]) for i in range(2, len(idx)) if end[i] < len(O) and h[i] < l[i - 2]]
    return invertieren(pd.DataFrame(fz, columns=["s", "d", "lo", "hi"]).sort_values("s"), ALTER[1440])
NEUK = {"B4 (4h-Breaker -> 5m-MSS, 24h)": kandidat(240, breaker, 1, 5, 0), "I24 (Tages-IFVG -> 1m-IFVG, 24h)": kandidat(1440, ifvg_tag, 2, 1, 0)}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for k, v in NEUK.items():
    u = np.array([x[4] for x in v]); y = np.array([x[0][:4] for x in v]); print(f"{k}: N {len(u)}, PF {pf(u):.2f}, Summe {u.sum():+,.0f} $ | " + " ".join(f"{j}:{pf(u[y == j]):.2f}" for j in sorted(set(y))), flush=True)
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
P_ = PAR["50K"]; BASIS = dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1)
def plan(zus, ohne_I=False):
    rows = []
    for s_, q in BASIS.items():
        if ohne_I and s_ == "I": continue
        if s_ in ("P", "L"): rr = trades(s_, SP if s_ == "P" else SL, q[0], q[1], q[2], s_)
        elif s_ == "C": rr = trades("C", SC, q, 0, 0, "C")
        elif s_ == "B": rr = gen_B(q)
        elif s_ == "I": rr = gen_I(q)
        else: rr = [(a, b, c_, d_, e_, f * q, g_ * q) for (a, b, c_, d_, e_, f, g_) in EXA[s_]]
        if s_ in ("B", "C"): rr = [x for x in rr if x[1] not in NW]
        rows += rr
    for k in zus: rows += [(k[:3], dt, a, b, dr, u, mae) for dt, a, b, dr, u, mae in NEUK[k]]
    return konto_ex(rows)
def zeile(nm, zus, ohne_I=False):
    p, t, skip = plan(zus, ohne_I); nl, ml, pl_ = bew(p, t, lern_st, P_); nt, mt, pt = bew(p, t, test_st, P_); eq = np.cumsum(p)
    print(f"{nm:55s} PF {pf(p[p != 0]):.2f} 5J {p.sum():+9,.0f} $ MaxDD {(eq - np.maximum.accumulate(eq)).min():7,.0f} | " + " ".join(f"{y}:{pf(p[(TA >= y) & (TA < str(int(y) + 1))][p[(TA >= y) & (TA < str(int(y) + 1))] != 0]):.2f}" for y in ("2022", "2023", "2024", "2025", "2026")) +
          f" | Lernen {ml:.0f} T/{pl_:.0%}/{nl:,.0f} $ | TEST {mt:.0f} T/{pt:.0%}/{nt:,.0f} $", flush=True)
print()
zeile("BASIS Sitzungsplan", [])
K1, K2 = list(NEUK)
zeile("+ " + K1, [K1]); zeile("I durch I24 ersetzt", [K2], ohne_I=True); zeile("+ B4 und I durch I24 ersetzt", [K1, K2], ohne_I=True)
