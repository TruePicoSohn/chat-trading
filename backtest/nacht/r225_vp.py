# Volumenprofil der Vorsitzung (HL-Verteilung je 1m-Kerze, 1-Punkt-Stufen): POC, VAH, VAL (70 %), fuer RTH-Sitzung und Globex-Sitzung.
import numpy as np, numba
@numba.njit
def profil(h, l, v, schritt):
    lo = np.floor(l.min() / schritt) * schritt; n = int((h.max() - lo) / schritt) + 1; vol = np.zeros(n)
    for i in range(len(h)):
        a = int((l[i] - lo) / schritt); b = int((h[i] - lo) / schritt); k = b - a + 1
        for q in range(a, b + 1): vol[q] += v[i] / k
    p = int(np.argmax(vol)); ziel = 0.7 * vol.sum(); s = vol[p]; a = p; b = p
    while s < ziel and (a > 0 or b < n - 1):
        va = vol[a - 1] if a > 0 else -1.0; vb = vol[b + 1] if b < n - 1 else -1.0
        if vb >= va: b += 1; s += vb
        else: a -= 1; s += va
    return lo + p * schritt, lo + b * schritt, lo + a * schritt
def vp_levels(SES, NS, H, L, V, maske):
    POC = np.full(NS, np.nan); VAH = np.full(NS, np.nan); VAL = np.full(NS, np.nan)
    st = np.flatnonzero(np.r_[True, SES[1:] != SES[:-1]]); en = np.r_[st[1:], len(SES)]
    for a, b in zip(st, en):
        m = maske[a:b]
        if m.sum() < 100: continue
        POC[SES[a]], VAH[SES[a]], VAL[SES[a]] = profil(H[a:b][m], L[a:b][m], V[a:b][m].astype(np.float64), 1.0)
    sh = lambda x: np.r_[np.nan, x[:-1]]
    # RTH-Profil: letzte Sitzung mit RTH-Daten; Globex: direkte Vorsitzung
    return POC, VAH, VAL
