# Runde 458: HAERTESTER TEST des "Hochzonen-Dip" (r455-r457): NAS100-Ersatzreihe 2016-01..2021-09 (nie gesehen) mit UNVERAENDERTEN Schwellen aus dem MNQ-Lernteil
#   (Merkmale in ATR-Einheiten -> uebertragbar), gleiche Kosten in Punkten. Dazu Kosten-Empfindlichkeit auf MNQ (2 Ticks Schlupf je Seite statt 1).
import sys; _s = open("nacht/r457_hochzone_dip_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def lade_pfad(pfad):
    src = open("nacht/r448_genetik_5jahre.py").read(); src = src[src.index("def lade5"):src.rindex("\nif __name__")].replace("daten/hist/m1_MNQ.parquet", pfad).replace("def lade5", "def lade_x")
    g = {}; exec(src, globals(), g); return g["lade_x"]()
def regel(B, X, atr, Q, q, slip):
    O, H, L, C = B["O"], B["H"], B["L"], B["C"]; tag = B["tag"].astype(np.int64); m = np.ones(len(C), bool)
    for f in range(4): m &= X[:, f] < Q[f, q[f]]
    r, t = sim2(O, H, L, C, tag, np.where(m, 1, 0).astype(np.int64), atr * 4.0, atr * 8.0, 240, slip, 0.5); return r * 2.0, t
if __name__ == "__main__":
    B, t, DATEN = lade5(); tag = B["tag"]; tage = np.unique(tag); gL = tage[int(len(tage) * 2 / 3)]; X, atr = merk4(B)
    Q = np.nanquantile(X[tag < gL], np.arange(1, 100) / 100, axis=0).T
    r, tt = regel(B, X, atr, Q, KERN, 2 * TK); print(f"MNQ mit 2 Ticks Schlupf je Seite: Lernen PF {pf(r[tt < gL]):.2f} | Test PF {pf(r[tt >= gL]):.2f} | gesamt {pf(r):.2f}, {r.mean():+.1f} $/Trade", flush=True)
    N, tN, DN = lade_pfad("daten/hist/m1_MNQD.parquet"); XN, atrN = merk4(N); jN = np.array([d[2:6] for d in DN])[N["tag"]]
    print(f"\nNAS100-Ersatz {DN[0][2:12]} .. {DN[-1][2:12]} ({len(DN)} Tage), Schwellen UNVERAENDERT aus MNQ-Lernteil:", flush=True)
    for slip in (TK, 2 * TK):
        r, tt = regel(N, XN, atrN, Q, KERN, slip); jj = jN[np.searchsorted(N["tag"], tt)] if len(tt) else np.array([])
        print(f"  Schlupf {slip / TK:.0f} Tick: {len(r)} Trades ({len(r) / len(DN):.2f}/Tag), WR {(r > 0).mean():.0%}, PF {pf(r):.2f}, {r.mean():+.1f} $/Trade | je Jahr: "
              + ", ".join(f"{y} {pf(r[jj == y]):.2f}" for y in sorted(set(jj))), flush=True)
    fam = [pf(regel(N, XN, atrN, Q, q, TK)[0]) for q in FAM]; print(f"  Familie (81 Nachbarn) auf NAS100: Median PF {np.median(fam):.2f}, Anteil > 1: {np.mean(np.array(fam) > 1):.0%}", flush=True)
    # Kontrolle: gleiche Regel auf je Tag gemischten NAS100-Kerzen (10 Laeufe)
    zz = []
    for s in range(10):
        Nz = mischen(N, np.random.default_rng(4580 + s)); Xz, az = merk4(Nz); zz.append(pf(regel(Nz, Xz, az, Q, KERN, TK)[0]))
    print(f"  Kontrolle gemischte NAS100-Kerzen (10x): PF Median {np.median(zz):.2f}, max {max(zz):.2f}", flush=True)
