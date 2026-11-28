# r698b: Auswertung r698 (Vorab r698_vorab.json inkl. Nachtrag Sitzungen): Jahr 1 Entwicklung, Jahr 2 Test.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
_m = {"__name__": "modul"}; exec(open("nacht/r698_crv_einstellungen.py").read().split('\nif __name__ == "__main__":')[0], _m)
VAR, AUS, TFS, J1_ENDE = _m["VAR"], _m["AUS"], _m["TFS"], _m["J1_ENDE"]
KOST = 0.62
out = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r698_roh.pkl", "rb"))
tage = sorted(t for t, _ in out); n1 = sum(1 for t in tage if t <= J1_ENDE); n2 = len(tage) - n1
teile = []
for tag, res in out:
    j = 1 if tag <= J1_ENDE else 2
    for (N, vi), arr in res.items():
        teile.append(np.column_stack([np.full(len(arr), N), np.full(len(arr), vi), np.full(len(arr), j), arr[:, 0], arr[:, 3], arr[:, 4]]))
A = np.vstack(teile); T = pd.DataFrame(A, columns=["N", "vi", "jahr", "te", "pts", "R"])
T[["N", "vi", "jahr"]] = T[["N", "vi", "jahr"]].astype(int)
ny = pd.to_datetime(T.te.astype(np.int64), utc=True).dt.tz_convert("America/New_York"); m = (ny.dt.hour * 60 + ny.dt.minute).values
SITZ = {"alle": np.ones(len(T), bool), "Asien": (m >= 1080) | (m < 180), "London": (m >= 180) & (m < 570), "NY": (m >= 570) & (m < 960),
        "NY-Vormittag": (m >= 570) & (m < 690), "NY-Nachmittag": (m >= 810) & (m < 960)}
T["net"] = T.pts - KOST; T["rnet"] = T.net / T.R; T = T.sort_values("te")


def kennz(g, ntage):
    net = g.net.values
    if len(net) == 0: return dict(n=0, PF=np.nan, R_je_Trade=np.nan, Treffer=np.nan, USD_je_Tag_1MNQ=0.0)
    pos, neg = net[net > 0].sum(), -net[net < 0].sum()
    return dict(n=len(net), Treffer=round(100 * np.mean(net > 0), 1), PF=round(pos / neg, 2) if neg > 0 else np.inf, R_je_Trade=round(float(g.rnet.mean()), 3),
                USD_je_Tag_1MNQ=round(net.sum() * 2 / ntage, 1))


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 300)
    rows = []
    for sn, mask in SITZ.items():
        for (N, vi, j), g in T[mask].groupby(["N", "vi", "jahr"]):
            V = VAR[vi]; a, par = AUS[V["aus"]]
            rows.append(dict(sitz=sn, Kerze=N, bed=V["bed"], thr=V["thr"], L=V["L"], stop=V["stop"], aus=f"{a} {par}", art=a, jahr=j, **kennz(g, n1 if j == 1 else n2)))
    Z = pd.DataFrame(rows); Z.to_csv("nacht/r698_varianten.csv", index=False)
    W = Z.pivot_table(index=["sitz", "Kerze", "bed", "thr", "L", "stop", "aus", "art"], columns="jahr", values=["n", "PF", "R_je_Trade", "Treffer", "USD_je_Tag_1MNQ"]).reset_index()
    W.columns = [f"{a}_J{b}" if b else a for a, b in W.columns]; W = W.fillna({"n_J1": 0, "n_J2": 0})
    print(f"Tage: Jahr 1 {n1}, Jahr 2 {n2}; Kosten 0,62 Pkt + 1 Tick Schlupf; {len(T):,} Trade-Zeilen")
    for bed in ("Haupt", "alle drei"):
        print(f"\n=== {bed}, 168, 15 min, Stop Kugel, ALLE Sitzungen - Ausstiege je Kerzenlaenge ===")
        x = W[(W.sitz == "alle") & (W.bed == bed) & (W.thr == 168) & (W.L == 15) & (W.stop == "Kugel")]
        print(x[["Kerze", "aus", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
    print("\n=== Sitzungen: Haupt bzw. alle drei, 168, 15 min, Stop Kugel, fest 3R ===")
    x = W[(W.thr == 168) & (W.L == 15) & (W.stop == "Kugel") & (W.aus == "fest 3") & W.bed.isin(["Haupt", "alle drei"])].sort_values(["bed", "Kerze", "sitz"])
    print(x[["bed", "Kerze", "sitz", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2"]].to_string(index=False))
    print("\n=== Stop am Dochtende statt Kugel (Haupt, 168, 15 min, fest 3R, alle Sitzungen) ===")
    print(W[(W.sitz == "alle") & (W.bed == "Haupt") & (W.thr == 168) & (W.L == 15) & (W.aus == "fest 3")][["Kerze", "stop", "n_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "PF_J2", "R_je_Trade_J2"]].to_string(index=False))
    sel = W[W.n_J1 >= 60].sort_values("PF_J1", ascending=False)
    print("\n=== Auswahl (vorab): Top 20 nach PF Jahr 1 (n >= 60), alle Einstellungen inkl. Sitzung -> Jahr 2 (einmal) ===")
    print(sel.head(20)[["sitz", "Kerze", "bed", "thr", "L", "stop", "aus", "n_J1", "Treffer_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "Treffer_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
    gw = sel.iloc[0]
    print(f"\nGewinner Jahr 1: {gw.sitz}, {gw.Kerze} Min, {gw.bed}, {gw.thr}, {gw.L} min, Stop {gw.stop}, {gw.aus}: PF {gw.PF_J1} / R {gw.R_je_Trade_J1} -> Jahr 2 PF {gw.PF_J2}, R {gw.R_je_Trade_J2}; "
          f"Erfolg (PF > 1,2 und R > 0 in beiden Jahren): {'JA' if gw.PF_J1 > 1.2 and gw.PF_J2 > 1.2 and gw.R_je_Trade_J1 > 0 and gw.R_je_Trade_J2 > 0 else 'NEIN'}")
    v = W[(W.n_J1 >= 30) & (W.n_J2 >= 30)]
    print(f"\nVarianten mit >= 30 Trades je Jahr: {len(v)}; PF > 1 in beiden Jahren: {100 * ((v.PF_J1 > 1) & (v.PF_J2 > 1)).mean():.1f} %; "
          f"PF > 1,2 und R > 0 in beiden: {100 * ((v.PF_J1 > 1.2) & (v.PF_J2 > 1.2) & (v.R_je_Trade_J1 > 0) & (v.R_je_Trade_J2 > 0)).mean():.1f} %")
    for col in ("sitz", "Kerze", "bed", "thr", "L", "stop", "art", "aus"):
        g = v.groupby(col)[["PF_J1", "PF_J2", "R_je_Trade_J1", "R_je_Trade_J2"]].median().round(3)
        print(f"\nMedian nach {col}:"); print(g.to_string())
    beide = v[(v.PF_J1 > 1.2) & (v.PF_J2 > 1.2) & (v.R_je_Trade_J1 > 0) & (v.R_je_Trade_J2 > 0)].sort_values("R_je_Trade_J1", ascending=False)
    print(f"\nAlle {len(beide)} Varianten mit PF > 1,2 und R > 0 in BEIDEN Jahren (nur Info, die Auswahl war nach Jahr 1):")
    print(beide.head(30)[["sitz", "Kerze", "bed", "thr", "L", "stop", "aus", "n_J1", "PF_J1", "R_je_Trade_J1", "n_J2", "PF_J2", "R_je_Trade_J2", "USD_je_Tag_1MNQ_J2"]].to_string(index=False))
