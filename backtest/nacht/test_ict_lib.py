# Testprogramm fuer nacht/ict_lib.py (Ausfuehrung + LuxAlgo-Nachbau + Malaysian SnR). Aufruf: python3 nacht/test_ict_lib.py
#  T1 Handgerechnete Mini-Szenarien fuer sim() (Fuellung 1 Tick durch, Kerzenpfad, Stop/Ziel, Luecken, 15:55, Tageswechsel, Belegung, max/Tag)
#  T2 Unabhaengig geschriebener Referenz-Simulator (reines Python) gegen sim() auf echten Setups -> muss identisch sein
#  T3 Kein Blick in die Zukunft: lux() und msnr() auf abgeschnittenen Daten == volle Daten (bis zum Schnitt)
#  T4 FVG-Erkennung gegen unabhaengige pandas-Rechnung
#  T5 Zufalls-Einstiege: Erwartung muss ~ -Kosten sein (sonst ist die Maschine schief)
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
import ict_lib as I
fehler = 0
def pruefe(name, ist, soll, tol=1e-9):
    global fehler
    ok = (np.isnan(ist) and np.isnan(soll)) if (isinstance(soll, float) and np.isnan(soll)) else abs(ist - soll) <= tol
    print(f"  {'OK ' if ok else 'FEHLER'} {name}: ist {ist}, soll {soll}")
    if not ok: fehler += 1

# ---------------------------------------------------------------- T1
print("T1 Mini-Szenarien sim()")
def lauf(bars, setups, mi0=600, tage=None, kost=1.74):
    O, H, L, C = (np.array([b[i] for b in bars], float) for i in range(4))
    n = len(O); MI = np.arange(mi0, mi0 + n).astype(np.int64); TAG = np.zeros(n, np.int64) if tage is None else np.array(tage, np.int64)
    pl, dr, typ, ent, stp, rr, ab = (np.array([s[i] for s in setups]) for i in range(7))
    return I.sim(pl.astype(np.int64), dr.astype(np.int64), typ.astype(np.int64), ent.astype(float), stp.astype(float), rr.astype(float), ab.astype(np.int64),
                 O, H, L, C, MI, TAG, kost)
