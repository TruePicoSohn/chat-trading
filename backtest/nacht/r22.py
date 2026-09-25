# Runde 22: Zusammenhaenge zwischen Maerkten (Gold, Oel, Nasdaq, S&P): Gleichlauf, Vorlauf/Nachlauf, handelbar?
import sys; sys.path.insert(0, "."); import numpy as np, pandas as pd, itertools, markt
M = ("MGC", "MCL", "MNQ", "ES"); P = {}
for m in M:
    d = markt.lade(m); s = d.set_index("t").c; ok = d.set_index("t").sym
    for n in (5, 60, 1440):
        pass
    P[m] = (s, ok, markt.SPEC[m])
def rets(n):
    out = {}
    for m, (s, ok, _) in P.items():
        b = s.groupby(s.index // (n * 60) * (n * 60)).last(); sy = ok.groupby(ok.index // (n * 60) * (n * 60)).last()
        r = np.log(b).diff(); r[sy != sy.shift()] = np.nan; out[m] = r
    return pd.DataFrame(out)
print("=== Gleichlauf (Korrelation der Renditen) ===")
for n, lab in ((5, "5 min"), (60, "60 min")):
    R = rets(n).dropna()
    print(lab, R.corr().round(2).to_dict())
Rt = rets(1440); Rt.index = pd.to_datetime(Rt.index, unit="s")
yr = Rt.dropna().groupby(Rt.dropna().index.year).apply(lambda x: round(x.MGC.corr(x.MCL), 2)); print("Tage Gold/Oel je Jahr:", yr.to_dict())
print("\n=== Vorlauf: Rendite Markt A (letzte Periode) -> Rendite Markt B (naechste Periode), Korrelation und t ===")
for n in (5, 60):
    R = rets(n)
    for a, b in itertools.permutations(M, 2):
        x = R[a].shift(1); y = R[b]; z = pd.concat([x, y], axis=1).dropna()
        c = z.iloc[:, 0].corr(z.iloc[:, 1]); t = c * np.sqrt(len(z))
        if abs(t) > 3: print(f"{n:3d}min {a}->{b}: corr {c:+.3f} t {t:+.1f} (n={len(z)})")
print("\n=== Handelbar? Grosse Bewegung in A (>2 Std.-Abw., 60 min) -> B in naechster Stunde handeln (mit Kosten, $ je Kontrakt) ===")
R = rets(60); sd = R.rolling(500).std()
closeB = {m: P[m][0].groupby(P[m][0].index // 3600 * 3600).last() for m in M}
for a, b in itertools.permutations(M, 2):
    tick, pv = P[b][2]; kost = 2 * tick * pv + 1.24
    sig = np.sign(R[a]) * (R[a].abs() > 2 * sd[a])
    fwd = (closeB[b].shift(-1) - closeB[b]).reindex(R.index)
    for rich, lab in ((1, "gleich"), (-1, "gegen")):
        g = (rich * sig * fwd * pv)[sig != 0].dropna() - kost
        if len(g) > 100:
            yy = pd.to_datetime(g.index, unit="s").year
            print(f"{a}->{b} {lab:6s} n={len(g)} Mittel {g.mean():7.2f}$ t={g.mean()/g.std()*np.sqrt(len(g)):5.2f} | bis23 {g[yy<2024].mean():6.2f} ab24 {g[yy>=2024].mean():6.2f}")
