import numpy as np
from numba import njit
@njit
def sim2(O, H, L, T, p_net, p_atr, frei, ej, eein, edir, estop, eziel, es, prio, aktiv, korb, lab, slatr, vorrang, tick, pv, fee):
    n = len(O); pos = 0; cur = -1; ein = 0.0; stp = 0.0; tp = 0.0; risk = 0.0; sperr = -99.0; t0 = 0; p = 0; ne = len(ej)
    out = []
    for j in range(n):
        w = 0
        if korb and frei[j] and not np.isnan(p_atr[j]) and p_net[j] >= lab: w = 1
        if p_net[j] != sperr: sperr = -99.0
        # bestes Ereignis dieser Minute
        while p < ne and ej[p] < j: p += 1
        best = -1; q = p
        while q < ne and ej[q] == j:
            if aktiv[es[q]] and (best < 0 or prio[es[q]] < prio[es[best]]): best = q
            q += 1
        # Ausstieg zur Eroeffnung
        if pos != 0:
            raus = (not frei[j]) or (cur == 99 and w != pos)
            if best >= 0 and frei[j] and (cur == 99 or (vorrang and prio[es[best]] < prio[cur])): raus = True
            if raus:
                px = O[j] - pos * tick
                out.append((t0, T[j], cur, pos, ((px - ein) * pos * pv - fee) / (risk * pv), risk)); pos = 0
        # Einstieg
        if pos == 0 and frei[j]:
            if best >= 0:
                pos = edir[best]; cur = es[best]; ein = eein[best]; risk = estop[best]
                stp = ein - pos * risk; tp = ein + pos * eziel[best] if eziel[best] > 0 else 1e12 * pos; t0 = T[j]
            elif w != 0 and sperr == -99.0:
                pos = w; cur = 99; ein = O[j] + pos * tick; risk = slatr * p_atr[j]
                stp = ein - pos * risk; tp = 1e12 * pos; t0 = T[j]
        # Stop / Ziel
        if pos != 0:
            if (pos > 0 and L[j] <= stp) or (pos < 0 and H[j] >= stp):
                px = min(O[j], stp) - tick if pos > 0 else max(O[j], stp) + tick
                out.append((t0, T[j], cur, pos, ((px - ein) * pos * pv - fee) / (risk * pv), risk))
                if cur == 99: sperr = p_net[j]
                pos = 0
            elif (pos > 0 and H[j] >= tp + tick) or (pos < 0 and L[j] <= tp - tick):
                out.append((t0, T[j], cur, pos, ((tp - ein) * pos * pv - fee) / (risk * pv), risk)); pos = 0
    return out

