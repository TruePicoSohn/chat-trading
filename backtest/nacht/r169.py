# Runde 169: MNQ von A-Z - systematische Regel-Suche auf ECHTEN MNQ-Ticks 2026 (09:15-12:00 NY), ohne alte Regeln.
# Merkmale je Minute aus Ticks (r162) + Divergenz, Volumen rel., Minutenspanne rel., Box-Lage. Schwellen = Quantile NUR aus Jan-Mai.
# Regel: Merkmal >= q oder <= 1-q (q 0,90/0,95/0,99), mit/gegen, Haltedauer 5/15/30/60 Min (muss vor 12:00 enden), Zeitblock (09:35-10:00, 10:00-11:00, 11:00-11:59, alle).
# Einstieg naechste Minute (Eroeffnung), Ausstieg Schluss nach H, keine Ueberlappung, Kosten 1,74 Pkt je Runde (2,48 $ + 2 Ticks).
# Lernen Jan-Mai, Pruefen Jun-Sep. NULL: Merkmale eines Tages auf einen zufaelligen ANDEREN Tag gelegt (Tagesstruktur bleibt), 30 Laeufe.
import numpy as np, pandas as pd, numba, itertools
M = pd.read_pickle("nacht/r162_M.pkl").reset_index(drop=True); F = pd.read_pickle("nacht/r162_F.pkl").reset_index(drop=True)
g = M.groupby("tag")
for w in (5, 15):
    r = F[f"Rendite {w}m"]; dv = g.d.transform(lambda s: s.rolling(w).sum())
    F[f"Divergenz {w}m"] = np.sign(r) * -np.sign(dv) * r.abs()
    F[f"Volumen rel {w}m"] = g.v.transform(lambda s: s.rolling(w).sum()) / g.v.transform(lambda s: s.expanding().mean()) / w
F["Spanne rel 1m"] = (M.h - M.l) / g.apply(lambda x: (x.h - x.l).expanding().mean()).reset_index(level=0, drop=True).reindex(M.index)
tage = sorted(M.tag.unique()); nT = len(tage); L = 165                       # Minuten 555..719 je Tag
assert len(M) == nT * L
lc = np.log(M.c.to_numpy()).reshape(nT, L); lo = np.log(M.o.to_numpy()).reshape(nT, L); mi = M.mi.to_numpy().reshape(nT, L)[0]
kost = 1.74 / M.c.to_numpy().reshape(nT, L) * 1e4
lern = np.array([t < "2026-06-01" for t in tage])
H_ = (5, 15, 30, 60); BL = {"alle": (575, 719), "09:35-10:00": (575, 600), "10:00-11:00": (600, 660), "11:00-11:59": (660, 719)}
FW = {}
for h in H_:
    f = np.full((nT, L), np.nan); f[:, :L - h] = (lc[:, h:] - lo[:, 1:L - h + 1]) * 1e4 - kost[:, :L - h]; FW[h] = f
FWg = {h: -(FW[h] + kost) - kost for h in H_}
@numba.njit(cache=True)
def greedy(ev, fw, h, lern):
    nT, L = ev.shape; s1 = 0.0; q1 = 0.0; n1 = 0; s2 = 0.0; q2 = 0.0; n2 = 0
    for d in range(nT):
        last = -1000
        for i in range(L):
            if ev[d, i] and i - last >= h:
                v = fw[d, i]
                if v != v: continue
                last = i
                if lern[d]: s1 += v; q1 += v * v; n1 += 1
                else: s2 += v; q2 += v * v; n2 += 1
    return n1, s1, q1, n2, s2, q2
cols = list(F.columns); X = {c: F[c].to_numpy().reshape(nT, L) for c in cols}
QS = {c: {q: (np.nanquantile(X[c][lern], q), np.nanquantile(X[c][lern], 1 - q)) for q in (0.9, 0.95, 0.99)} for c in cols}
def suche(perm=None):
    out = []
    for c in cols:
        x = X[c] if perm is None else X[c][perm]
        for q, (hi, lo_) in QS[c].items():
            for ext, ev0 in (("hoch", x >= hi), ("tief", x <= lo_)):
                for bn, (a, b) in BL.items():
                    for h in H_:
                        ok = (mi >= a) & (mi < b) & (mi + h <= 719); ev = ev0 & ok[None, :]
                        for dr in (1, -1):
                            fw = FW[h] if dr == 1 else FWg[h]
                            n1, s1, q1, n2, s2, q2 = greedy(ev, fw, h, lern)
                            if n1 < 25 or n2 < 20: continue
                            m1, m2 = s1 / n1, s2 / n2; t1 = m1 / np.sqrt(max(q1 / n1 - m1 ** 2, 1e-9) / n1); t2 = m2 / np.sqrt(max(q2 / n2 - m2 ** 2, 1e-9) / n2)
                            out.append((c, q, ext, bn, h, "mit" if dr == 1 else "gegen", n1, m1, t1, n2, m2, t2))
    return pd.DataFrame(out, columns=["merkmal", "q", "extrem", "block", "H", "richtung", "n_lern", "bp_lern", "t_lern", "n_pruef", "bp_pruef", "t_pruef"])
R = suche(); R.to_pickle("nacht/r169_R.pkl")
def kz(D): return len(D), int(((D.t_lern > 2) & (D.t_pruef > 2)).sum()), np.minimum(D.bp_lern, D.bp_pruef).max(), D[D.t_lern > 3].bp_pruef.mean()
k = kz(R); print(f"ECHT: {k[0]} Regeln | beide t>2: {k[1]} | beste min(Bp) {k[2]:+.1f} | Auswahl t_lern>3 -> Ø Pruef {k[3]:+.1f} Bp", flush=True)
rng = np.random.default_rng(2); NU = []
for r_ in range(30):
    perm = rng.permutation(nT); NU.append(kz(suche(perm))); print(f"  Null {r_}: beide t>2: {NU[-1][1]} | beste min {NU[-1][2]:+.1f} | Auswahl -> {NU[-1][3]:+.1f}", flush=True)
NU = pd.DataFrame(NU, columns=["n", "beide", "bestmin", "ausw"])
print(f"\nNULL: beide t>2 Median {NU.beide.median():.0f} / 95% {NU.beide.quantile(.95):.0f} | beste min Median {NU.bestmin.median():+.1f} / 95% {NU.bestmin.quantile(.95):+.1f}")
print(f"ECHT: beide t>2 ueber {(NU.beide < k[1]).mean():.0%} der Null-Laeufe, beste min ueber {(NU.bestmin < k[2]).mean():.0%}")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 80)
print("\n== Regeln mit t>2 in beiden Zeitraeumen:"); print(R[(R.t_lern > 2) & (R.t_pruef > 2)].sort_values("bp_pruef", ascending=False).round(2).to_string(index=False))
