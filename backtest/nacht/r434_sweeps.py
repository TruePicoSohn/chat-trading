# Runde 434 (Nutzer: "such nach allem - du sagst wo es lang geht"): FUSSABDRUECKE GROSSER AUFTRAEGE in den MNQ-Ticks (nie zuvor untersucht).
#   Sweep = aggressive Order, die in DERSELBEN Millisekunde >= N Preisstufen frisst (Seite B = Kaeufer, A = Verkaeufer); Block = Summe >= S Kontrakte.
#   Einstieg Markt 0,2 s bzw. 1 s nach dem Ereignis (erster Trade danach +1 Tick), mit dem Sweep ODER dagegen. Ausstieg: Ziel (Limit, 1 Tick durch) / Stop (+1 Tick)
#   in Ticks oder nach H Sekunden (Markt -1 Tick). 0,5 Pkt Gebuehr. Nicht ueberlappend je Variante. Ganzer Tag (London+NY+Nachmittag+Asien je Datei-Tag).
#   3-Teil-Pruefung (55/20/25 %% der Tage). Eichung: gleiche Zahl Zufallszeitpunkte je Tag mit den (gemischten) Sweep-Richtungen.
import sys, glob, os, itertools; import numpy as np, pandas as pd, numba, multiprocessing as mp
TK = 0.25; P = "daten/ticks_MNQ/"
SLTP = ((8, 8), (8, 16), (16, 32), (40, 400)); HS = (15, 60, 300); LAT = (200, 1000)
def lade(tg):
    fs = [f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag", "trades_asien")]
    if not all(os.path.exists(f) for f in fs): return None
    x = pd.concat([pd.read_parquet(f, columns=["price", "size", "side", "t"]) for f in fs]).sort_values("t", kind="stable")
    px = x.price.to_numpy(np.float64)
    if len(px) < 100000 or np.abs(np.diff(px)).max() > 50: return None
    return px, x["size"].to_numpy(np.int32), np.where(x.side.to_numpy() == "B", 1, np.where(x.side.to_numpy() == "A", -1, 0)).astype(np.int8), x.t.to_numpy(np.int64)
@numba.njit
def ereignisse(px, sz, sd, t, min_stufen):
    n = len(px); ei = []; ed = []; es = []; el = []
    i = 0
    while i < n:
        j = i; lo = px[i]; hi = px[i]; s = 0
        while j < n and t[j] == t[i] and sd[j] == sd[i]:
            lo = min(lo, px[j]); hi = max(hi, px[j]); s += sz[j]; j += 1
        lev = int(round((hi - lo) / 0.25)) + 1
        if sd[i] != 0 and lev >= min_stufen: ei.append(j - 1); ed.append(sd[i]); es.append(s); el.append(lev)
        i = j
    return np.array(ei), np.array(ed), np.array(es), np.array(el)
@numba.njit
def ergebnisse(px, t, ei, lat):
    # fuer jedes Ereignis: Einstiegsindex und Netto-Ergebnis LONG fuer jede (SL/TP, H)-Kombination; SHORT separat
    ne = len(ei); nk = 4 * 3; RL = np.full((ne, nk), np.nan); RS = np.full((ne, nk), np.nan); EX = np.zeros((ne, nk, 2), np.int64)
    sl_ = np.array([8, 8, 16, 40]); tp_ = np.array([8, 16, 32, 400]); hs = np.array([15000, 60000, 300000]); n = len(px)
    for q in range(ne):
        k = ei[q]; t0 = t[k] + lat
        while k < n and t[k] < t0: k += 1
        if k >= n - 1: continue
        p0 = px[k]
        for d in (1, -1):
            e = p0 + d * TK
            for a in range(4):
                st = e - d * sl_[a] * TK; zi = e + d * tp_[a] * TK
                for b in range(3):
                    tend = t[k] + hs[b]; j = k + 1; res = np.nan; jx = k
                    while j < n:
                        p = px[j]
                        if (d == 1 and p <= st) or (d == -1 and p >= st): res = (p - d * TK - e) * d; jx = j; break
                        if (d == 1 and p >= zi + TK) or (d == -1 and p <= zi - TK): res = (zi - e) * d; jx = j; break
                        if t[j] >= tend: res = (p - d * TK - e) * d; jx = j; break
                        j += 1
                    if np.isnan(res): res = (px[n - 1] - d * TK - e) * d; jx = n - 1
                    if d == 1: RL[q, a * 3 + b] = res - 0.5; EX[q, a * 3 + b, 0] = t[jx]
                    else: RS[q, a * 3 + b] = res - 0.5; EX[q, a * 3 + b, 1] = t[jx]
    return RL, RS, EX
@numba.njit
def auswahl(idx, t, rich, RL, RS, EL, ES):
    out = np.empty(len(idx)); k = 0; frei = -1
    for q in idx:
        if t[q] < frei: continue
        r = RL[q] if rich[q] == 1 else RS[q]
        if np.isnan(r): continue
        out[k] = r; k += 1; frei = EL[q] if rich[q] == 1 else ES[q]
    return out[:k]
def tag_job(args):
    tg, zufall = args; r = lade(tg)
    if r is None: return None
    px, sz, sd, t = r; ei, ed, es, el = ereignisse(px, sz, sd, t, 5)
    if zufall:
        rng = np.random.default_rng(abs(hash(tg)) % 2**32); ei = np.sort(rng.choice(len(px) - 10, len(ei), replace=False)); ed = rng.permutation(ed)
    tny = pd.to_datetime(t[ei], unit="ms", utc=True).tz_convert("America/New_York"); stunde = (tny.hour * 60 + tny.minute).to_numpy()
    out = {"tg": tg, "ed": ed, "es": es, "el": el, "t": t[ei], "min_ny": stunde}
    for lat in LAT:
        RL, RS, EX = ergebnisse(px, t, ei, lat); out[f"RL{lat}"] = RL.astype(np.float32); out[f"RS{lat}"] = RS.astype(np.float32); out[f"EX{lat}"] = EX
    return out
def auswerten(D, name):
    tage = [d["tg"] for d in D]; nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; rows = []
    for (minlev, minsz, modus, lat, sitz) in itertools.product((5, 8, 12), (0, 30, 80), ("mit", "gegen"), LAT, ("alle", "Asien+London", "NY")):
        for a, b in itertools.product(range(4), range(3)):
            c = a * 3 + b; teile = {1: [], 2: [], 3: []}; nk = {1: 0, 2: 0, 3: 0}
            for d in D:
                teil = 1 if d["tg"] < g1 else (2 if d["tg"] < g2 else 3); nk[teil] += 1
                m = (d["el"] >= minlev) & (d["es"] >= minsz)
                mn = d["min_ny"]; m &= (np.ones(len(mn), bool) if sitz == "alle" else ((mn >= 1080) | (mn < 570)) if sitz == "Asien+London" else ((mn >= 570) & (mn < 960)))
                rich = d["ed"] if modus == "mit" else -d["ed"]
                v = auswahl(np.flatnonzero(m), d["t"], rich, d[f"RL{lat}"][:, c], d[f"RS{lat}"][:, c], d[f"EX{lat}"][:, c, 0], d[f"EX{lat}"][:, c, 1]) * 2.0
                teile[teil].append(v)
            a1, a2, a3 = (np.concatenate(teile[i]) if teile[i] else np.zeros(0) for i in (1, 2, 3))
            if len(a1) < 0.5 * nk[1]: continue
            pf = lambda v: v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
            rows.append((minlev, minsz, modus, lat, sitz, SLTP[a][0], SLTP[a][1], HS[b], len(a1) / nk[1], (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / max(nk[3], 1), a3.sum() / max(nk[3], 1)))
    R = pd.DataFrame(rows, columns=["min_Stufen", "min_Kontr", "Modus", "Latenz_ms", "Sitzung", "Stop_T", "Ziel_T", "Halten_s", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(R)} Varianten (>= 0,5/Tag) | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, PF3>=4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    tage = sorted(os.path.basename(f)[:10] for f in glob.glob(P + "trades_london/*.parquet")); pd.set_option("display.width", 250)
    for zufall in (False, True):
        with mp.Pool(3) as pool: D = [d for d in pool.imap(tag_job, [(tg, zufall) for tg in tage]) if d is not None]
        name = "ZUFALL (Zufallszeitpunkte)" if zufall else "ECHT"
        if not zufall: print(f"Tage {len(D)} | Sweeps >= 5 Stufen je Tag: {np.mean([len(d['ed']) for d in D]):.0f} (>= 8: {np.mean([(d['el'] >= 8).sum() for d in D]):.0f}, >= 12: {np.mean([(d['el'] >= 12).sum() for d in D]):.0f})", flush=True)
        R, top = auswerten(D, name)
        if not zufall: R.to_csv("nacht/r434_sweeps.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
        del D
