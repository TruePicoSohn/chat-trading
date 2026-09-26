import numba, numpy as np
TICK = 0.25
@numba.njit(cache=True)
def tag_sim_bar(tm, px, trend_min, trend_v, orb_a, orb_b, ein_ende, ende, tf_ms, max_n, tmin, crv, tr_start, tr_off, max_risk):
    n = len(tm); res = []
    oH = -1e18; oL = 1e18; hat = False
    for i in range(n):
        if tm[i] >= orb_a and tm[i] < orb_b:
            hat = True; oH = max(oH, px[i]); oL = min(oL, px[i])
    if not hat: return res
    pos = 0; e = 0.0; best = 0.0; aktiv = False; t_e = 0; anz = 0; stp0 = 0.0; ziel = 0.0
    i = 0; k = 0
    while i < n and tm[i] < orb_b: i += 1
    while i < n:
        t = tm[i]; p = px[i]
        if t >= ende:
            if pos != 0: res.append((t_e, t, pos, e, p - pos * TICK)); pos = 0
            break
        if pos != 0:
            if crv > 0 and pos * (p - ziel) >= TICK:
                res.append((t_e, t, pos, e, ziel)); pos = 0
            else:
                if tr_start > 0:
                    if not aktiv and pos * (p - e) >= tr_start: aktiv = True; best = p
                    elif aktiv:
                        if pos == 1: best = max(best, p)
                        else: best = min(best, p)
                stp = stp0
                if aktiv:
                    if pos == 1: stp = max(stp, best - tr_off)
                    else: stp = min(stp, best + tr_off)
                if pos * (p - stp) <= 0:
                    pv_ = px[i - 1] if i > 0 else p
                    fill = (stp if pos * (pv_ - stp) > 0 else p) - pos * TICK
                    res.append((t_e, t, pos, e, fill)); pos = 0
        if pos == 0 and anz < max_n and t < ein_ende and i + 1 < n and (tm[i + 1] // tf_ms) != (t // tf_ms) and tm[i + 1] < ende:
            d = 0
            if p > oH: d = 1
            elif p < oL: d = -1
            if d != 0 and tmin > 0:
                while k + 1 < len(trend_min) and trend_min[k + 1] <= t // 60000: k += 1
                if d * trend_v[k] < tmin: d = 0
            if d != 0:
                e = px[i + 1] + d * TICK
                stp0 = (oL - TICK) if d == 1 else (oH + TICK)
                risk = d * (e - stp0)
                if risk <= max_risk:                 # wie Pine: Trade auslassen, wenn Stop zu weit; zaehlt trotzdem als Trade des Tages
                    ziel = e + d * crv * risk
                    pos = d; best = e; aktiv = False; t_e = tm[i + 1]
                anz += 1
        i += 1
    return res

