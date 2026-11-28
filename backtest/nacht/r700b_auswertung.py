# r700b: Auswertung r700 (Vorab r700_vorab.json): Absorption an den VWAP-Baendern. Jahr 1 Entwicklung, Jahr 2 Test (einmal).
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
_m = {"__name__": "modul"}; exec(open("nacht/r700_vwap_absorption.py").read().split('\nif __name__ == "__main__":')[0], _m)
SETUPS, AUS, TFS, J1_ENDE, NUTZER = _m["SETUPS"], _m["AUS"], _m["TFS"], _m["J1_ENDE"], _m["NUTZER"]
KOST = 0.62
out = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r700_roh.pkl", "rb"))
tage = sorted(t for t, _ in out); n1 = sum(1 for t in tage if t <= J1_ENDE); n2 = len(tage) - n1
sam = {}
for tag, res in out:
    j = 1 if tag <= J1_ENDE else 2
    for key, arr in res.items(): sam.setdefault((key, j), []).append(arr)


def kennz(arrs, ntage):
    if not arrs: return dict(n=0, Treffer=np.nan, PF=np.nan, R_je_Trade=np.nan, Stop_Pkt=np.nan, USD_je_Tag_1MNQ=0.0)
    A = np.vstack(arrs); net = A[:, 2] - KOST; R = A[:, 3]; pos, neg = net[net > 0].sum(), -net[net < 0].sum()
    return dict(n=len(net), Treffer=round(100 * np.mean(net > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf, R_je_Trade=round(float(np.mean(net / R)), 3),
                Stop_Pkt=round(float(np.median(R)), 2), USD_je_Tag_1MNQ=round(net.sum() * 2 / ntage, 1))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 300)
    rows = []
    for N in TFS:
        for si, S_ in enumerate(SETUPS):
            for aus in (AUS if S_["art"] != "Abs nicht am Band" else ("3R",)):
                for j, nt in ((1, n1), (2, n2)):
                    rows.append(dict(Kerze=N, si=si, **S_, aus=aus, jahr=j, **kennz(sam.get(((N, si, aus), j), []), nt)))
    Z = pd.DataFrame(rows); Z.to_csv("nacht/r700_varianten.csv", index=False)
    W = Z.pivot_table(index=["Kerze", "si", "art", "anker", "band", "bed", "thr", "ext", "aus"], columns="jahr", values=["n", "Treffer", "PF", "R_je_Trade", "Stop_Pkt", "USD_je_Tag_1MNQ"]).reset_index()
    W.columns = [f"{a}_J{b}" if b else a for a, b in W.columns]
    sp = ["Kerze", "aus", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "Stop_Pkt_J2", "USD_je_Tag_1MNQ_J2"]
    print(f"Tage: Jahr 1 {n1}, Jahr 2 {n2}; Kosten 0,62 Pkt + 1 Tick Schlupf")
    print("\n=== NUTZER-VARIANTE (RTH-VWAP, jedes Band, Haupt, 168, 15-min egal) - alle Ausstiege, alle Kerzenlaengen ===")
    print(W[W.si == NUTZER][sp].to_string(index=False))
    rng = np.random.default_rng(700)
    for aus in ("Haelfte Band + Runner VWAP", "3R"):
        for j in (1, 2):
            arrs = sam.get(((1, NUTZER, aus), j), [])
            if not arrs: continue
            A = np.vstack(arrs); A = A[~np.isnan(A[:, 4])]; a, b, R = A[:, 2] - KOST, A[:, 4] - KOST, A[:, 3]
            zuf = np.array([np.mean(np.where(rng.random(len(A)) < 0.5, a, b) / R) for _ in range(200)])
            print(f"  Zufallsrichtung 1 Min, {aus}, Jahr {j}: Setup {np.mean(a / R):+.3f} R | Gegenrichtung {np.mean(b / R):+.3f} | Zufall 95 % {np.quantile(zuf, .95):+.3f} "
                  f"-> {'UEBER' if np.mean(a / R) > np.quantile(zuf, .95) else 'nicht ueber'} Zufall (n {len(A)})")
    print("\n=== Nach Band (RTH- und Tages-VWAP, Haupt, 168, 15-min egal, 1 Min) ===")
    x = W[(W.art == "Band+Abs") & (W.bed == "Haupt") & (W.thr == 168) & (W.ext == 0) & (W.Kerze == 1)]
    print(x[["anker", "band"] + sp].sort_values(["anker", "band", "aus"]).to_string(index=False))
    print("\n=== Kontrollen (1 Min, 15-min egal) ===")
    print("Band-Abpraller OHNE Absorption:"); print(W[(W.art == "Band ohne Abs") & (W.ext == 0) & (W.Kerze == 1)][["anker", "band"] + sp].sort_values(["anker", "band", "aus"]).to_string(index=False))
    print("Absorption (Haupt, 168, 15-min-Extrem) NICHT an einem Band, 3R:"); print(W[W.art == "Abs nicht am Band"][["anker"] + sp].to_string(index=False))
    sel = W[(W.art == "Band+Abs") & (W.n_J1 >= 40)].sort_values("PF_J1", ascending=False)
    print("\n=== Auswahl (vorab): Top 20 nach PF Jahr 1 (n >= 40) -> Jahr 2 einmal ===")
    print(sel.head(20)[["anker", "band", "bed", "thr", "ext"] + sp].to_string(index=False))
    if len(sel):
        gw = sel.iloc[0]
        print(f"\nGewinner Jahr 1: {gw.Kerze} Min, {gw.anker}-VWAP, Band {gw.band}, {gw.bed}, {gw.thr}, 15-min {gw.ext}, {gw.aus}: PF {gw.PF_J1} / R {gw.R_je_Trade_J1} -> "
              f"Jahr 2 PF {gw.PF_J2}, R {gw.R_je_Trade_J2}; Erfolg: {'JA' if gw.PF_J1 > 1.2 and gw.PF_J2 > 1.2 and gw.R_je_Trade_J1 > 0 and gw.R_je_Trade_J2 > 0 else 'NEIN'}")
    v = W[(W.art == "Band+Abs") & (W.n_J1 >= 30) & (W.n_J2 >= 30)]; vk = W[(W.art == "Band ohne Abs") & (W.n_J1 >= 30) & (W.n_J2 >= 30)]
    for nm, x in (("Band+Absorption", v), ("Band ohne Absorption", vk)):
        if len(x): print(f"\n{nm}: {len(x)} Varianten (>= 30 Trades je Jahr): PF > 1 in beiden {100 * ((x.PF_J1 > 1) & (x.PF_J2 > 1)).mean():.1f} %, "
                         f"PF > 1,2 & R > 0 in beiden {100 * ((x.PF_J1 > 1.2) & (x.PF_J2 > 1.2) & (x.R_je_Trade_J1 > 0) & (x.R_je_Trade_J2 > 0)).mean():.1f} %, "
                         f"Median PF {x.PF_J1.median():.2f} / {x.PF_J2.median():.2f}")
    for col in ("Kerze", "anker", "band", "bed", "thr", "ext", "aus"):
        if len(v): print(f"\nMedian (Band+Abs) nach {col}:"); print(v.groupby(col)[["PF_J1", "PF_J2", "R_je_Trade_J1", "R_je_Trade_J2"]].median().round(3).to_string())
    beide = v[(v.PF_J1 > 1.2) & (v.PF_J2 > 1.2) & (v.R_je_Trade_J1 > 0) & (v.R_je_Trade_J2 > 0)].sort_values("R_je_Trade_J1", ascending=False)
    print(f"\n{len(beide)} Band+Abs-Varianten mit PF > 1,2 und R > 0 in BEIDEN Jahren (nur Info):")
    print(beide.head(25)[["anker", "band", "bed", "thr", "ext"] + sp].to_string(index=False))
