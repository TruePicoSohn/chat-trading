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
        neck = h[a:b + 1].max(); base = min(l[a], l[b]); hoehe = neck - base
        if hoehe < 1.5 * atr[b]: continue
        tri = k >= 2 and 5 <= a - pl[k - 2] <= 60 and abs(l[pl[k - 2]] - l[b]) <= tol(b)
        j = ausbruch(b + P, lambda x: neck, 1, ende=base)
        if j is not None: add("Dreifachboden" if tri else "Doppelboden", j, 1, c[j] - base + tick, neck + hoehe - c[j])
    for k in range(1, len(ph)):
        a, b = ph[k - 1], ph[k]
        if not (5 <= b - a <= 60) or np.isnan(atr[b]) or abs(h[a] - h[b]) > tol(b): continue
        neck = l[a:b + 1].min(); top = max(h[a], h[b]); hoehe = top - neck
        if hoehe < 1.5 * atr[b]: continue
        tri = k >= 2 and 5 <= a - ph[k - 2] <= 60 and abs(h[ph[k - 2]] - h[b]) <= tol(b)
        j = ausbruch(b + P, lambda x: neck, -1, ende=top)
        if j is not None: add("Dreifachtop" if tri else "Doppeltop", j, -1, top - c[j] + tick, c[j] - (neck - hoehe))
    # --- Kopf-Schulter (3 Pivot-Hochs: Kopf hoechster, Schultern aehnlich) und umgekehrt
    for k in range(2, len(ph)):
        s1, kp, s2 = ph[k - 2], ph[k - 1], ph[k]
        if not (s2 - s1 <= 80) or np.isnan(atr[s2]): continue
        if h[kp] > h[s1] and h[kp] > h[s2] and abs(h[s1] - h[s2]) <= 0.5 * (h[kp] - min(h[s1], h[s2]) + 1e-9) + tol(s2):
            neck = min(l[s1:kp + 1].min(), l[kp:s2 + 1].min()); hoehe = h[kp] - neck
            if hoehe < 1.5 * atr[s2]: continue
            j = ausbruch(s2 + P, lambda x: neck, -1, ende=h[s2])
            if j is not None: add("Kopf-Schulter", j, -1, h[s2] - c[j] + tick, c[j] - (neck - hoehe))
    for k in range(2, len(pl)):
        s1, kp, s2 = pl[k - 2], pl[k - 1], pl[k]
        if not (s2 - s1 <= 80) or np.isnan(atr[s2]): continue
        if l[kp] < l[s1] and l[kp] < l[s2] and abs(l[s1] - l[s2]) <= 0.5 * (max(l[s1], l[s2]) - l[kp] + 1e-9) + tol(s2):
            neck = max(h[s1:kp + 1].max(), h[kp:s2 + 1].max()); hoehe = neck - l[kp]
            if hoehe < 1.5 * atr[s2]: continue
            j = ausbruch(s2 + P, lambda x: neck, 1, ende=l[s2])
            if j is not None: add("Umgekehrte Kopf-Schulter", j, 1, c[j] - l[s2] + tick, neck + hoehe - c[j])
    # --- Dreiecke / Keile / Flaggen aus den letzten 2 Pivot-Hochs und 2 Pivot-Tiefs
    ph_a = np.array(ph); pl_a = np.array(pl)
    for b2 in ph:
        ih = np.searchsorted(ph_a, b2);
        if ih < 1: continue
        b1 = ph_a[ih - 1]; lows = pl_a[(pl_a > b1 - 40) & (pl_a < b2 + P)]
        if len(lows) < 2 or b2 - b1 > 60 or np.isnan(atr[b2]): continue
        a1, a2 = lows[-2], lows[-1]; start = max(b2, a2) + P
        if start >= n: continue
        sH = (h[b2] - h[b1]) / (b2 - b1); sL = (l[a2] - l[a1]) / max(a2 - a1, 1); A = atr[b2]
        oben = lambda x, b1=b1, sH=sH: h[b1] + sH * (x - b1); unten = lambda x, a1=a1, sL=sL: l[a1] + sL * (x - a1)
        hoehe = max(h[b1], h[b2]) - min(l[a1], l[a2])
        if hoehe < 1.5 * A: continue
        flachH = abs(h[b2] - h[b1]) <= 0.3 * A; flachL = abs(l[a2] - l[a1]) <= 0.3 * A
        vor = c[max(min(b1, a1) - 20, 0)]; trend = np.sign(c[min(b1, a1)] - vor); impuls = abs(c[min(b1, a1)] - vor) >= 3 * A
        name = None; d = 0
        if flachH and sL > 0: name, d = "Aufsteigendes Dreieck", 1
        elif flachL and sH < 0: name, d = "Absteigendes Dreieck", -1
        elif sH < 0 and sL > 0: name, d = ("Symmetrisches Dreieck bullisch", 1) if trend > 0 else ("Symmetrisches Dreieck baerisch", -1)
        elif sH < 0 and sL < 0 and sH < sL: name, d = "Fallender Keil", 1                       # beide fallend, zusammenlaufend
        elif sH > 0 and sL > 0 and sL > sH: name, d = "Steigender Keil", -1
        elif sH < 0 and sL < 0 and impuls and trend > 0: name, d = "Bullische Flagge", 1
        elif sH > 0 and sL > 0 and impuls and trend < 0: name, d = "Baerische Flagge", -1
        if name is None: continue
        j = ausbruch(start, oben if d == 1 else unten, d, ende=(min(l[a1], l[a2]) if d == 1 else max(h[b1], h[b2])))
        if j is None: continue
        st = (c[j] - l[a2] + tick) if d == 1 else (h[b2] - c[j] + tick)
        add(name, j, d, st, hoehe)
    return {k: v for k, v in F.items()}
