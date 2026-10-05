# Runde 437: GENETISCHE PROGRAMMIERUNG, GROSS + ROBUST. Lehre aus r435/r436: GP findet Zufallsspitzen (Teil-1-Fitness ueber einen Block).
#   Neu: Fitness = (min PF ueber DREI Zeitbloecke von Teil 1, gedeckelt 4) - 1) x Wurzel(Trades), jeder Block >= 4 Trades/Tag.
#   Mehr Bausteine: EMA20/60-Abstand, RSI14, Vortageshoch/-tief-Abstand, Nachthoch/-tief (Asien+London) in NY, Minuten seit Tageshoch/-tief, Serie gleichfarbiger Kerzen.
#   12 Inseln x 300 x 40 Generationen (echt) vs. 12 Inseln (je Tag gemischte Kerzen). Bewertung: beste 20 je Insel -> Teil 2 -> Endtest Teil 3.
import sys; _s = open("nacht/r435_genetik.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def merkmale_plus(B, t_utc):
    X, atr = merkmale(B, t_utc); O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64); a = np.where(atr > 0, atr, np.nan); s = pd.Series(C)
    e20 = s.groupby(tag).transform(lambda x: x.ewm(span=20, adjust=False).mean()).to_numpy(); e60 = s.groupby(tag).transform(lambda x: x.ewm(span=60, adjust=False).mean()).to_numpy()
    X["ema20_ab"] = (C - e20) / a; X["ema60_ab"] = (C - e60) / a
    dC = np.diff(C, prepend=C[0]); up = pd.Series(np.maximum(dC, 0)).groupby(tag).transform(lambda x: x.ewm(alpha=1 / 14, adjust=False).mean()).to_numpy()
    dn = pd.Series(np.maximum(-dC, 0)).groupby(tag).transform(lambda x: x.ewm(alpha=1 / 14, adjust=False).mean()).to_numpy(); X["rsi14"] = 100 - 100 / (1 + up / np.maximum(dn, 1e-9))
    dh = pd.Series(H).groupby(tag).max(); dl = pd.Series(L).groupby(tag).min(); vh = dh.shift(1).reindex(tag).to_numpy(); vl = dl.shift(1).reindex(tag).to_numpy()
    X["vortag_hoch_ab"] = (vh - C) / a; X["vortag_tief_ab"] = (C - vl) / a
    nacht = tod < 570; nh = pd.Series(np.where(nacht, H, np.nan)).groupby(tag).transform("max").to_numpy(); nl = pd.Series(np.where(nacht, L, np.nan)).groupby(tag).transform("min").to_numpy()
    X["nacht_hoch_ab"] = np.where(nacht, np.nan, (nh - C) / a); X["nacht_tief_ab"] = np.where(nacht, np.nan, (C - nl) / a)
    hh = pd.Series(H).groupby(tag).cummax().to_numpy(); ll = pd.Series(L).groupby(tag).cummin().to_numpy(); i = np.arange(len(C))
    lh = pd.Series(np.where(H >= hh, i, np.nan)).groupby(tag).ffill().to_numpy(); lw = pd.Series(np.where(L <= ll, i, np.nan)).groupby(tag).ffill().to_numpy()
    X["min_seit_hoch"] = i - lh; X["min_seit_tief"] = i - lw
    farbe = np.sign(C - O); ser = np.zeros(len(C))
    for j in range(1, len(C)): ser[j] = ser[j - 1] + farbe[j] if (tag[j] == tag[j - 1] and farbe[j] != 0 and np.sign(ser[j - 1]) in (0, farbe[j])) else farbe[j]
    X["serie"] = ser
    return X.astype(np.float32), atr
def vorbereiten2(B, t_utc):
    X, atr = merkmale_plus(B, t_utc); names = list(X.columns); X = X.to_numpy(np.float32); tag = B["tag"].astype(np.int64); tod = B["tod"]
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; i1 = np.searchsorted(tag, g1); i2 = np.searchsorted(tag, g2)
    Q = np.nanquantile(X[:i1], np.arange(1, 100) / 100, axis=0).T.astype(np.float32); sess = np.vstack([np.ones(len(tod), bool), tod < 570, (tod >= 570) & (tod < 960)])
    t1 = tage[tage < g1]; bl = [np.searchsorted(tag, t1[int(len(t1) * q)]) for q in (0, 1 / 3, 2 / 3)] + [i1]; nb = [len(np.unique(tag[bl[k]:bl[k + 1]])) for k in range(3)]
    return dict(X=X, names=names, Q=Q, atr=atr, O=B["O"], H=B["H"], L=B["L"], C=B["C"], tag=tag, sess=sess, i1=i1, i2=i2, bl=bl, nb=nb,
                n1=np.sum(tage < g1), n2=np.sum((tage >= g1) & (tage < g2)), n3=np.sum(tage >= g2))
