# Runde 456: Beste Regel aus r455 (wenige Trades) je Jahr pruefen - v. a. Baerenjahr 2022 (reine Long-Regel!). Dazu Nachbarschaft (Schwellen +-5 Quantile) und Short-Spiegel.
import sys; _s = open("nacht/r455_genetik_5j_wenig.py").read(); exec(_s[:_s.rindex('\nif __name__')])
if __name__ == "__main__":
    B, t, DATEN = lade5(); G.update(vorbereiten2(B, t)); n = G["names"]; fi = {k: i for i, k in enumerate(n)}
    jahr = np.array([d[2:6] for d in DATEN])[G["tag"]]
    def ind(qs, d=1): return dict(conds=[(fi["nacht_hoch_ab"], -1, qs[0]), (fi["vortag_hoch_ab"], -1, qs[1]), (fi["vol_verh"], -1, qs[2]), (fi["r5"], -1, qs[3])], d=d, s=0, lk=0, v=0, st=STOP.index(4.0), zi=ZIEL.index(8.0), ze=ZEIT.index(240))
    def je_jahr(i_):
        out = {}
        for y in sorted(set(jahr)):
            idx = np.flatnonzero(jahr == y); v = handel(i_, idx[0], idx[-1] + 1); nd = len(np.unique(G["tag"][idx])); out[y] = (len(v) / nd, pf(v), v.sum())
        return out
    kern = (10, 28, 73, 13)
    print("Kernregel (Q11/Q29/Q74/Q14), LONG, Stop 4 / Ziel 8 ATR, 240 Min - je Jahr:")
    for y, (tpt, p, s) in je_jahr(ind(kern)).items(): print(f"  {y}: {tpt:.2f} Trades/Tag, PF {p:.2f}, {s:+.0f} $")
    import itertools; rows = []
    for dq in itertools.product((-5, 0, 5), repeat=4):
        q = tuple(min(98, max(0, a + b)) for a, b in zip(kern, dq)); r = je_jahr(ind(q)); rows.append([q] + [round(r[y][1], 2) for y in sorted(r)])
    R = pd.DataFrame(rows, columns=["Quantile"] + sorted(set(jahr))); ys = sorted(set(jahr))
    print(f"\nNachbarschaft (81 Varianten, Schwellen +-5 Quantile): Median PF je Jahr: " + ", ".join(f"{y} {R[y].median():.2f}" for y in ys) + f" | Anteil mit PF > 1 in ALLEN Jahren: {(R[ys] > 1).all(axis=1).mean():.0%}")
    sp = dict(conds=[(fi["nacht_tief_ab"], -1, 10), (fi["vortag_tief_ab"], -1, 28), (fi["vol_verh"], -1, 73), (fi["r5"], 1, 85)], d=-1, s=0, lk=0, v=0, st=STOP.index(4.0), zi=ZIEL.index(8.0), ze=ZEIT.index(240))
    print("Short-Spiegel (nahe Nacht-/Vortagestief, 5-Min-Anstieg -> SHORT): " + ", ".join(f"{y} PF {p:.2f} ({tpt:.2f}/Tag)" for y, (tpt, p, s) in je_jahr(sp).items()))
