# r698b: Auswertung r698 (Vorab r698_vorab.json): Jahr 1 Entwicklung, Jahr 2 Test.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
_m = {"__name__": "modul"}; exec(open("nacht/r698_crv_einstellungen.py").read().split('\nif __name__ == "__main__":')[0], _m)
VAR, AUS, TFS, J1_ENDE = _m["VAR"], _m["AUS"], _m["TFS"], _m["J1_ENDE"]
KOST = 0.62
out = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r698_roh.pkl", "rb"))
tage = sorted(t for t, _ in out); n1 = sum(1 for t in tage if t <= J1_ENDE); n2 = len(tage) - n1
sam = {}
for tag, res in out:
    j = 1 if tag <= J1_ENDE else 2
    for key, arr in res.items(): sam.setdefault((key, j), []).append(arr)


def kennz(arrs, ntage):
    if not arrs: return dict(n=0, PF=np.nan, R_je_Trade=np.nan, Treffer=np.nan, je_Tag=0, USD_je_Tag_1MNQ=0, Stop_Pkt=np.nan, MaxRueckgang_USD=0)
    A = np.vstack(arrs); A = A[np.argsort(A[:, 0])]; net = A[:, 3] - KOST; R = A[:, 4]
    pos, neg = net[net > 0].sum(), -net[net < 0].sum(); eq = np.cumsum(net * 2)
    return dict(n=len(net), je_Tag=round(len(net) / ntage, 2), Treffer=round(100 * np.mean(net > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf,
                R_je_Trade=round(float(np.mean(net / R)), 3), Stop_Pkt=round(float(np.median(R)), 2), USD_je_Tag_1MNQ=round(net.sum() * 2 / ntage, 1),
                MaxRueckgang_USD=round(float((np.maximum.accumulate(eq) - eq).max()), 0))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 300)
    rows = []
    for N in TFS:
        for vi, V in enumerate(VAR):
            a, par = AUS[V["aus"]]; lab = f"{a} {par}"
            for j, nt in ((1, n1), (2, n2)): rows.append(dict(Kerze=N, bed=V["bed"], thr=V["thr"], L=V["L"], stop=V["stop"], aus=lab, art=a, jahr=j, **kennz(sam.get(((N, vi), j), []), nt)))
    Z = pd.DataFrame(rows); Z.to_csv("nacht/r698_varianten.csv", index=False)
    W = Z.pivot_table(index=["Kerze", "bed", "thr", "L", "stop", "aus", "art"], columns="jahr", values=["n", "PF", "R_je_Trade", "Treffer", "USD_je_Tag_1MNQ"]).reset_index()
    W.columns = [f"{a}_J{b}" if b else a for a, b in W.columns]
    print(f"Tage: Jahr 1 {n1}, Jahr 2 {n2}; Kosten 0,62 Pkt + 1 Tick Schlupf")
    for bed in ("Haupt", "alle drei"):
        print(f"\n=== {bed}, Schwelle 168, Rueckblick 15 min, Stop Kugel (Nutzer) - alle Ausstiege je Kerzenlaenge ===")
        x = W[(W.bed == bed) & (W.thr == 168) & (W.L == 15) & (W.stop == "Kugel")]
        print(x[["Kerze", "aus", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
    print("\n=== Stop am Dochtende statt Kugel (Haupt, 168, 15 min, fest 3R) ===")
    print(W[(W.bed == "Haupt") & (W.thr == 168) & (W.L == 15) & (W.aus == "fest 3")][["Kerze", "stop", "n_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "PF_J2", "R_je_Trade_J2"]].to_string(index=False))
    sel = W[W.n_J1 >= 60].sort_values("PF_J1", ascending=False)
    print("\n=== Auswahl: Top 20 nach PF Jahr 1 (n >= 60) -> Jahr 2 (einmal) ===")
    print(sel.head(20)[["Kerze", "bed", "thr", "L", "stop", "aus", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
    gw = sel.iloc[0]; print(f"\nGewinner Jahr 1: {gw.Kerze} Min, {gw.bed}, {gw.thr}, {gw.L} min, Stop {gw.stop}, {gw.aus} -> Jahr 2 PF {gw.PF_J2}, R/Trade {gw.R_je_Trade_J2}; "
                            f"Erfolg (PF > 1,2 und R > 0 in beiden Jahren): {'JA' if gw.PF_J1 > 1.2 and gw.PF_J2 > 1.2 and gw.R_je_Trade_J1 > 0 and gw.R_je_Trade_J2 > 0 else 'NEIN'}")
    v = W[(W.n_J1 >= 30) & (W.n_J2 >= 30)]
    print(f"\nVarianten mit >= 30 Trades je Jahr: {len(v)}; PF > 1 in beiden Jahren: {100 * ((v.PF_J1 > 1) & (v.PF_J2 > 1)).mean():.1f} %; "
          f"PF > 1,2 und R > 0 in beiden: {100 * ((v.PF_J1 > 1.2) & (v.PF_J2 > 1.2) & (v.R_je_Trade_J1 > 0) & (v.R_je_Trade_J2 > 0)).mean():.1f} %")
    for col in ("Kerze", "bed", "thr", "L", "stop", "art", "aus"):
        g = v.groupby(col)[["PF_J1", "PF_J2", "R_je_Trade_J1", "R_je_Trade_J2"]].median().round(3)
        print(f"\nMedian nach {col}:"); print(g.to_string())
    beide = v[(v.PF_J1 > 1.2) & (v.PF_J2 > 1.2) & (v.R_je_Trade_J1 > 0) & (v.R_je_Trade_J2 > 0)].sort_values("R_je_Trade_J1", ascending=False)
    print(f"\nAlle {len(beide)} Varianten mit PF > 1,2 und R > 0 in BEIDEN Jahren (nur Info, Auswahl war nach Jahr 1):")
    print(beide.head(25)[["Kerze", "bed", "thr", "L", "stop", "aus", "n_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
