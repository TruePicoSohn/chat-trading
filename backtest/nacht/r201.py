# Runde 201: News-Straddle (Instagram-Reel "News trading bots"): Sekunden vor NFP/CPI (08:30 NY) bzw. FOMC (14:00 NY)
# Buy-Stop ref+X und Sell-Stop ref-X (ref = letzter Kurs zum Platzierungszeitpunkt), Stop S fest oder nachgezogen, Ausstieg nach H Sekunden.
# Tick fuer Tick (echte Trades): Fuellung = erster Trade durch das Niveau +1 Tick Schlupf, Stop = erster Trade durch Stop -1 Tick.
# Modus OCO (zweite Seite wird gestrichen) oder "beide" (beide Seiten bleiben aktiv, wie im Reel).
# Kontrolle: gleiche Regel an allen anderen Tagen zur gleichen Uhrzeit (ohne Nachricht).
import numpy as np, pandas as pd, numba, itertools, os, glob
NFP = ["2025-01-10", "2025-02-07", "2025-03-07", "2025-04-04", "2025-05-02", "2025-06-06", "2025-07-03", "2025-08-01", "2025-09-05", "2025-11-20", "2025-12-16",
       "2026-01-09", "2026-02-11", "2026-03-06", "2026-04-03", "2026-05-08", "2026-06-05", "2026-07-02", "2026-08-07", "2026-09-04"]
CPI = ["2025-01-15", "2025-02-12", "2025-03-12", "2025-04-10", "2025-05-13", "2025-06-11", "2025-07-15", "2025-08-12", "2025-09-11", "2025-10-24", "2025-12-18",
       "2026-01-13", "2026-02-13", "2026-03-11", "2026-04-10", "2026-05-12", "2026-06-10", "2026-07-14", "2026-08-12", "2026-09-11"]
FOMC = ["2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
        "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16"]
EV = [(d, "NFP", 8 * 3600 + 1800) for d in NFP] + [(d, "CPI", 8 * 3600 + 1800) for d in CPI] + [(d, "FOMC", 14 * 3600) for d in FOMC]
MARKT = {"MNQ": dict(tick=0.25, pv=2.0, fee=2.48, X=(5, 10, 20, 40), S=(5, 10, 20, 40)),
         "MBT": dict(tick=5.0, pv=0.1, fee=4.0, X=(50, 100, 200, 400), S=(50, 100, 200, 400))}

def ticks(m, dt, sek0):
    if m == "MNQ":
        fs = ["daten/ticks_MNQ/trades_london/%s.parquet" % dt, "daten/ticks_MNQ/trades/%s.parquet" % dt] if sek0 < 9 * 3600 else ["daten/ticks_MNQ/trades_nachmittag/%s.parquet" % dt]
    else: fs = ["daten/ticks_MBT/trades/%s.parquet" % dt]
    if not all(os.path.exists(f) for f in fs): return None
    d = pd.concat([pd.read_parquet(f, columns=["price", "t"]) for f in fs]).sort_values("t", kind="stable")
    t0 = pd.Timestamp(dt, tz="America/New_York").value // 10 ** 6
    ms = d.t.to_numpy(np.int64) - t0 - sek0 * 1000
    w = (ms >= -150_000) & (ms <= 700_000)
    return ms[w], d.price.to_numpy(np.float64)[w]

