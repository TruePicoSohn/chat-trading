# Runde 238: MT5/CFD-Stil auf echten Nasdaq-Ticks 2026 (MNQ-Ticks als NAS100-Ersatz): viele Positionen gleichzeitig ("spammen"),
# Nachkauf alle X Pkt im Gewinn bis N Positionen, JEDE Position mit eigenem Trailing-Stop D Pkt (sekuendlich nachgezogen, Start-Stop = D).
# Spread S Pkt je Position (Hin+Rueck), keine Kommission. Ausstieg spaetestens 16:00. Ergebnis in Punkten je 1 Lot-Einheit (1 $/Pkt bei 1 Lot).
# Einstiege: P ORB Pro, L London-ORB (Trend>=3), C ORB 10:00 (Trend>=3), MOM Scalping (30-s-Schub >= 12 Pkt), ZUF (P-Zeitpunkt, zufaellige Richtung).
# Konservativ: in jeder Sekunde erst Stop pruefen (mit Tief/Hoch der Sekunde), dann Trailing mit dem Extrem der Sekunde nachziehen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, itertools, markt, bib
Z = np.load("nacht/r200_sek.npz"); ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}
TAGE = [t for t in sorted(Z.files) if t not in ROLL]
d = markt.lade("MNQ").reset_index(drop=True); tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); TT = dict(zip(ny.dt.strftime("%Y-%m-%d") + " " + (ny.dt.hour * 60 + ny.dt.minute).astype(str), tt))
@numba.njit
def sim(s, h, l, c, i0, dr, D, X, N, S, t_end):
    ein = np.zeros(N + 1); st = np.zeros(N + 1); best = np.zeros(N + 1); offen = np.zeros(N + 1, dtype=np.bool_); n = 1
    ein[0] = c[i0 - 1]; st[0] = ein[0] - dr * D; best[0] = ein[0]; offen[0] = True; letzt = ein[0]; tot = 0.0; maxo = 1
    for j in range(i0, len(s)):
        if s[j] >= t_end:
            for k in range(n):
                if offen[k]: tot += (c[j - 1] - ein[k]) * dr - S; offen[k] = False
            return tot, n, maxo
        for k in range(n):
            if offen[k] and ((dr == 1 and l[j] <= st[k]) or (dr == -1 and h[j] >= st[k])):
                tot += (st[k] - ein[k]) * dr - S; offen[k] = False
        ext = h[j] if dr == 1 else l[j]
        for k in range(n):
            if offen[k]:
                if (ext - best[k]) * dr > 0: best[k] = ext
                ns = best[k] - dr * D
                if (ns - st[k]) * dr > 0: st[k] = ns
        if X > 0:
            while n <= N - 1 and (ext - letzt) * dr >= X:
                letzt = letzt + dr * X; ein[n] = letzt; st[n] = letzt - dr * D; best[n] = letzt; offen[n] = True; n += 1
        oc = 0
        for k in range(n):
            if offen[k]: oc += 1
        maxo = max(maxo, oc)
        if oc == 0 and (X == 0 or n >= N): return tot, n, maxo
        if oc == 0: return tot, n, maxo
    for k in range(n):
        if offen[k]: tot += (c[-1] - ein[k]) * dr - S
    return tot, n, maxo
def signale(dt, S_):
    s, o, h, l, c = S_[0], S_[1], S_[2], S_[3], S_[4]; out = []; mi = (s // 60).astype(int)
    def m1(a, b): w = (s >= a * 60) & (s < b * 60); return (h[w].max(), l[w].min()) if w.sum() > 30 else (None, None)
    def schluss(m): w = np.flatnonzero(s < m * 60); return (c[w[-1]], w[-1] + 1) if len(w) else (None, None)
    for nm, (a, b), tf, von, bis, trend in (("P", (555, 570), 5, 575, 956, False), ("L", (180, 195), 5, 200, 256, True), ("C", (600, 630), 1, 631, 751, True)):
        bh, bl = m1(a, b)
        if bh is None: continue
        for m in range(von, bis, tf):
            cl, i = schluss(m)
            if cl is None or i >= len(s): continue
            dr = 1 if cl > bh else -1 if cl < bl else 0
            if dr == 0: continue
            if trend and abs(TT.get(f"{dt} {m - 1}", 0)) < 3: break
            out.append((nm, i, dr))
            if nm == "P": out.append(("ZUF", i, 1 if np.random.random() < 0.5 else -1))
            break
    r30 = {}
    for j in range(len(s)):
        if not (34260 <= s[j] < 57000): continue
        k = np.searchsorted(s, s[j] - 30)
        if k < j and abs(c[j] - c[k]) >= 12 and s[j] >= r30.get("frei", 0):
            out.append(("MOM", j + 1, int(np.sign(c[j] - c[k])))); r30["frei"] = s[j] + 300
    return out
np.random.seed(1)
SIG = {dt: signale(dt, Z[dt]) for dt in TAGE}
print("Signale:", pd.Series([x[0] for v in SIG.values() for x in v]).value_counts().to_dict(), flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for D, (X, N), S in itertools.product((1, 2, 5, 10, 20, 30), ((0, 1), (5, 10), (10, 10), (10, 30), (20, 10), (40, 5)), (1.0, 2.0)):
    res = {}
    for dt in TAGE:
        S_ = Z[dt]; hz = 0 if dt < "2026-06-01" else 1
        for nm, i, dr in SIG[dt]:
            if i < 1 or i >= len(S_[0]): continue
            tot, n, mo = sim(S_[0], S_[2], S_[3], S_[4], i, dr, float(D), float(X), N, S, 57600)
            res.setdefault((nm, hz), []).append((tot, n, mo))
    for (nm, hz), v in res.items():
        a = np.array(v); rows.append(dict(Signal=nm, Trail=D, Nachkauf=f"alle {X} Pkt bis {N}" if X else "keiner", Spread=S, Haelfte=["Jan-Mai", "Jun-Sep"][hz],
                                          N=len(a), Pkt_je_Signal=round(a[:, 0].mean(), 2), PF=round(pf(a[:, 0]), 2), Summe_Pkt=round(a[:, 0].sum()), Pos_je_Signal=round(a[:, 1].mean(), 1), max_gleichz=int(a[:, 2].max())))
R = pd.DataFrame(rows); R.to_csv("nacht/r238_mt5.csv", index=False)
W = R.pivot_table(index=["Signal", "Trail", "Nachkauf", "Spread"], columns="Haelfte", values=["PF", "Pkt_je_Signal", "Summe_Pkt"]).reset_index()
W.columns = [" ".join(map(str, x)).strip() for x in W.columns]
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
print("\nMedian-PF je Trail-Abstand (alle Signale, Spread 1):"); print(R[R.Spread == 1.0].groupby(["Trail", "Haelfte"]).PF.median().unstack().round(2).to_string())
print("\nMedian-PF je Signal (Spread 1):"); print(R[R.Spread == 1.0].groupby(["Signal", "Haelfte"]).PF.median().unstack().round(2).to_string())
ok = W[(W["PF Jan-Mai"] > 1.1) & (W["PF Jun-Sep"] > 1.1)]
print(f"\nVarianten mit PF > 1,1 in beiden Haelften: {len(ok)} von {len(W)}"); print(ok.sort_values("Summe_Pkt Jun-Sep", ascending=False).head(25).to_string(index=False))
