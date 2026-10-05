# Runde 435 (Nutzer: "keine Regeln - du sagst wo es lang geht"): GENETISCHE PROGRAMMIERUNG - die Maschine erfindet Regeln selbst (nie zuvor hier benutzt).
#   Individuum = 1-4 Bedingungen (Merkmal > / < Quantil-Schwelle aus Teil 1) + Richtung + Sitzung + Einstieg (Markt naechste Kerze | Limit k ATR, V Kerzen gueltig)
#   + Stop/Ziel (ATR) + max. Haltezeit. Merkmale wie r432 (Renditen 1..60, Delta, Volumen, VWAP, Tageshoch/-tief, Kerzenform, Uhrzeit, Wochentag, BTC/ETH-z, MNQ-z).
#   Fitness NUR auf Teil 1 (55 %% der Tage): (PF-1) x Wurzel(Trades), nur bei >= 2 Trades/Tag. Population 240, 35 Generationen, Turnier, Kreuzung, Mutation, Elite.
#   Danach: beste 20 verschiedene Individuen je Insel -> Teil 2 (20 %%) und Endtest Teil 3 (25 %%). Eichung: gleiche Evolution auf je Tag gemischten Kerzen.
import sys, random; _s = open("nacht/r432_ki_entscheidet.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s2 = open("nacht/r429_limit_fabrik.py").read(); exec(_s2[_s2.index("@numba.njit\ndef sim_limit"):_s2.index("def kontexte")])
import multiprocessing as mp
STOP = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0); ZIEL = (0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0); ZEIT = (5, 15, 30, 60, 120, 240); LIMK = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0); GUELT = (3, 10)
G = {}
def vorbereiten(B, t_utc):
    X, atr = merkmale(B, t_utc); names = list(X.columns); X = X.to_numpy(np.float32); tag = B["tag"].astype(np.int64); tod = B["tod"]
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; i1 = np.searchsorted(tag, g1); i2 = np.searchsorted(tag, g2)
    Q = np.nanquantile(X[:i1], np.arange(1, 100) / 100, axis=0).T.astype(np.float32)            # Schwellen nur aus Teil 1
    sess = np.vstack([np.ones(len(tod), bool), tod < 570, (tod >= 570) & (tod < 960)])
    return dict(X=X, names=names, Q=Q, atr=atr, O=B["O"], H=B["H"], L=B["L"], C=B["C"], tag=tag, sess=sess, i1=i1, i2=i2, n1=np.sum(tage < g1), n2=np.sum((tage >= g1) & (tage < g2)), n3=np.sum(tage >= g2))
def zufalls_ind(rng, p):
    return dict(conds=[(rng.randrange(p), rng.choice((1, -1)), rng.randrange(5, 94)) for _ in range(rng.randint(1, 3))], d=rng.choice((1, -1)), s=rng.randrange(3),
                lk=rng.randrange(len(LIMK)), v=rng.randrange(2), st=rng.randrange(len(STOP)), zi=rng.randrange(len(ZIEL)), ze=rng.randrange(len(ZEIT)))
def mutieren(ind, rng, p):
    ind = dict(ind); ind["conds"] = list(ind["conds"]); r = rng.random()
    if r < 0.35:
        k = rng.randrange(len(ind["conds"])); f, op, q = ind["conds"][k]; ind["conds"][k] = (f, op, min(98, max(0, q + rng.randint(-8, 8))))
    elif r < 0.45: k = rng.randrange(len(ind["conds"])); f, op, q = ind["conds"][k]; ind["conds"][k] = (rng.randrange(p), op, q)
    elif r < 0.55 and len(ind["conds"]) < 4: ind["conds"].append((rng.randrange(p), rng.choice((1, -1)), rng.randrange(5, 94)))
    elif r < 0.62 and len(ind["conds"]) > 1: ind["conds"].pop(rng.randrange(len(ind["conds"])))
    else:
        key = rng.choice(("d", "s", "lk", "v", "st", "zi", "ze")); n = {"d": None, "s": 3, "lk": len(LIMK), "v": 2, "st": len(STOP), "zi": len(ZIEL), "ze": len(ZEIT)}[key]
        ind[key] = -ind["d"] if key == "d" else rng.randrange(n)
    return ind
def kreuzen(a, b, rng):
    c = {k: (a[k] if rng.random() < 0.5 else b[k]) for k in a if k != "conds"}; pool = a["conds"] + b["conds"]; rng.shuffle(pool)
    c["conds"] = pool[:rng.randint(1, min(4, len(pool)))]; return c
