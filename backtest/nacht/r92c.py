# Runde 92c: wie 92 + enge Stops (TP-0,25R) und 'nur Stop nachziehen' (TP fest). OPT=1: guenstigster Fall.
# Runde 92: TP kurz vor Erreichen weiter schieben + Stop nachziehen ("Laufen lassen") auf dem 17er-Grundpaket.
# Rekonstruktion je Trade aus 1m-Daten: Richtung (Ausstiegspreis muss in der Ausstiegskerze liegen), TP-Faktor k je Bot (haeufigster Gewinn-R),
# Ausstiegsgrund (TP / Stop / Zeit). Kontrolle: Nachsimulation ohne Aenderung muss das Original-R treffen.
# Regel: erreicht der Kurs f x (TP-Abstand), wird TP um e R erhoeht und Stop auf (alter TP - g R) gezogen; wiederholt sich; Flat 16:10 NY (Asien-Bots: 16:10).
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt
T = {m_: BASE[m_].reset_index(drop=True) for m_ in BASE}
DATA = {}
for m_ in T:
    d = markt.lade(m_).reset_index(drop=True); DATA[m_] = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy())
FEE = 1.24
import os; OPT = os.environ.get("OPT") == "1"
def rekonstruiere(m_, tr):
    tick, pv = markt.SPEC[m_]; t, o, h, l, c, nm = DATA[m_]; rows = []
    for r in tr.itertuples():
        i = np.searchsorted(t, r.t_ein); ia = np.searchsorted(t, r.t_aus)
        if i >= len(t) or ia >= len(t): rows.append(None); continue
        best = None
        for dr in (1, -1):
            fill = o[i] + dr * tick; aus = fill + dr * (r.R * r.stop * pv + FEE) / pv
            for iz in (ia, ia - 1):                                   # Ausstieg am Open (Zeit) oder in der Kerze (Stop/TP)
                if 0 <= iz < len(t) and l[iz] - 2 * tick <= aus <= h[iz] + 2 * tick:
                    if best is None: best = (dr, fill, aus, iz)
        rows.append(best)
    return rows
def sim_trade(m_, i0, dr, fill, sd, k, f, e, g, grenze_t):
    """Simuliert ab Einstiegskerze i0; k<=0: kein TP. f=None: Original ohne Verschieben."""
    tick, pv = markt.SPEC[m_]; t, o, h, l, c, nm = DATA[m_]
    stop = fill - dr * sd; ziel = fill + dr * k * sd if k > 0 else None; m = i0; einmal = False
    while m < len(t):
        if t[m] >= grenze_t or (nm[m] >= 970 and nm[m] < 1080 and m > i0): return o[m] - dr * tick, t[m]
        if (dr == 1 and l[m] <= stop) or (dr == -1 and h[m] >= stop): return (min(o[m], stop) - tick) if dr == 1 else (max(o[m], stop) + tick), t[m]
        if ziel is not None:
            trig = fill + dr * (abs(ziel - fill) * (f if f else 1.0)) if f else ziel
            ex = h[m] if dr == 1 else l[m]
            if f is None or (e == 0 and einmal):
                if (dr == 1 and h[m] >= ziel + tick) or (dr == -1 and l[m] <= ziel - tick): return ziel, t[m]
            elif e == 0 and einmal: pass
            elif (dr == 1 and ex >= trig) or (dr == -1 and ex <= trig):
                einmal = True; neu_stop = ziel - dr * g * sd; stop = max(stop, neu_stop) if dr == 1 else min(stop, neu_stop); ziel = ziel + dr * e * sd
                if OPT: m += 1                                         # guenstig: neuer Stop erst ab naechster Kerze
                continue                                              # gleiche Kerze erneut pruefen (konservativ: Stop zuerst)
        m += 1
    return c[-1], t[-1]
import pickle
BOTS = pickle.load(open("nacht/r92_bots.pkl", "rb")); ERG = {}
for key, tr in BOTS.items():
    m_ = key[0]; rk = rekonstruiere(m_, tr); R = tr.R.to_numpy(); mx = R.max(); k = round(mx * 4) / 4
    if ((R > k - 0.3) & (R <= k + 0.05)).sum() < 0.1 * (R > 0.3).sum() or mx > 5: k = 0.0      # kein fester TP (z. B. Stretch)
    tr = tr.assign(ok=[x is not None for x in rk], dr=[x[0] if x else 0 for x in rk], fill=[x[1] if x else np.nan for x in rk])
    ERG[key] = (tr, k); print(f"{m_} {key[2][:32]:32s}: {len(tr)} Trades, Richtung {tr.ok.mean():.0%}, TP k = {k:g}", flush=True)
