# Chartformationen (Bild: Dreiecke, Keile, Flaggen, Doppel-/Dreifach-Boden/-Top, Kopf-Schulter) mechanisch ueber Pivot-Hochs/-Tiefs (P Kerzen links/rechts).
# formationen(o,h,l,c,tick) -> {Name: Liste (idx_einstieg, richtung, stop_abstand, ziel_abstand)}; Einstieg = erster Schluss jenseits der Linie
# (nach Bestaetigung des letzten Pivots), hoechstens 30 Kerzen danach. Ziel = Musterhoehe (Measured Move).
import numpy as np, pandas as pd
def pivots(h, l, P=3):
    n = len(h); ph = [i for i in range(P, n - P) if h[i] == h[i - P:i + P + 1].max()]; pl = [i for i in range(P, n - P) if l[i] == l[i - P:i + P + 1].min()]
    return ph, pl
def formationen(o, h, l, c, tick, P=3, maxw=30):
    n = len(c); pc = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    ph, pl = pivots(h, l, P); F = {}
    def add(name, j, d, st, zi):
        if st > 0 and zi > 0: F.setdefault(name, []).append((j, d, st, zi))
    PUNKTE = {}
    def ausbruch(start, linie, d, ende=None):     # erster Schluss jenseits der Linie (Funktion des Index) ab 'start'
        for j in range(start, min(start + maxw, n)):
            if ende is not None and ((d == 1 and l[j] < ende) or (d == -1 and h[j] > ende)): return None
            if (d == 1 and c[j] > linie(j)) or (d == -1 and c[j] < linie(j)): return j
        return None
    tol = lambda i: 0.3 * atr[i]
    # --- Doppel-/Dreifach-Boden und -Top
    for k in range(1, len(pl)):
        a, b = pl[k - 1], pl[k]
        if not (5 <= b - a <= 60) or np.isnan(atr[b]) or abs(l[a] - l[b]) > tol(b): continue
        if c[max(a - 20, 0)] - l[a] < 2 * atr[b]: continue   # vorher Abwaertstrend
        neck = h[a:b + 1].max(); base = min(l[a], l[b]); hoehe = neck - base
        if hoehe < 1.5 * atr[b]: continue
        tri = k >= 2 and 5 <= a - pl[k - 2] <= 60 and abs(l[pl[k - 2]] - l[b]) <= tol(b)
        j = ausbruch(b + P, lambda x: neck, 1, ende=base)
        if j is not None: add("Dreifachboden" if tri else "Doppelboden", j, 1, c[j] - base + tick, neck + hoehe - c[j])
    for k in range(1, len(ph)):
        a, b = ph[k - 1], ph[k]
        if not (5 <= b - a <= 60) or np.isnan(atr[b]) or abs(h[a] - h[b]) > tol(b): continue
        if h[a] - c[max(a - 20, 0)] < 2 * atr[b]: continue   # vorher Aufwaertstrend
        neck = l[a:b + 1].min(); top = max(h[a], h[b]); hoehe = top - neck
        if hoehe < 1.5 * atr[b]: continue
        tri = k >= 2 and 5 <= a - ph[k - 2] <= 60 and abs(h[ph[k - 2]] - h[b]) <= tol(b)
        j = ausbruch(b + P, lambda x: neck, -1, ende=top)
        if j is not None: add("Dreifachtop" if tri else "Doppeltop", j, -1, top - c[j] + tick, c[j] - (neck - hoehe))
    # --- Kopf-Schulter (3 Pivot-Hochs: Kopf hoechster, Schultern aehnlich) und umgekehrt
    for k in range(2, len(ph)):
        s1, kp, s2 = ph[k - 2], ph[k - 1], ph[k]
        if not (s2 - s1 <= 80) or np.isnan(atr[s2]): continue
        if h[s1] - c[max(s1 - 20, 0)] >= 2 * atr[s2] and h[kp] > h[s1] and h[kp] > h[s2] and abs(h[s1] - h[s2]) <= 0.5 * (h[kp] - min(h[s1], h[s2]) + 1e-9) + tol(s2):
            t1 = s1 + int(np.argmin(l[s1:kp + 1])); t2 = kp + int(np.argmin(l[kp:s2 + 1])); sl_ = (l[t2] - l[t1]) / max(t2 - t1, 1)
            neckf = lambda x, t1=t1, sl_=sl_: l[t1] + sl_ * (x - t1); hoehe = h[kp] - neckf(kp)
            if hoehe < 1.5 * atr[s2]: continue
            j = ausbruch(s2 + P, neckf, -1, ende=h[s2])
            if j is not None: add("Kopf-Schulter", j, -1, h[s2] - c[j] + tick, c[j] - (neckf(j) - hoehe))
    for k in range(2, len(pl)):
        s1, kp, s2 = pl[k - 2], pl[k - 1], pl[k]
        if not (s2 - s1 <= 80) or np.isnan(atr[s2]): continue
        if c[max(s1 - 20, 0)] - l[s1] >= 2 * atr[s2] and l[kp] < l[s1] and l[kp] < l[s2] and abs(l[s1] - l[s2]) <= 0.5 * (max(l[s1], l[s2]) - l[kp] + 1e-9) + tol(s2):
            t1 = s1 + int(np.argmax(h[s1:kp + 1])); t2 = kp + int(np.argmax(h[kp:s2 + 1])); sl_ = (h[t2] - h[t1]) / max(t2 - t1, 1)
            neckf = lambda x, t1=t1, sl_=sl_: h[t1] + sl_ * (x - t1); hoehe = neckf(kp) - l[kp]
            if hoehe < 1.5 * atr[s2]: continue
            j = ausbruch(s2 + P, neckf, 1, ende=l[s2])
            if j is not None: add("Umgekehrte Kopf-Schulter", j, 1, c[j] - l[s2] + tick, neckf(j) + hoehe - c[j])
    # --- Dreiecke / Keile / Flaggen aus den letzten 2 Pivot-Hochs und 2 Pivot-Tiefs
    ph_a = np.array(ph); pl_a = np.array(pl)
    for b2 in ph:
        ih = np.searchsorted(ph_a, b2);
        if ih < 1: continue
        b1 = ph_a[ih - 1]; lows = pl_a[(pl_a > b1 - 10) & (pl_a < b2 + P)]
        if len(lows) < 2 or b2 - b1 > 60 or np.isnan(atr[b2]): continue
        a1, a2 = lows[-2], lows[-1]; start = max(b2, a2) + P
        if start >= n: continue
        sH = (h[b2] - h[b1]) / (b2 - b1); sL = (l[a2] - l[a1]) / max(a2 - a1, 1); A = atr[b2]
        oben = lambda x, b1=b1, sH=sH: h[b1] + sH * (x - b1); unten = lambda x, a1=a1, sL=sL: l[a1] + sL * (x - a1)
        hoehe = max(h[b1], h[b2]) - min(l[a1], l[a2])
        if hoehe < 1.5 * A: continue
        flachH = abs(h[b2] - h[b1]) <= 0.3 * A; flachL = abs(l[a2] - l[a1]) <= 0.3 * A
        x0 = min(b1, a1); x1 = max(b2, a2); xs = np.arange(x0, x1 + 1)
        if not (np.all(c[xs] <= oben(xs) + 0.2 * A) and np.all(c[xs] >= unten(xs) - 0.2 * A)): continue   # Kurs muss im Muster geblieben sein
        if oben(start) <= unten(start): continue                                                             # Linien schon gekreuzt
        vor = c[max(x0 - 20, 0)]; trend = np.sign(c[x0] - vor); stange = abs(c[x0] - vor); impuls = stange >= 3 * A
        name = None; d = 0; ziel = hoehe
        if impuls and trend > 0 and sH < 0 and sL < 0 and hoehe <= 0.6 * stange: name, d, ziel = "Bullische Flagge", 1, stange   # Flagge vor Keil pruefen
        elif impuls and trend < 0 and sH > 0 and sL > 0 and hoehe <= 0.6 * stange: name, d, ziel = "Baerische Flagge", -1, stange
        elif flachH and sL > 0: name, d = "Aufsteigendes Dreieck", 1
        elif flachL and sH < 0: name, d = "Absteigendes Dreieck", -1
        elif sH < 0 and sL > 0: name, d = "Symmetrisches Dreieck", 0                            # Richtung = tatsaechlicher Ausbruch
        elif sH < 0 and sL < 0 and sH < sL: name, d = "Fallender Keil", 1
        elif sH > 0 and sL > 0 and sL > sH: name, d = "Steigender Keil", -1
        if name is None: continue
        oben_ende = max(h[b1], h[b2]); unten_ende = min(l[a1], l[a2]); j = None
        for x in range(start, min(start + maxw, n)):
            if c[x] > oben(x) and d in (0, 1): j, d = x, 1; break
            if c[x] < unten(x) and d in (0, -1): j, d = x, -1; break
            if (d == 1 and l[x] < unten_ende) or (d == -1 and h[x] > oben_ende): break
        if j is None or oben(j) - unten(j) < 0.5 * A: continue   # Ausbruch muss vor der Spitze liegen
        st = (c[j] - l[a2] + tick) if d == 1 else (h[b2] - c[j] + tick)
        add(name + (" (bullisch)" if d == 1 and name.startswith("Sym") else " (baerisch)" if name.startswith("Sym") else ""), j, d, st, ziel)
        PUNKTE.setdefault(name, []).append((b1, b2, a1, a2, j, d))
    formationen.punkte = PUNKTE
    return {k: v for k, v in F.items()}