def fitness(ind):
    ps = []; n = 0
    for k in range(3):
        v = handel(ind, G["bl"][k], G["bl"][k + 1])
        if len(v) < 4 * G["nb"][k]: return -1e9, 0.0
        ps.append(min(pf(v), 4)); n += len(v)
    return (min(ps) - 1) * np.sqrt(n), float(np.mean(ps))
def insel(seed):
    rng = random.Random(seed); p = G["X"].shape[1]; N = 300; pop = [zufalls_ind(rng, p) for _ in range(N)]; cache = {}
    def fit(i):
        k = repr(i)
        if k not in cache: cache[k] = fitness(i)
        return cache[k]
    for gen in range(40):
        sc = [fit(i)[0] for i in pop]; ordn = np.argsort(sc)[::-1]; neu = [pop[j] for j in ordn[:30]]
        while len(neu) < N:
            t1 = max(rng.sample(range(N), 3), key=lambda j: sc[j]); t2 = max(rng.sample(range(N), 3), key=lambda j: sc[j])
            c = kreuzen(pop[t1], pop[t2], rng) if rng.random() < 0.6 else dict(pop[t1])
            if rng.random() < 0.7: c = mutieren(c, rng, p)
            neu.append(c)
        pop = neu
    best = [kv for kv in sorted(cache.items(), key=lambda kv: -kv[1][0]) if kv[1][0] > -1e8][:20]; out = []
    for k, (f, p1) in best:
        ind = eval(k); v1 = handel(ind, 0, G["i1"]); v2 = handel(ind, G["i1"], G["i2"]); v3 = handel(ind, G["i2"], len(G["O"]))
        out.append((seed, f, pf(v1), p1, len(v1) / G["n1"], pf(v2), pf(v3), len(v3) / G["n3"], v3.sum() / G["n3"], beschreiben(ind)))
    return out
def lauf2(B, t_utc, name, seeds):
    global G; G = vorbereiten2(B, t_utc)
    with mp.Pool(3) as pool: res = [r for rr in pool.imap(insel, seeds) for r in rr]
    R = pd.DataFrame(res, columns=["Insel", "Fitness", "PF1", "PF1_Blockmittel", "T1_Tag", "PF2", "PF3", "T3_Tag", "USD3_Tag", "Regel"])
    s = R[R.PF2 >= 1.2]
    print(f"\n=== {name}: {len(seeds)} Inseln x 40 Gen. x 300 | {len(R)} beste Regeln ===\n  Teil 1 PF Median {R.PF1.median():.2f} | Teil 2 Median {R.PF2.median():.2f} | Endtest Median {R.PF3.median():.2f}, Anteil > 1 {(R.PF3 > 1).mean():.0%}, "
          f">= 1,5: {(R.PF3 >= 1.5).sum()}, >= 4: {(R.PF3 >= 4).sum()} | nach Teil-2-Filter (PF2 >= 1,2): {len(s)} Regeln, Endtest Median {s.PF3.median() if len(s) else float('nan'):.2f}, Anteil > 1 {(s.PF3 > 1).mean() if len(s) else 0:.0%}", flush=True)
    return R
if __name__ == "__main__":
    pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 220); B = balken(); t = utc_minute(B)
    R = lauf2(B, t, "ECHT", list(range(101, 113))); R.to_csv("nacht/r437_genetik.csv", index=False)
    print(R.sort_values("PF2", ascending=False).head(15).round(2).to_string(index=False), flush=True)
    Z = lauf2(mischen(B, np.random.default_rng(437)), t, "ZUFALL (Kerzen je Tag gemischt)", list(range(201, 213))); Z.to_csv("nacht/r437_genetik_zufall.csv", index=False)
