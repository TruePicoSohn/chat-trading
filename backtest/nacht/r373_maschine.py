@numba.njit
def maschine_t(px, ts, box_t, zz, em, rr, z_st, tm, tk, ft, t_ende):
    be_st = 0; richt = 1; best = 0.0
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I); out = np.empty((nb + 5, NF)); k = 0
    trend = 0; prev = 0; pos = 0; tr_e = 0; e = 0.0; stp = 0.0; tgt = 0.0; lim = np.nan; ld = 0; ref = 0.0; j = 0
    hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan; alter = 0; npb = 0; ia = 0; i_in = 0; f_alter = 0.0; f_npb = 0.0; f_bein = 0.0; f_rsi = 0.0; f_er = 0.0
    ring = np.zeros(30, np.int64); nring = 0
    f = ft * TK
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if tm == 2:
                if (p - best) * pos > 0: best = p
                ns = best - pos * tk * box
                if (ns - stp) * pos > 0: stp = ns
            if be_st > 0 and (p - e) * pos >= be_st * box and (e + pos * TK - stp) * pos > 0: stp = e + pos * TK
            ex = np.nan; art = 0
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): ex = (min(p, stp) if pos == 1 else max(p, stp)) - pos * TK; art = 2
            elif (pos == 1 and p >= tgt + f) or (pos == -1 and p <= tgt - f): ex = tgt; art = 1
            elif ts[i] >= t_ende: ex = p - pos * TK; art = 4
            if art > 0:
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = art
                out[k, 8] = f_alter; out[k, 9] = f_npb; out[k, 10] = f_bein; out[k, 11] = f_rsi; out[k, 12] = f_er; k += 1; pos = 0
        elif not np.isnan(lim) and ts[i] < t_ende:
            if (ld == 1 and p <= lim - f) or (ld == -1 and p >= lim + f):
                tr_e = ld; pos = ld * richt; e = lim; i_in = i; lim = np.nan
                sw = (sl_ - TK) if ld == 1 else (sh + TK)
                dist = max((e - sw) * ld, 2 * TK)
                stp = e - pos * dist
                if tm > 0: tgt = e + pos * 1e9
                elif z_st > 0: tgt = e + pos * z_st * box
                else: tgt = e + pos * max((ref - e) * ld, box)
                best = e
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; hoch = max(hoch, p); tief = min(tief, p)
            ring[nring % 30] = d; nring += 1
            if p <= hoch - zz * box and hoch > -1e17 and (np.isnan(sh) or hoch != sh):
                sh = hoch; tief = p
                if tm == 1 and pos == -1 and sh + TK < stp: stp = sh + TK
            if p >= tief + zz * box and tief < 1e17 and (np.isnan(sl_) or tief != sl_):
                sl_ = tief; hoch = p
                if tm == 1 and pos == 1 and sl_ - TK > stp: stp = sl_ - TK
            alt = trend
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if trend != alt: alter = 0; npb = 0
            else: alter += 1
            if pos != 0 and trend != tr_e:
                ex = p - pos * TK
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = 3
                out[k, 8] = f_alter; out[k, 9] = f_npb; out[k, 10] = f_bein; out[k, 11] = f_rsi; out[k, 12] = f_er; k += 1; pos = 0
            if pos == 0:
                if d == trend or trend == 0: lim = np.nan
                elif d == -trend and prev == trend:
                    npb += 1
                    if trend == 1 and np.isnan(sl_): lim = np.nan
                    elif trend == -1 and np.isnan(sh): lim = np.nan
                    else:
                        ref = hoch if trend == 1 else tief
                        lo_leg = sl_ if trend == 1 else sh
                        if em == 0: lim = p - trend * TK
                        elif em == 2: lim = ref - trend * rr * box
                        else: lim = ref - trend * rr * abs(ref - lo_leg)
                        if (trend == 1 and lim >= p) or (trend == -1 and lim <= p): lim = p - trend * TK
                        lim = np.round(lim / TK) * TK; ld = trend; ia = i
                        m = min(nring, 14); up = 0
                        for q in range(m): up += ring[(nring - 1 - q) % 30] == 1
                        m30 = min(nring, 30); sm = 0
                        for q in range(m30): sm += ring[(nring - 1 - q) % 30]
                        f_alter = alter; f_npb = npb; f_bein = abs(ref - lo_leg) / box
                        f_rsi = (up / m * 100.0) if trend == 1 else ((m - up) / m * 100.0)
                        f_er = sm * trend / max(m30, 1)
            prev = d; j += 1
    return out[:k]