# Kontrolle + Varianten; Zeitgrenze = Original-Ausstieg, falls Original ein Zeit-Ausstieg war (kein TP/Stop), sonst Tagesende 16:10
VAR = {"Original (Kontrolle)": None, "95 % -> TP +1R, Stop auf TP-0,25R": (0.95, 1.0, 0.25), "90 % -> TP +1R, Stop auf TP-0,25R": (0.9, 1.0, 0.25),
       "95 % -> TP +2R, Stop auf TP-0,25R": (0.95, 2.0, 0.25),
       "nur Stop: bei 1R auf Einstand, TP fest": ("BE1",), "nur Stop: bei 2R auf +1R, TP fest": ("L21",), "nur Stop: bei 90 % auf TP-1R, TP fest": (0.9, 0.0, 1.0), "90 % -> TP +1R, Stop auf TP-1R": (0.9, 1.0, 1.0), "90 % -> TP +1R, Stop auf TP-0,5R": (0.9, 1.0, 0.5),
       "80 % -> TP +1R, Stop auf TP-1R": (0.8, 1.0, 1.0), "90 % -> TP +0,5R, Stop auf TP-0,5R": (0.9, 0.5, 0.5), "95 % -> TP +2R, Stop auf TP-1R": (0.95, 2.0, 1.0)}
res = {}; RAW = {}
for vn, par in VAR.items():
    alle = []
    for key, (tr, k) in ERG.items():
        m_ = key[0]; tick, pv = markt.SPEC[m_]; t = DATA[m_][0]; out = []
        for r in tr.itertuples():
            if not r.ok or k <= 0: out.append((r.t_ein, r.t_aus, r.R, r.stop)); continue
            i0 = np.searchsorted(t, r.t_ein); tp_hit = r.R >= k - 0.35; sl_hit = r.R <= -0.9
            grenze = 2e10 if (tp_hit or sl_hit) else r.t_aus                   # Zeit-Ausstieg des Originals beibehalten
            if par is None: aus, ta = sim_trade(m_, i0, r.dr, r.fill, r.stop, k, None, 0, 0, grenze)
            elif par[0] == "BE1": aus, ta = sim_trade(m_, i0, r.dr, r.fill, r.stop, k, 1.0 / k, 0.0, k, grenze)
            elif par[0] == "L21": aus, ta = (sim_trade(m_, i0, r.dr, r.fill, r.stop, k, 2.0 / k, 0.0, k - 1.0, grenze) if k > 2 else sim_trade(m_, i0, r.dr, r.fill, r.stop, k, None, 0, 0, grenze))
            else: aus, ta = sim_trade(m_, i0, r.dr, r.fill, r.stop, k, *par, grenze)
            out.append((r.t_ein, ta, ((aus - r.fill) * r.dr * pv - FEE) / (r.stop * pv), r.stop))
        alle.append(pd.DataFrame(out, columns=["t_ein", "t_aus", "R", "stop"]).assign(m=m_, p=len(alle)))
    x = pd.concat(alle); bl = []
    for m_, g in x.groupby("m"):                       # eine Position je Markt (wie im Paket)
        g = g.sort_values(["t_ein", "p"]); frei = 0; keep = []
        for t0, t1 in zip(g.t_ein.to_numpy(), g.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
        bl.append(g[np.array(keep)])
    res[vn] = pd.concat(bl); RAW[vn] = x
orig = pd.concat([tr.assign(m=key[0])[["t_ein", "t_aus", "R", "stop", "m"]] for key, (tr, k) in ERG.items()])
kon = RAW["Original (Kontrolle)"]; print(f"\nKontrolle: Original-R Summe {orig.R.sum():.1f} | nachsimuliert {kon.R.sum():.1f} | gleich (+-0,05R) {np.mean(abs(orig.R.to_numpy() - kon.R.to_numpy()) < 0.05):.0%}")
pol = POL["dynamisch 15 % / 8 %"]; JG = [pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01",)]
for vn, x in res.items():
    R = x.R.to_numpy(); a = x.t_aus.to_numpy() < JG[0]
    TRd = x.copy(); TRd["tag"] = datum(TRd.t_aus); TRd["pv"] = TRd.m.map(PVx); grp = {d_: g for d_, g in TRd.groupby("tag")}
    globals()["DAYS"] = [(d_, grp[d_][["R", "stop", "pv"]].to_numpy() if d_ in grp else np.zeros((0, 3))) for d_ in tage_idx]
    ss = range(0, len(DAYS) - 500, 5); rr = [konto_ev(s, pol, "Lucid") for s in ss]; st = np.array([q[0] for q in rr])
    usd = sum(tage_usd(x[x.m == m_], m_).sum() for m_ in x.m.unique())
    print(f"{vn:36s} | PF {scalp.pf(R):.2f} (2021-23 {scalp.pf(R[a]):.2f}, 2024-26 {scalp.pf(R[~a]):.2f}) | Summe R {R.sum():7.1f} | $ bei 150 $/Trade {usd:,.0f} "
          f"| Lucid bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} Ø je Konto {np.mean([sum(b for _, b in q[1]) for q in rr]):,.0f} $", flush=True)
