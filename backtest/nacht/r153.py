# Runde 153: weitere Bausteine fuers Paket (aus r147-Familien mit Vorsprung vor dem Muenzwurf), je 1 MNQ, 1m-Kerzen:
#  C = ORB 10:00-10:30 (30m), Staerke>=3, Ziel 2R | P = PO3 Midnight Open, Seite zum Wochen-POC, 3R | Q = BB-Squeeze 60m, 240m-SMA50-Richtung, Trail 1R/1R
# Korrelation zu A/B/M, Monatstabelle, Kontraktmix NUR auf 2021-23 gewaehlt, Pruefung 2024-25 und 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from r147 import simb
S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl"); D = pd.read_pickle("nacht/r152_tage.pkl")
nm = b["nm"]
def lauf(name, filt, crv, trs, tro, rth=True):
    j, dr, st = S[name]; mk = np.ones(len(j), bool)
    if rth: mk &= (nm[j] >= 570) & (nm[j] < 945)
    fa = F[filt]
    if fa is not None: mk &= (fa[j] * dr > 0) if filt.startswith("R:") else fa[j]
    r = simb(b["t"], b["o"], b["h"], b["l"], b["c"], nm, j[mk], dr[mk].astype(np.int64), st[mk], crv, trs, tro, 0.25, 2.0, 2.48); k = ~np.isnan(r[:, 0])
    X = pd.DataFrame({"tag": pd.to_datetime(r[k, 1], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"), "usd": r[k, 0]})
    return X.groupby("tag").usd.sum().reindex(D.index, fill_value=0.0), X
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
for key, args in (("C", ("ORB-Raster 10:00 30m", "B:Staerke |Trend|>=3", 2.0, 0.0, 0.0)), ("P", ("PO3 Midnight Open", "R:Wochen-POC-Seite", 3.0, 0.0, 0.0, False)),
                  ("Q", ("BB-Squeeze 60m", "R:240m-SMA50", 0.0, 1.0, 1.0, False))):
    D[key], X = lauf(*args); y = X.tag.str[:4]
    print(f"{key} {args[0]} / {args[1]}: {len(X)} Tr PF {pf(X.usd):.2f} | 21-23 {pf(X.usd[y <= '2023']):.2f} 24-25 {pf(X.usd[(y >= '2024') & (y <= '2025')]):.2f} 2026 {pf(X.usd[y >= '2026']):.2f} | Summe {X.usd.sum():+,.0f} $")
print("\nKorrelation Tagesergebnisse:\n", D[(D != 0).any(axis=1)].corr().round(2).to_string())
Mo = D.groupby(D.index.str[:7]).sum()
for combo in ("ABM", "ABMC", "ABMP", "ABMQ", "ABMCPQ"):
    s = Mo[list(combo)].sum(axis=1); print(f"{combo:7s}: Monate im Plus {(s > 0).mean():.0%} | Ø Monat {s.mean():+,.0f} $ | schlechtester Monat {s.min():+,.0f} $ | Ø 2024-26 {s[s.index >= '2024'].mean():+,.0f} $")
D.to_pickle("nacht/r153_tage.pkl")
def lucid(x, tg):
    ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev = 1; aus = []
    for tag, v in zip(tg, x):
        if v == 0: continue
        bal += v; best = max(best, v); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0): ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev += 1; continue
        if ph == "eval":
            if bal >= 3000 and best <= 0.5 * bal: ph = "funded"; bal = hoch = 0.0; gt = 0
        else:
            gt += v >= 150
            if gt >= 5 and bal >= 1000: b_ = min(0.5 * bal, 2000); aus.append((tag, 0.9 * b_)); bal -= b_; hoch = max(bal, 0); gt = 0
    return aus, ev
def periode(von, bis, K):
    sel = (D.index >= von) & (D.index < bis); x = sum(D[k] * v for k, v in K.items())[sel]; aus, ev = lucid(x.to_numpy(), x.index)
    mon = len(set(x.index.str[:7])); s = sum(a for _, a in aus); return len(aus), s, ev, (s - 140 * ev) / mon
res = []
for kA, kB, kM, kC, kP, kQ in itertools.product((0, 2, 4), (0, 2, 3, 4), (0, 2, 3, 4), (0, 2, 4), (0, 2, 4), (0, 2, 4)):
    K = dict(A=kA, B=kB, M=kM, C=kC, P=kP, Q=kQ)
    if sum(K.values()) == 0: continue
    n1, s1, e1, pm1 = periode("2021", "2024", K); res.append((K, n1, e1, pm1))
res.sort(key=lambda z: -z[3])
print("\n== Top 8 Mixe nach 2021-23 (netto/Monat), dann 2024-25 und 2026:")
for K, n1, e1, pm1 in res[:8]:
    a = periode("2024", "2025-99", K); c = periode("2026", "2027", K)
    print(" ".join(f"{k}{v}" for k, v in K.items()) + f" | 21-23: {n1} Ausz., Evals {e1}, {pm1:+,.0f} $/Monat | 24-25: {a[0]} Ausz., Evals {a[2]}, {a[3]:+,.0f} $/Monat | 2026: {c[0]} Ausz., Evals {c[2]}, {c[3]:+,.0f} $/Monat")