def handel(ind, lo, hi):
    X, Q, atr = G["X"], G["Q"], G["atr"]; m = G["sess"][ind["s"], lo:hi].copy()
    for f, op, q in ind["conds"]:
        x = X[lo:hi, f]; m &= (x > Q[f, q]) if op == 1 else (x < Q[f, q])
    sig = np.where(m, ind["d"], 0).astype(np.int64); a = atr[lo:hi]; O, H, L, C, tag = (G[k][lo:hi] for k in ("O", "H", "L", "C", "tag"))
    if LIMK[ind["lk"]] == 0.0: r, t = sim2(O, H, L, C, tag, sig, a * STOP[ind["st"]], a * ZIEL[ind["zi"]], ZEIT[ind["ze"]], TK, 0.5)
    else: r, t = sim_limit(O, H, L, C, tag, sig, np.where(m, C - ind["d"] * LIMK[ind["lk"]] * a, 0.0), GUELT[ind["v"]], a * ZIEL[ind["zi"]], a * STOP[ind["st"]], ZEIT[ind["ze"]])
    return r * 2.0
def fitness(ind):
    v = handel(ind, 0, G["i1"])
    if len(v) < 2 * G["n1"]: return -1e9, 0.0
    p = pf(v); return (min(p, 5) - 1) * np.sqrt(len(v)), p
def insel(seed):
    rng = random.Random(seed); p = G["X"].shape[1]; pop = [zufalls_ind(rng, p) for _ in range(240)]; cache = {}
    def fit(i):
        k = repr(i)
        if k not in cache: cache[k] = fitness(i)
        return cache[k]
    for gen in range(35):
        sc = [fit(i)[0] for i in pop]; ordn = np.argsort(sc)[::-1]; elite = [pop[j] for j in ordn[:24]]; neu = list(elite)
        while len(neu) < 240:
            t1 = max(rng.sample(range(240), 3), key=lambda j: sc[j]); t2 = max(rng.sample(range(240), 3), key=lambda j: sc[j])
            c = kreuzen(pop[t1], pop[t2], rng) if rng.random() < 0.6 else dict(pop[t1])
            if rng.random() < 0.7: c = mutieren(c, rng, p)
            neu.append(c)
        pop = neu
    best = sorted(cache.items(), key=lambda kv: -kv[1][0])[:20]; out = []
    for k, (f, p1) in best:
        ind = eval(k); v2 = handel(ind, G["i1"], G["i2"]); v3 = handel(ind, G["i2"], len(G["O"]))
        out.append((seed, f, p1, len(handel(ind, 0, G["i1"])) / G["n1"], pf(v2), pf(v3), len(v3) / G["n3"], v3.sum() / G["n3"], beschreiben(ind)))
    return out
def beschreiben(ind):
    n = G["names"]; c = " UND ".join(f"{n[f]} {'>' if op == 1 else '<'} Q{q + 1}" for f, op, q in ind["conds"])
    return f"{'LONG' if ind['d'] == 1 else 'SHORT'} [{('alle', 'Asien+London', 'NY')[ind['s']]}] wenn {c} | {'Markt' if LIMK[ind['lk']] == 0 else f'Limit {LIMK[ind[chr(108) + chr(107)]]} ATR'} | Stop {STOP[ind['st']]} Ziel {ZIEL[ind['zi']]} ATR, {ZEIT[ind['ze']]} Min"
def lauf(B, t_utc, name, seeds):
    global G; G = vorbereiten(B, t_utc)
    with mp.Pool(3) as pool: res = [r for rr in pool.map(insel, seeds) for r in rr]
    R = pd.DataFrame(res, columns=["Insel", "Fitness", "PF1", "T1_Tag", "PF2", "PF3", "T3_Tag", "USD3_Tag", "Regel"])
    print(f"\n=== {name}: {len(seeds)} Inseln x 35 Generationen x 240 | beste 20 je Insel ===\n  Teil 1 PF Median {R.PF1.median():.2f} (max {R.PF1.max():.2f}) | Teil 2 Median {R.PF2.median():.2f} | "
          f"Endtest Teil 3 Median {R.PF3.median():.2f}, Anteil > 1: {(R.PF3 > 1).mean():.0%}, PF3 >= 1,5: {(R.PF3 >= 1.5).sum()}, PF3 >= 4: {(R.PF3 >= 4).sum()} | "
          f"Teil 2 & 3 >= 1,2: {((R.PF2 >= 1.2) & (R.PF3 >= 1.2)).sum()} von {len(R)}", flush=True)
    return R
if __name__ == "__main__":
    pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 200); B = balken(); t = utc_minute(B)
    R = lauf(B, t, "ECHT", [1, 2, 3, 4, 5, 6]); R.to_csv("nacht/r435_genetik.csv", index=False)
    print(R.sort_values("PF2", ascending=False).head(15).round(2).to_string(index=False), flush=True)
    Z = lauf(mischen(B, np.random.default_rng(435)), t, "ZUFALL (Kerzen je Tag gemischt)", [11, 12, 13, 14, 15, 16])
