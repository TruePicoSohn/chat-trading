# r809b: Rechengenauigkeit nachgebessert (eigener Fehler in r809: p-Untergrenze 0,001 > noetige BH-Grenze 0,00004 bei 2.507 Tests).
# Kandidaten mit p <= 0,01 mit 200.000 Vorzeichen- und 200.000 Zufallstage-Laeufen neu; Kriterien unveraendert (r809_vorab.json).
import numpy as np, pandas as pd
import r809_lauf as R9, r788_lib as L8
E = pd.read_csv("r809_ergebnisse.csv.gz"); kand = E[E.p <= 0.01]; rng = np.random.default_rng(8092); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
for sym, G in kand.groupby("markt"):
    B = R9.tageskerzen(sym); krel, halt = (0.0003, 0.0002) if (sym in R9.IDX or sym == "UDXUSD") else (0.0002, 0.00005)
    if sym == "UDXUSD": halt = 0.00005
    c = B.c; dat = B.datum; jahr = dat.year.values; n = len(c); dn = ((dat - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).values
    pool = np.nonzero((jahr >= R9.P0) & (jahr <= R9.P1))[0]; F = {k[0]: k[4] for k in R9.REGELN}
    for ix, r in G.iterrows():
        E_, X, Dd = L8._trades(np.asarray(F[r.id](B), float), c); br = Dd * (c[X] / c[E_] - 1); k = krel + halt * (dn[X] - dn[E_]); nt = br - k
        Pm = (jahr[E_] >= R9.P0) & (jahr[E_] <= R9.P1); g, kk, ist = br[Pm], k[Pm], nt[Pm].mean(); h = (X - E_)[Pm]; d = Dd[Pm]; cv = cz = 0; N = 200000
        for _ in range(N // 10000):
            s = np.where(rng.random((10000, len(g))) < 0.5, 1.0, -1.0); cv += np.sum((s * g - kk).mean(1) >= ist)
            j = pool[rng.integers(0, len(pool), size=(10000, len(h)))]; jj = np.minimum(j + h, n - 1)
            rr = np.where(j + h < n, d * (c[jj] / c[j] - 1) - (krel + halt * (dn[jj] - dn[j])), 0.0); cz += np.sum(rr.mean(1) >= ist)
        E.loc[ix, ["p_vz", "p_zeit", "p"]] = [(cv + 1) / (N + 1), (cz + 1) / (N + 1), max(cv + 1, cz + 1) / (N + 1)]
        p(f"  {sym:7s} {r.id:5s} PF_L {r.pf_L:.2f} PF_P {r.pf_P:.2f} | p alt {r.p:.4f} -> neu {E.loc[ix, 'p']:.6f} (Vorzeichen {E.loc[ix, 'p_vz']:.6f}, Zufallstage {E.loc[ix, 'p_zeit']:.6f})")
zaehlt = (E.markt != "NSXUSD") & E.p.notna(); pv = np.sort(E.p[zaehlt].values); m = len(pv); grenze = 0.0
for i, v in enumerate(pv, 1):
    if v <= 0.10 * i / m: grenze = v
E["bestanden"] = zaehlt & (E.pf_L > 1.2) & (E.pf_P > 1.2) & (E.p <= grenze) & (grenze > 0)
E.to_csv("r809_ergebnisse.csv.gz", index=False)
p(f"\nBH-Grenze neu: p <= {grenze:.6f} ({m} Tests) | BESTANDEN: {int(E.bestanden.sum())}")
for _, r in E[E.bestanden].iterrows(): p(f"  {r.markt} {r.id} {r['name']} | PF {r.pf_L:.2f}/{r.pf_P:.2f} | n {r.n_L:.0f}/{r.n_P:.0f} | p {r.p:.6f} | {r.trades_jahr:.0f}/Jahr")
open("r809b_log.txt", "w").write("\n".join(LOG) + "\n")
