# Runde 429 (Nutzer: "2 Stunden weitersuchen"): LIMIT-FABRIK - der einzige bisher echte Hebel (Limit-Einstieg im Ruecksetzer) systematisch auf 1-Min-MNQ.
#   Umfeld (Richtung): EMA20>EMA60 & C>VWAP | C>EMA60 | 30-Min-Momentum | frisches 30-Min-Hoch/Tief in den letzten 5 Kerzen; Sitzung: alle | Asien+London | NY.
#   Limit: k x ATR unter/ueber Schluss (0,5/1/1,5/2) | am VWAP | an EMA20 | am 5-/10-Min-Tief bzw. -Hoch. Order zieht mit neuen Signalen nach, gueltig V Kerzen.
#   Fuellung 1 Tick durch (bzw. Eroeffnung bei Luecke), Ziel Limit 1 Tick durch, Stop +1 Tick, Doppeltreffer -> Stop, Ziel erst ab Folgekerze. 0,5 Pkt Gebuehr.
#   3-Teil-Pruefung (55/20/25 %% der Tage) + Zufalls-Eichung (Kerzen je Tag gemischt).
import sys, itertools; _s = open("nacht/r428_grosssuche.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def sim_limit(O, H, L, C, tag, rich, lim, V, ziel_d, stop_d, tmax):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); k = 0; pos = 0; e = 0.0; s = 0.0; z = 0.0; ti = 0
    pd_ = 0; pl = 0.0; pbis = 0; pz = 0.0; ps = 0.0
    for i in range(1, n):
        neu_tag = tag[i] != tag[i - 1]
        if neu_tag: pd_ = 0
        if pos == 0 and rich[i - 1] != 0 and not neu_tag and lim[i - 1] > 0 and ziel_d[i - 1] > 0:
            pd_ = rich[i - 1]; pl = lim[i - 1]; pbis = i + V; pz = ziel_d[i - 1]; ps = stop_d[i - 1]
        if pos == 0 and pd_ != 0:
            if i >= pbis: pd_ = 0
            elif (pd_ == 1 and L[i] <= pl - TK) or (pd_ == -1 and H[i] >= pl + TK):
                pos = pd_; e = min(O[i], pl) if pos == 1 else max(O[i], pl); z = e + pos * pz; s = e - pos * ps; ti = i; pd_ = 0
                if (pos == 1 and L[i] <= s) or (pos == -1 and H[i] >= s):
                    res[k] = (s - pos * TK - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
                continue
        if pos != 0:
            ende = i + 1 >= n or tag[i + 1] != tag[i]
            if (pos == 1 and L[i] <= s) or (pos == -1 and H[i] >= s):
                x = (min(O[i], s) if pos == 1 else max(O[i], s)) - pos * TK; res[k] = (x - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif (pos == 1 and H[i] >= z + TK) or (pos == -1 and L[i] <= z - TK):
                res[k] = (z - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif i - ti >= tmax or ende:
                res[k] = (C[i] - pos * TK - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
    return res[:k] - 0.5, rt[:k]
def kontexte(B):
    O, H, L, C, V, tod, tag, vwap = (B[k] for k in ("O", "H", "L", "C", "V", "tod", "tag", "vwap")); tag = tag.astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    s = pd.Series(C); e20 = s.groupby(tag).transform(lambda x: x.ewm(span=20, adjust=False).mean()).to_numpy(); e60 = s.groupby(tag).transform(lambda x: x.ewm(span=60, adjust=False).mean()).to_numpy()
    r30 = C - np.r_[np.full(30, np.nan), C[:-30]]; r30[np.r_[np.ones(30, bool), tag[30:] != tag[:-30]]] = np.nan
    h30 = rolling_tag(H, 30, "max", tag); l30 = rolling_tag(L, 30, "min", tag)
    frisch_h = pd.Series((H >= h30).astype(float)).groupby(tag).transform(lambda x: x.rolling(5, min_periods=1).max()).to_numpy() > 0
    frisch_l = pd.Series((L <= l30).astype(float)).groupby(tag).transform(lambda x: x.rolling(5, min_periods=1).max()).to_numpy() > 0
    t = tod % 1440; sess = {"alle": np.ones(len(C), bool), "Asien+London": (t >= 1080) | (t < 570), "NY": (t >= 570) & (t < 960)}
    with np.errstate(invalid="ignore"):
        K = {"EMA-Trend+VWAP": np.where((e20 > e60) & (C > vwap), 1, np.where((e20 < e60) & (C < vwap), -1, 0)), "ueber/unter EMA60": np.where(C > e60, 1, np.where(C < e60, -1, 0)),
             "30-Min-Momentum": np.where(r30 > 0, 1, np.where(r30 < 0, -1, 0)), "frisches 30-Min-Extrem": np.where(frisch_h & ~frisch_l, 1, np.where(frisch_l & ~frisch_h, -1, 0))}
    l5 = rolling_tag(L, 5, "min", tag); h5 = rolling_tag(H, 5, "max", tag); l10 = rolling_tag(L, 10, "min", tag); h10 = rolling_tag(H, 10, "max", tag)
    def plaetze(d):
        P = {f"{k_} ATR": C - d * k_ * atr for k_ in (0.5, 1.0, 1.5, 2.0)}
        P["VWAP"] = vwap; P["EMA20"] = e20; P["5-Min-Extrem"] = np.where(d == 1, l5, h5); P["10-Min-Extrem"] = np.where(d == 1, l10, h10)
        return P
    return K, sess, plaetze, atr
def fabrik(B, name):
    tag = B["tag"].astype(np.int64); O, H, L, C = B["O"], B["H"], B["L"], B["C"]; K, sess, plaetze, atr = kontexte(B); tage = np.unique(tag); nT = len(tage)
    g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n2 = np.sum((tage >= g1) & (tage < g2)); n3 = np.sum(tage >= g2); rows = []; zahl = 0
    for (kn, kv), (sn, sv) in itertools.product(K.items(), sess.items()):
        d = np.where(sv, kv, 0).astype(np.int64); P = plaetze(d)
        for pn, pv in P.items():
            ok = (d == 1) & (pv < C) | (d == -1) & (pv > C); dd = np.where(ok, d, 0).astype(np.int64); lim = np.nan_to_num(pv)
            for Vb, m, sm, tm in itertools.product((5, 15), (0.5, 1.0, 2.0), (1.0, 2.0, 3.0), (30, 120)):
                zahl += 1; r, t = sim_limit(O, H, L, C, tag, dd, lim, Vb, atr * m, atr * sm, tm); v = r * 2.0
                a1 = v[t < g1]
                if len(a1) < n1: continue
                p1 = pf(a1)
                if p1 < 1.2: continue
                a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
                rows.append((kn, sn, pn, Vb, m, sm, tm, len(a1) / n1, (a1 > 0).mean(), p1, pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["Umfeld", "Sitzung", "Limit", "gueltig", "Ziel_ATR", "Stop_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "PnL3_Tag"])
    f = R[(R.PF2 >= 1.2)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {zahl} Varianten | Teil 1 (PF >= 1,2, >= 1/Tag): {len(R)} | bester PF1 {R.PF1.max() if len(R) else 0:.2f} | Teil 2 bestaetigt: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1: {(top.PF3 > 1).mean():.0%} | PF3 >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    B = balken(); print(f"MNQ 1-Min: {len(B['O'])} Kerzen", flush=True)
    R, top = fabrik(B, "MNQ ECHT"); R.to_csv("nacht/r429_kandidaten.csv", index=False); pd.set_option("display.width", 250)
    if len(top): print(top.round(2).to_string(index=False), flush=True)
    for z in range(2): fabrik(mischen(B, np.random.default_rng(200 + z)), f"MNQ ZUFALL {z + 1}")
