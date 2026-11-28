# r697b: Auswertung von r697 (Vorab r697_vorab.json). Jahr 1 = Entwicklung, Jahr 2 = Test (einmal).
import sys, pickle, warnings; warnings.filterwarnings("ignore"); sys.argv = ["x"]
import numpy as np, pandas as pd
exec(open("nacht/r697_orderflow_bigtrade.py").read().split('\nif __name__ == "__main__":')[0])
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
out = pickle.load(open(SP + "r697_roh.pkl", "rb"))
tage = sorted(t for t, _ in out); n1 = sum(1 for t in tage if t <= J1_ENDE); n2 = len(tage) - n1
rows = []
for tag, res in out:
    for (vi, rr), tr in res.items():
        for (te, d, sitz, pts, R, art, gg, dj) in tr: rows.append((vi, rr, tag, te, d, sitz, pts, R, art, gg, dj))
T = pd.DataFrame(rows, columns=["vi", "rr", "tag", "te", "d", "sitz", "pts", "R", "art", "gg", "doji"])
T["jahr"] = np.where(T.tag <= J1_ENDE, 1, 2); T = T.sort_values(["vi", "rr", "te"])


def kennz(g, kost, ntage):
    net = g.pts.values - kost
    if len(net) == 0: return dict(n=0)
    pos, neg = net[net > 0].sum(), -net[net < 0].sum(); eq = np.cumsum(net * 2)
    return dict(n=len(net), je_Tag=round(len(net) / ntage, 2), Treffer=round(100 * np.mean(net > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf,
                R_je_Trade=round(np.mean(net / g.R.values), 3), Stop_Pkt_Median=round(np.median(g.R.values), 2), USD_je_Tag_1MNQ=round(net.sum() * 2 / ntage, 1),
                MaxRueckgang_USD=round((np.maximum.accumulate(eq) - eq).max(), 0))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 200)
    print(f"Tage: Jahr 1 {n1}, Jahr 2 {n2}")
    zz = []
    for (vi, rr), g in T.groupby(["vi", "rr"]):
        V = VAR[vi]
        for j, nt in ((1, n1), (2, n2)):
            for kn, k in (("Haupt", KOST), ("vorsichtig", KOST_VORSICHT)):
                zz.append(dict(vi=vi, **V, rr=rr, jahr=j, kosten=kn, **kennz(g[g.jahr == j], k, nt)))
    Z = pd.DataFrame(zz); Z.to_csv("nacht/r697_varianten.csv", index=False)
    H = Z[(Z.vi == HAUPT) & (Z.kosten == "Haupt")]
    print("\n=== HAUPTREGEL woertlich (BT >= 168 im Docht + (POC aussen oder UB), 15-min-Extrem, Stop 3 Ticks hinter Kugel/POC) ===")
    print(H[["rr", "jahr", "n", "je_Tag", "Treffer", "PF", "R_je_Trade", "Stop_Pkt_Median", "USD_je_Tag_1MNQ", "MaxRueckgang_USD"]].to_string(index=False))
    print("(vorsichtige Kosten 1,24 Pkt):"); print(Z[(Z.vi == HAUPT) & (Z.kosten == "vorsichtig") & (Z.rr == 3)][["jahr", "n", "Treffer", "PF", "R_je_Trade", "USD_je_Tag_1MNQ"]].to_string(index=False))
    # Zufallsrichtung (gleiche Einstiege, gleiche Stopweite, Ziel 3R)
    g = T[(T.vi == HAUPT) & (T.rr == 3) & T.gg.notna()].copy(); rng = np.random.default_rng(697)
    print("\nZufallsrichtung (200 Laeufe, gleiche Einstiege/Stopweite, 3R) - R je Trade nach Kosten:")
    for j in (1, 2):
        x = g[g.jahr == j]; a, b, R = x.pts.values - KOST, x.gg.values.astype(float) - KOST, x.R.values
        zuf = np.array([np.mean(np.where(rng.random(len(x)) < 0.5, a, b) / R) for _ in range(200)])
        print(f"  Jahr {j}: Setup {np.mean(a / R):+.3f} R | Gegenrichtung {np.mean(b / R):+.3f} R | Zufall Median {np.median(zuf):+.3f}, 95 % {np.quantile(zuf, .95):+.3f} "
              f"-> {'UEBER' if np.mean(a / R) > np.quantile(zuf, .95) else 'NICHT ueber'} Zufall")
    for b in ("ohneBT", "BT", "BT+POC", "BT+UB", "BT+POC+UB"):
        vi = next(i for i, v in enumerate(VAR) if v == dict(bed=b, thr=168, L=15, sref="ext", conf=0, doji=0))
        print(f"\nKontrolle/Teil '{b}' (168, 15 min, 3R):"); print(Z[(Z.vi == vi) & (Z.rr == 3) & (Z.kosten == "Haupt")][["jahr", "n", "je_Tag", "Treffer", "PF", "R_je_Trade", "USD_je_Tag_1MNQ"]].to_string(index=False))
    hg = T[(T.vi == HAUPT) & (T.rr == 3)]
    print("\nHauptregel 3R nach Sitzung und Richtung (beide Jahre):")
    for (s_, d_), x in hg.groupby(["sitz", "d"]):
        net = x.pts - KOST; print(f"  {s_:7s} {'Long ' if d_ > 0 else 'Short'}: n {len(x):4d}, Treffer {100 * np.mean(net > 0):4.1f} %, R/Trade {np.mean(net / x.R):+.3f}, PF {net[net > 0].sum() / -net[net < 0].sum():.2f}")
    # Auswahl: beste Variante Jahr 1 (n >= 100), dann einmal Jahr 2
    J1 = Z[(Z.jahr == 1) & (Z.kosten == "Haupt") & (Z.n >= 100) & (Z.bed != "ohneBT")].sort_values("PF", ascending=False)
    print("\nTop 15 nach PF Jahr 1 (n >= 100) -> Jahr 2:")
    top = J1.head(15).merge(Z[(Z.jahr == 2) & (Z.kosten == "Haupt")][["vi", "rr", "n", "Treffer", "PF", "R_je_Trade", "USD_je_Tag_1MNQ"]], on=["vi", "rr"], suffixes=("_J1", "_J2"))
    print(top[["bed", "thr", "L", "sref", "conf", "doji", "rr", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
    allj = Z[(Z.kosten == "Haupt") & (Z.bed != "ohneBT")].pivot_table(index=["vi", "rr"], columns="jahr", values="PF")
    print(f"\nAnteil Varianten mit PF > 1 in Jahr 1: {100 * (allj[1] > 1).mean():.1f} %, in Jahr 2: {100 * (allj[2] > 1).mean():.1f} %, in beiden: {100 * ((allj[1] > 1) & (allj[2] > 1)).mean():.1f} %")
    print(f"Anteil mit PF > 1,2 in beiden Jahren: {100 * ((allj[1] > 1.2) & (allj[2] > 1.2)).mean():.1f} %")
    for col in ("bed", "thr", "L", "sref", "conf", "doji", "rr"):
        print(f"  Median PF nach {col}: " + ", ".join(f"{k}: {v:.2f}/{w:.2f}" for k, v, w in
              Z[(Z.kosten == "Haupt") & (Z.bed != "ohneBT")].pivot_table(index=col, columns="jahr", values="PF", aggfunc="median").itertuples()))