@numba.njit(cache=False)
def sim(ms, p, pre, X, S, trail, H, beide, tick):
    # liefert Punkte-Ergebnis (Summe beider Seiten) und Anzahl Fuellungen
    i = 0; n = len(ms)
    while i < n and ms[i] < -pre * 1000: i += 1
    if i == 0 or i >= n: return 0.0, -1
    ref = p[i - 1]; bu = ref + X; bd = ref - X
    pos = np.zeros(2); ein = np.zeros(2); stp = np.zeros(2); ext = np.zeros(2); aktiv = np.ones(2); erg = 0.0; fills = 0
    for k in range(i, n):
        if ms[k] > H * 1000:
            for s in range(2):
                if pos[s] != 0: erg += (p[k] - pos[s] * tick - ein[s]) * pos[s]; pos[s] = 0
            break
        x = p[k]
        for s in range(2):
            dr = 1.0 if s == 0 else -1.0
            if pos[s] != 0:
                if trail:
                    if dr > 0 and x - S > stp[s]: stp[s] = x - S
                    if dr < 0 and x + S < stp[s]: stp[s] = x + S
                if (dr > 0 and x <= stp[s]) or (dr < 0 and x >= stp[s]):
                    erg += (x - dr * tick - ein[s]) * dr; pos[s] = 0; aktiv[s] = 0
            elif aktiv[s] == 1:
                if (dr > 0 and x >= bu) or (dr < 0 and x <= bd):
                    pos[s] = dr; ein[s] = x + dr * tick; stp[s] = ein[s] - dr * S; aktiv[s] = 0; fills += 1
                    if beide == 0: aktiv[1 - s] = 0
    else:
        for s in range(2):
            if pos[s] != 0: erg += (p[n - 1] - pos[s] * tick - ein[s]) * pos[s]
    return erg, fills

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    for m, cfg in MARKT.items():
        evd = {}
        for dt, art, s0 in EV:
            r = ticks(m, dt, s0)
            if r is not None and len(r[0]) > 10: evd[(dt, art)] = r
        # Kontrolle: alle anderen Tage (gleiche Uhrzeiten 08:30 und 14:00)
        alle = sorted(os.path.basename(f)[:10] for f in glob.glob(f"daten/ticks_{m}/{'trades' if m == 'MNQ' else 'trades'}/202*.parquet"))
        evtage = {d for d, _, _ in EV}; kon = {}
        for dt in alle:
            if dt in evtage or pd.Timestamp(dt).weekday() >= 5 or (m == "MNQ" and dt < "2026-01-01"): continue
            for art, s0 in (("K0830", 8 * 3600 + 1800), ("K1400", 14 * 3600)):
                r = ticks(m, dt, s0)
                if r is not None and len(r[0]) > 10: kon[(dt, art)] = r
        # Plausibilitaet des Kalenders: Trades in den 5 Sekunden nach der Veroeffentlichung vs. Kontrolltage
        a = [np.sum((v[0] >= 0) & (v[0] < 5000)) for v in evd.values()]; b = [np.sum((v[0] >= 0) & (v[0] < 5000)) for v in kon.values()]
        print(f"\n######## {m}: {len(evd)} Nachrichten-Termine mit Ticks ({pd.Series([k[1] for k in evd]).value_counts().to_dict()}), {len(kon)} Kontroll-Zeitpunkte")
        print(f"Trades in den ersten 5 s: Nachricht Median {np.median(a):.0f} | Kontrolltage Median {np.median(b):.0f}  (Kalender-Check)")
        rows = []
        for pre, X, S, trail, H, beide in itertools.product((10, 60), cfg["X"], cfg["S"], (0, 1), (60, 300, 600), (0, 1)):
            def lauf(dd):
                u = []; f = 0
                for k, (ms, p) in dd.items():
                    e, fl = sim(ms, p, pre, float(X), float(S), trail, H, beide, cfg["tick"])
                    if fl > 0: u.append((k[0], k[1], e * cfg["pv"] - fl * cfg["fee"])); f += 1
                return pd.DataFrame(u, columns=["dt", "art", "usd"])
            U = lauf(evd)
            if len(U) < 5: continue
            pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
            h1 = U[U.dt < "2025-12-01"].usd.to_numpy() if m == "MBT" else U[U.dt < "2026-06-01"].usd.to_numpy()
            h2 = U[U.dt >= "2025-12-01"].usd.to_numpy() if m == "MBT" else U[U.dt >= "2026-06-01"].usd.to_numpy()
            rows.append(dict(Variante=f"vorher {pre}s X{X} S{S} {'Trail' if trail else 'fest'} H{H}s {'beide' if beide else 'OCO'}",
                             pre=pre, X=X, S=S, trail=trail, H=H, beide=beide, N=len(U), Treffer=round((U.usd > 0).mean(), 2), PF=round(pf(U.usd.to_numpy()), 2),
                             Summe=round(U.usd.sum()), PF_H1=round(pf(h1), 2), PF_H2=round(pf(h2), 2),
                             **{f"PF_{a}": round(pf(U[U.art == a].usd.to_numpy()), 2) for a in ("NFP", "CPI", "FOMC")}))
        R = pd.DataFrame(rows); R.to_csv(f"nacht/r201_{m}.csv", index=False)
        print(f"{len(R)} Varianten | PF>1: {(R.PF > 1).mean():.0%} | beide Haelften >1: {((R.PF_H1 > 1) & (R.PF_H2 > 1)).mean():.0%} | Median-PF {R.PF.median():.2f}")
        print("Beste 12 (min. 15 Trades):"); top = R[R.N >= 15].sort_values("PF", ascending=False).head(12); print(top.drop(columns=["pre", "X", "S", "trail", "H", "beide"]).to_string(index=False))
        # Kontrolle fuer die besten 5: gleiche Regel an Tagen ohne Nachricht
        print("Kontrolle (gleiche Regel, Tage ohne Nachricht, gleiche Uhrzeit):")
        for _, r in top.head(5).iterrows():
            u = []
            for k, (ms, p) in kon.items():
                e, fl = sim(ms, p, int(r.pre), float(r.X), float(r.S), int(r.trail), int(r.H), int(r.beide), cfg["tick"])
                if fl > 0: u.append(e * cfg["pv"] - fl * cfg["fee"])
            u = np.array(u); print(f"  {r.Variante}: Nachrichten PF {r.PF} (N {r.N}) | ohne Nachricht N {len(u)} PF {u[u > 0].sum() / max(-u[u < 0].sum(), 1e-9):.2f} Summe {u.sum():+,.0f} $")
        # Standard wie im Reel: 10 s vorher, beide Seiten aktiv, enger fester Stop, raus nach Minuten
        print("Reel-nah (10 s vorher, beide Seiten, Trailing, 5-10 Min):")
        print(R[(R.pre == 10) & (R.beide == 1) & (R.trail == 1) & (R.H >= 300)].sort_values("PF", ascending=False).drop(columns=["pre", "X", "S", "trail", "H", "beide"]).head(8).to_string(index=False))
