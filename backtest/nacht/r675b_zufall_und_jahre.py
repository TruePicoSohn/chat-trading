# r675b (nachtraegliche Pruefung, zaehlt nicht fuers Vorab-Urteil): (1) Zufalls-Landschaft: dieselben 96 Varianten 200x mit Zufallsrichtung je Einstieg
# (gleiche Muenze fuer alle Stop/Ziel-Varianten desselben Einstiegs) -> wie oft erfuellt irgendeine Variante das Vorab-Kriterium (robust auf >= 3 Maerkten,
# PF > 1 auf dem vierten)? (2) Kandidaten-Familie W-A: Jahre, doppelte Kosten, Long/Short.
import sys; sys.path.insert(0, "nacht"); import numpy as np, pandas as pd
src = open("nacht/r675_htf_niveaus.py").read().rsplit('if __name__ == "__main__":', 1)[0]; exec(src)
R = pd.read_csv("nacht/r675_varianten.csv"); P95 = {(r.Markt, r.Niveau, r.Setup, r.Stop, r.Ziel): r.P95 for r in R.itertuples()}
EV = {m: pd.read_parquet(f"nacht/r675_ev_{m}.parquet") for m in ("MNQ", "GOLD", "BTC", "ETH")}
G = []   # je (Markt, Niveau, Setup): Liste der 4 Varianten (L, S, Jahr, echte Richtung, Schluessel)
for m, E in EV.items():
    for (nv, su), g in E.groupby(["niveau", "setup"], sort=False):
        vs = []
        for (st, z), h in g.groupby(["stop", "ziel"], sort=False):
            vs.append((h.L.values, h.S.values, h.jahr.values, h.d.values, (m, nv, su, st, "2R" if z else "Zeit")))
        G.append((m, len(vs[0][0]), vs))
def landschaft(muenzen):
    ok = {}
    for (m, n, vs), mz in zip(G, muenzen):
        for L, S, j, d, key in vs:
            dd = d if mz is None else np.where(mz, 1, -1); net = np.where(dd > 0, L, S); p = pf_(net)
            bl = sum(float(net[(j >= a) & (j <= b)].sum()) > 0 for _, a, b in BL[key[0]])
            ok[key] = (len(net) >= 60 and p >= 1.15 and bl >= 4 and p > P95[key], p > 1)
    var = {k[1:] for k in ok}; n_k = 0
    for v in var:
        rob = sum(ok[(m,) + v][0] for m in EV); pf1 = sum(ok[(m,) + v][1] for m in EV)
        n_k += (rob >= 3 and pf1 == 4)
    return n_k, sum(o[0] for o in ok.values())
echt = landschaft([None] * len(G)); print(f"ECHT: Varianten mit Vorab-Kriterium {echt[0]}, robuste Markt-Varianten gesamt {echt[1]}", flush=True)
rng = np.random.default_rng(6751); Z = np.array([landschaft([rng.random(n) < 0.5 for _, n, _ in G]) for _ in range(200)])
print(f"ZUFALL (200x): Kriterium erfuellt von >= 1 Variante in {100 * np.mean(Z[:, 0] >= 1):.1f} %, >= {echt[0]} Varianten in {100 * np.mean(Z[:, 0] >= echt[0]):.1f} %;"
      f" robuste Markt-Varianten Median {np.median(Z[:, 1]):.0f}, 95 % {np.quantile(Z[:, 1], 0.95):.0f}, Max {Z[:, 1].max()} (echt {echt[1]})")
print("\nKandidaten-Familie W-A je Markt und Jahr (Summe netto; MNQ Pkt, Gold $/oz, Krypto %):")
for m, E in EV.items():
    w = E[(E.niveau == "W") & (E.setup == "A") & (E.stop == 0.5) & (E.ziel == 2.0)].copy(); w["net"] = np.where(w.d > 0, w.L, w.S)
    k = EV[m].pipe(lambda x: 1.74 if m == "MNQ" else (0.42 if m == "GOLD" else 0.0008)); net2 = w.net - k
    js = w.groupby("jahr").net.sum() * (100 if m in ("BTC", "ETH") else 1)
    print(f"  {m} W-A 0,5/2R: N {len(w)}, PF {pf_(w.net.values):.2f}, doppelte Kosten PF {pf_(net2.values):.2f}, Treffer {100 * (w.net > 0).mean():.0f} %, Jahre plus {(js > 0).sum()}/{len(js)}: "
          + " ".join(f"{j}:{v:+.0f}" for j, v in js.items()))