# a) Long-Limit 100, Stop 95, Ziel 2R=110. Kerze1 O101 H101.5 L99.5 -> Pfad O->H->L, fuellt bei 100; Kerze2 O100 H111 L99.8 -> O->L->H -> Ziel
b = [(102, 103, 101, 102), (101, 101.5, 99.5, 100), (100, 111, 99.8, 110), (110, 110, 110, 110)]
out, fi, ex = lauf(b, [(0, 1, 0, 100, 95, 2, 10)])
pruefe("a mit (Ziel)", out[0, 0], 10 - 1.74); pruefe("a gegen (Stop 105)", out[0, 1], -5 - 1.74); pruefe("a Fuellkerze", fi[0], 1)
# b) nur Beruehrung (L = 100) -> keine Fuellung; L = 99.75 (genau 1 Tick) -> Fuellung
out, fi, ex = lauf([(102, 103, 101, 102), (101, 101.5, 100.0, 100.5), (100.5, 101, 100.2, 100.5)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("b Beruehrung ohne Fuellung", float(fi[0]), -1.0)
out, fi, ex = lauf([(102, 103, 101, 102), (101, 101.5, 99.75, 100.5), (100.5, 101, 100.2, 100.5)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("b 1 Tick durch -> gefuellt", float(fi[0]), 1.0)
# c) Fuellkerze faellt durch den Stop: O101 H101.2 L94 C96 -> O->H->L: Fuellung 100, dann 94 -> Stop 95
out, fi, ex = lauf([(102, 103, 101, 102), (101, 101.2, 94, 96), (96, 96, 96, 96)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("c mit Stop in Fuellkerze", out[0, 0], -5 - 1.74)
pruefe("c gegen (Short 100, Ziel 90 nicht erreicht, raus am Datenende = Tageswechsel-Logik?)", np.isnan(out[0, 1]) * 1.0, 1.0)
# c2) Hoch VOR der Fuellung darf den Gegen-Stop NICHT ausloesen: O105 H106 L99 C99.5 -> O->H->L (H 106 vor Fuellung bei 100)
out, fi, ex = lauf([(102, 103, 101, 102), (105, 106, 99, 99.5), (99.5, 99.5, 89, 89)], [(0, 1, 0, 100, 95, 1, 10)])
pruefe("c2 gegen: Hoch vor Fuellung zaehlt nicht, Ziel 95 in Kerze 2", out[0, 1], 5 - 1.74); pruefe("c2 mit: Stop 95 in Kerze 2", out[0, 0], -5 - 1.74)
# d) 15:55 -> Ausstieg zur Eroeffnung der 15:55-Kerze
out, fi, ex = lauf([(102, 103, 101, 102), (100.2, 100.3, 99.5, 100), (101, 102, 100.5, 101.5), (103, 103, 103, 103)], [(0, 1, 0, 100, 95, 3, 10)], mi0=952)
pruefe("d Zeitausstieg 15:55 zu O=103", out[0, 0], 3 - 1.74)
# e) Tageswechsel (fehlende Nachmittagsminuten) -> Ausstieg zum letzten Schluss des Tages
out, fi, ex = lauf([(102, 103, 101, 102), (100.2, 100.3, 99.5, 100), (101, 102, 100.5, 101.5), (120, 121, 119, 120)], [(0, 1, 0, 100, 95, 3, 10)], tage=[0, 0, 0, 1])
pruefe("e Tageswechsel -> C=101.5", out[0, 0], 1.5 - 1.74)
# f) Luecke durch den Stop zur Eroeffnung -> Ausstieg zum Eroeffnungskurs
out, fi, ex = lauf([(102, 103, 101, 102), (100.2, 100.3, 99.5, 100), (94, 94.5, 93, 94)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("f Luecke unter Stop -> 94", out[0, 0], -6 - 1.74)
# g) Markt-Einstieg zur Eroeffnung der Platzierungskerze
out, fi, ex = lauf([(100, 100.5, 99.5, 100), (100, 106, 99.9, 105)], [(0, 1, 1, 0, 95, 1, 10)])
pruefe("g Markt long 100, Ziel 105", out[0, 0], 5 - 1.74)
# h) Belegung: zweites Setup waehrend offener Position wird ignoriert, drittes nach Ausstieg genommen
b = [(100, 100.5, 99.5, 100), (100, 100.5, 99.8, 100.2), (100.2, 106, 100, 105), (105, 105.5, 104.5, 105), (105, 111, 104.8, 110)]
out, fi, ex = lauf(b, [(0, 1, 1, 0, 95, 1, 10), (1, 1, 1, 0, 95, 1, 10), (3, 1, 1, 0, 100, 1, 10)])
pruefe("h Setup 2 ignoriert", float(fi[1]), -1.0); pruefe("h Setup 3 genommen", float(fi[2]), 3.0); pruefe("h Setup 3 Ziel 110", out[2, 0], 5 - 1.74)
# i) max. 3 Trades je Tag
b = [(100, 100, 100, 100)]
for k in range(5): b += [(100, 100.2, 99.9, 100), (100, 106, 99.9, 105)]
st = [(1 + 2 * k, 1, 1, 0, 95, 1, 10) for k in range(5)]
out, fi, ex = lauf(b, st)
pruefe("i nur 3 Trades je Tag", float((fi >= 0).sum()), 3.0)
# j) Eroeffnung schon durch das Limit -> Fuellung zur (besseren) Eroeffnung 99, R = 4
out, fi, ex = lauf([(102, 103, 101, 102), (99, 99.5, 98.8, 99.2), (99.2, 107.5, 99.1, 107)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("j Fuellung 99, Ziel 107", out[0, 0], 8 - 1.74)
# k) Eroeffnung unter dem Stop -> sofort raus, nur Kosten
out, fi, ex = lauf([(102, 103, 101, 102), (94, 94.5, 93, 94), (94, 94, 94, 94)], [(0, 1, 0, 100, 95, 2, 10)])
pruefe("k Luecke durch Stop bei Fuellung", out[0, 0], -1.74)
# l) Short-Limit symmetrisch zu a)
b = [(98, 99, 97, 98), (99, 100.5, 98.5, 100), (100, 100.2, 89, 90), (90, 90, 90, 90)]
out, fi, ex = lauf(b, [(0, -1, 0, 100, 105, 2, 10)])
pruefe("l Short mit (Ziel 90)", out[0, 0], 10 - 1.74); pruefe("l Short gegen (Long-Stop 95)", out[0, 1], -5 - 1.74)

# ---------------------------------------------------------------- Daten fuer T2-T5
D = I.lade_daten()
O, H, L, C, MI, TAG, JAHR = D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], D["JAHR"]

# ---------------------------------------------------------------- T2 Referenz-Simulator
print("T2 Referenz-Simulator (reines Python) gegen sim()")
def ref_sim(setups, kost=1.74):
    """Absichtlich anders geschrieben: Pfad als Liste, Ereignisse per Schleife ueber Pfadpunkte."""
    erg = []; frei = 0; tag = None; anz = 0
    def pfad(k):
        return [O[k], L[k], H[k], C[k]] if O[k] - L[k] <= H[k] - O[k] else [O[k], H[k], L[k], C[k]]
    def erster_treffer(punkte, d, stop, ziel):
        for a, b in zip(punkte[:-1], punkte[1:]):
            if d == 1 and b < a and b <= stop: return stop
            if d == 1 and b > a and ziel and b >= ziel: return ziel
            if d == -1 and b > a and b >= stop: return stop
            if d == -1 and b < a and ziel and b <= ziel: return ziel
        return None
    for (p, d, typ, lim, sl, rr, ab) in setups:
        r = [np.nan, np.nan, -1]
        if p >= len(O) or p < frei: erg.append(r); continue
        if TAG[p] != tag: tag = TAG[p]; anz = 0
        if anz >= 3 or MI[p] >= 955: erg.append(r); continue
        j = None
        if typ == 1: j, e, rest = p, O[p], pfad(p)
        else:
            for k in range(p, min(ab, len(O))):
                if TAG[k] != TAG[p] or MI[k] >= 955: break
                if (d == 1 and O[k] <= lim - 0.25) or (d == -1 and O[k] >= lim + 0.25): j, e, rest = k, O[k], pfad(k); break
                pk = pfad(k); hit = None
                for q in range(1, 4):
                    a, b = pk[q - 1], pk[q]
                    if d == 1 and a > lim - 0.25 >= b: hit = q; break
                    if d == -1 and a < lim + 0.25 <= b: hit = q; break
                if hit is not None: j, e, rest = k, lim, [lim] + pk[hit:]; break
        if j is None: erg.append(r); continue
        R = (e - sl) * d
        if R > 150 or 0 < R < 4: erg.append(r); continue
        anz += 1; r[2] = j
        for v, dd in ((0, d), (1, -d)):
            if R <= 0: r[v] = -kost; ex = j
            else:
                stop = e - dd * R; ziel = e + dd * rr * R if rr > 0 else 0.0
                x = erster_treffer(rest, dd, stop, ziel); ex = j
                if x is not None: r[v] = (x - e) * dd - kost
                else:
                    letzte = j
                    for k in range(j + 1, len(O)):
                        if TAG[k] != TAG[j]: r[v] = (C[letzte] - e) * dd - kost; ex = letzte; break
                        if MI[k] >= 955: r[v] = (O[k] - e) * dd - kost; ex = k; break
                        if (dd == 1 and O[k] <= stop) or (dd == -1 and O[k] >= stop): r[v] = (O[k] - e) * dd - kost; ex = k; break
                        if ziel and ((dd == 1 and O[k] >= ziel) or (dd == -1 and O[k] <= ziel)): r[v] = (ziel - e) * dd - kost; ex = k; break
                        x = erster_treffer(pfad(k), dd, stop, ziel)
                        if x is not None: r[v] = (x - e) * dd - kost; ex = k; break
                        letzte = k
            if v == 0: frei = ex + 1
        erg.append(r)
    return np.array(erg, float)
rng = np.random.default_rng(3)
idx = np.sort(rng.choice(np.flatnonzero((MI >= 570) & (MI < 900) & (D["WT"] < 5)), 4000, replace=False))
dr = rng.choice([-1, 1], len(idx)); typ = rng.choice([0, 1], len(idx)); dist = rng.uniform(2, 40, len(idx))
lim = np.where(typ == 0, C[idx - 1] - dr * rng.uniform(0, 15, len(idx)), 0.0); ref = np.where(typ == 0, lim, C[idx - 1])
sl = ref - dr * dist; rr = rng.choice([0.0, 1.0, 2.0, 3.0], len(idx)); ab = idx + rng.integers(1, 120, len(idx))
S = list(zip(idx, dr, typ, lim, sl, rr, ab))
out, fi, ex = I.sim(idx.astype(np.int64), dr.astype(np.int64), typ.astype(np.int64), lim, sl, rr, ab.astype(np.int64), O, H, L, C, MI, TAG, 1.74)
R_ = ref_sim(S)
gleich_fi = np.array_equal(fi, R_[:, 2].astype(int))
d0 = np.nanmax(np.abs(out[:, 0] - R_[:, 0])) if np.isfinite(out[:, 0]).any() else 0; d1 = np.nanmax(np.abs(out[:, 1] - R_[:, 1]))
nan_gleich = np.array_equal(np.isnan(out), np.isnan(R_[:, :2]))
print(f"  {'OK ' if gleich_fi and nan_gleich and d0 < 1e-9 and d1 < 1e-9 else 'FEHLER'} 4.000 Zufalls-Setups: Fuellungen gleich {gleich_fi}, NaN gleich {nan_gleich}, "
      f"max. Abweichung mit {d0:.2e} / gegen {d1:.2e} (gefuellt {int((fi >= 0).sum())})")
if not (gleich_fi and nan_gleich and d0 < 1e-9 and d1 < 1e-9): fehler += 1

# ---------------------------------------------------------------- T3 kein Blick in die Zukunft
print("T3 Abschneide-Test (lux auf 1m- und 5m-Kerzen, msnr 4h)")
for tf in (1, 5):
    o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); full = I.lux(o, h, l, c)
    for T in rng.integers(len(c) // 3, len(c) - 10, 3):
        tr = I.lux(o[:T], h[:T], l[:T], c[:T]); ok = True
        for a_, b_ in zip(full[:17], tr[:17]):
            if not np.array_equal(a_[:T], b_, equal_nan=True): ok = False
        m = full[17] < T
        for a_, b_ in zip(full[17:], tr[17:]):
            if not np.array_equal(a_[m], b_, equal_nan=True): ok = False
        print(f"  {'OK ' if ok else 'FEHLER'} lux {tf}m Schnitt bei Kerze {T}")
        fehler += 0 if ok else 1
o4, h4, l4, c4, i04, e4, atr4 = I.htf_kerzen(D, 240); full = I.msnr(o4, h4, l4, c4, e4, atr4, H, L, C, 120)
for Tm in rng.integers(len(C) // 3, len(C) - 5000, 2):
    D2 = {k: (v[:Tm] if isinstance(v, np.ndarray) else v) for k, v in D.items()}
    o2, h2, l2, c2, i02, e2, a2 = I.htf_kerzen(D2, 240); tr = I.msnr(o2, h2, l2, c2, e2, a2, D2["H"], D2["L"], D2["C"], 120)
    grenze = i02[-1]                                             # Minuten vor der letzten (unvollstaendigen) 4h-Kerze
    m_full = full[0] < grenze; m_tr = tr[0] < grenze
    ok = all(np.array_equal(full[q][m_full], tr[q][m_tr], equal_nan=True) for q in range(5))
    ok &= all(np.array_equal(full[q][:grenze], tr[q][:grenze], equal_nan=True) for q in range(5, 9))
    print(f"  {'OK ' if ok else 'FEHLER'} msnr 4h Schnitt bei Minute {Tm}"); fehler += 0 if ok else 1

# ---------------------------------------------------------------- T4 FVG gegen pandas
print("T4 FVG-Erkennung gegen unabhaengige pandas-Rechnung (5m)")
o, h, l, c, i0, i1 = I.tf_kerzen(D, 5); X = I.lux(o, h, l, c)
s = pd.DataFrame({"o": o, "h": h, "l": l, "c": c}); body = (s.c - s.o).abs(); mb = body.rolling(5).mean()
lb = ((s.h - s[["o", "c"]].max(axis=1)) < body * 0.36) & ((s[["o", "c"]].min(axis=1) - s.l) < body * 0.36)
up = (body > mb) & lb & (s.c > s.o); dn = (body > mb) & lb & (s.c < s.o)
fu = (up.shift(1, fill_value=False) & (s.l > s.h.shift(2))).to_numpy(); fd = (dn.shift(1, fill_value=False) & (s.h < s.l.shift(2))).to_numpy()
ok = np.array_equal(fu, np.isfinite(X[3])) and np.array_equal(fd, np.isfinite(X[5]))
print(f"  {'OK ' if ok else 'FEHLER'} bull. FVG {fu.sum()} / {np.isfinite(X[3]).sum()}, bear. FVG {fd.sum()} / {np.isfinite(X[5]).sum()}"); fehler += 0 if ok else 1

# ---------------------------------------------------------------- T5 Zufalls-Einstiege
print("T5 Zufalls-Einstiege (Markt, R 10 Pkt, Ziel 1R/2R, 09:30-15:00): Erwartung ~ -1,74 Pkt")
for rr_ in (1.0, 2.0):
    idx = np.sort(rng.choice(np.flatnonzero((MI >= 570) & (MI < 900) & (D["WT"] < 5)), 60000, replace=False))
    dr = rng.choice([-1, 1], len(idx)); sl = O[idx] - dr * 10.0
    out, fi, ex = I.sim(idx.astype(np.int64), dr.astype(np.int64), np.ones(len(idx), np.int64), np.zeros(len(idx)), sl, np.full(len(idx), rr_), idx + 1,
                        O, H, L, C, MI, TAG, 1.74)
    x = out[fi >= 0, 0]; x = x[np.isfinite(x)]; se = x.std() / np.sqrt(len(x))
    print(f"  Ziel {rr_:g}R: N {len(x)}, Mittel {x.mean():+.2f} Pkt (+-{2 * se:.2f}), brutto {x.mean() + 1.74:+.2f}")
    if abs(x.mean() + 1.74) > 3 * se + 0.3: fehler += 1; print("  FEHLER: Zufall weicht zu stark von -Kosten ab")
print(f"\nERGEBNIS: {fehler} Fehler")
