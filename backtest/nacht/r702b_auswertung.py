# r702b: Auswertung r702 (Vorab r702_vorab.json): Absorption auf BTC. Entwicklung Maerz-Juni, Test Juli-November 2026. Kosten brutto / CME-MBT 0,025 % / Binance 0,08 %.
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
_m = {"__name__": "modul"}; exec(open("nacht/r702_btc_absorption.py").read().split('\nif __name__ == "__main__":')[0], _m)
VAR, AUS, HAUPT = _m["VAR"], _m["AUS"], _m["HAUPT"]
out = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r702_roh.pkl", "rb"))
KOST = {"brutto": 0.0, "CME_MBT": 0.00025, "Binance": 0.0008}
tage = sorted(t for t, _ in out); nE = sum(t <= "2026-06-30" for t in tage); nT = len(tage) - nE
teile = []
for tag, res in out:
    per = "Entw" if tag <= "2026-06-30" else "Test"
    for vi, arr in res.items():
        teile.append(pd.DataFrame({"vi": vi, "per": per, "te": arr[:, 0], "d": arr[:, 1], "pts": arr[:, 2], "R": arr[:, 3], "e": arr[:, 4], "gg": arr[:, 5]}))
T = pd.concat(teile, ignore_index=True)
hr = pd.to_datetime(T.te.astype(np.int64), unit="ms", utc=True); hm = (hr.dt.hour * 60 + hr.dt.minute).values
STD = {"alle": np.ones(len(T), bool), "Asien": hm < 420, "Europa": (hm >= 420) & (hm < 810), "USA": (hm >= 810) & (hm < 1200)}
for kn, kr in KOST.items(): T["net_" + kn] = T.pts - kr * T.e; T["r_" + kn] = T["net_" + kn] / T.R


def kz(g, kn, nt):
    if len(g) == 0: return dict(n=0, PF=np.nan, R=np.nan, Treffer=np.nan, USD_Tag=0.0)
    x = g["net_" + kn]; pos, neg = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(g), PF=round(pos / neg, 2) if neg > 0 else np.inf, R=round(g["r_" + kn].mean(), 3), Treffer=round(100 * (x > 0).mean(), 1), USD_Tag=round(x.sum() / nt, 1))


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 200)
    print(f"Tage: Entwicklung {nE}, Test {nT}. Ergebnis je 1 BTC; R = Ergebnis / Stopweite.")
    h = T[T.vi == HAUPT]
    print("\n=== HAUPTREGEL (1 Min, Zeile 1 $, BT >= 10 BTC im Docht + POC/UB, 15-min-Extrem, 3R, alle Stunden) ===")
    for kn in KOST:
        for per, nt in (("Entw", nE), ("Test", nT)):
            print(f"  {kn:8s} {per}: {kz(h[h.per == per], kn, nt)}")
    print(f"  Stopweite Median {h.R.median():.1f} $ = {100 * (h.R / h.e).median():.3f} % vom Preis; Kosten CME-MBT je Runde ~{0.00025 * h.e.median():.1f} $")
    rng = np.random.default_rng(702)
    for per in ("Entw", "Test"):
        g = h[(h.per == per) & h.gg.notna()]
        for kn, kr in (("brutto", 0.0), ("CME_MBT", 0.00025)):
            a = (g.pts - kr * g.e) / g.R; b = (g.gg - kr * g.e) / g.R
            zuf = np.array([np.mean(np.where(rng.random(len(g)) < 0.5, a, b)) for _ in range(200)])
            print(f"  Zufallsrichtung {per} {kn}: Setup {a.mean():+.3f} R | Gegenrichtung {b.mean():+.3f} | Zufall 95 % {np.quantile(zuf, .95):+.3f} -> {'UEBER' if a.mean() > np.quantile(zuf, .95) else 'nicht ueber'} Zufall (n {len(g)})")
    ob = VAR.index(dict(bed="ohneBT", thr=0.0, zeile=1.0, L=15, tf=1, aus=1)); g = T[T.vi == ob]
    print("\nKontrolle OHNE Big Trade (Docht + 15-min-Extrem + POC/UB, 3R):")
    for per, nt in (("Entw", nE), ("Test", nT)): print(f"  {per}: brutto {kz(g[g.per == per], 'brutto', nt)} | CME {kz(g[g.per == per], 'CME_MBT', nt)}")
    rows = []
    for (vi, per), g in T.groupby(["vi", "per"]):
        V = VAR[vi]; a, par = AUS[V["aus"]]
        for sn, mk in STD.items():
            gg_ = g[mk[g.index]]
            for kn in ("brutto", "CME_MBT"):
                rows.append(dict(vi=vi, bed=V["bed"], thr=V["thr"], zeile=V["zeile"], L=V["L"], tf=V["tf"], aus=f"{a} {par}", std=sn, kosten=kn, per=per, **kz(gg_, kn, nE if per == "Entw" else nT)))
    Z = pd.DataFrame(rows); Z.to_csv("nacht/r702_varianten.csv", index=False)
    W = Z[Z.kosten == "CME_MBT"].pivot_table(index=["vi", "bed", "thr", "zeile", "L", "tf", "aus", "std"], columns="per", values=["n", "PF", "R", "Treffer", "USD_Tag"]).reset_index()
    W.columns = [f"{a}_{b}" if b else a for a, b in W.columns]
    sp = ["bed", "thr", "zeile", "L", "tf", "aus", "std", "n_Entw", "Treffer_Entw", "PF_Entw", "R_Entw", "n_Test", "Treffer_Test", "PF_Test", "R_Test", "USD_Tag_Test"]
    sel = W[(W.bed != "ohneBT") & (W.n_Entw >= 100)].sort_values("PF_Entw", ascending=False)
    print("\n=== Auswahl (vorab, Kosten CME-MBT): Top 15 nach PF Entwicklung (n >= 100) -> Test einmal ===")
    print(sel.head(15)[sp].to_string(index=False))
    gw = sel.iloc[0]
    print(f"\nGewinner: {gw.bed}, {gw.thr} BTC, Zeile {gw.zeile} $, {gw.L} min, {gw.tf} Min, {gw.aus}, {gw['std']}: Entw PF {gw.PF_Entw} R {gw.R_Entw} -> Test PF {gw.PF_Test} R {gw.R_Test} "
          f"-> Erfolg: {'JA' if gw.PF_Entw > 1.2 and gw.PF_Test > 1.2 and gw.R_Entw > 0 and gw.R_Test > 0 else 'NEIN'}")
    v = W[(W.bed != "ohneBT") & (W.n_Entw >= 50) & (W.n_Test >= 50)]
    print(f"\nVarianten (>= 50 Trades je Zeitraum, CME-Kosten): {len(v)}; PF > 1 in beiden {100 * ((v.PF_Entw > 1) & (v.PF_Test > 1)).mean():.1f} %; "
          f"PF > 1,2 & R > 0 in beiden {100 * ((v.PF_Entw > 1.2) & (v.PF_Test > 1.2) & (v.R_Entw > 0) & (v.R_Test > 0)).mean():.1f} %; Median PF {v.PF_Entw.median():.2f} / {v.PF_Test.median():.2f}")
    vb = Z[(Z.kosten == "brutto") & (Z.bed != "ohneBT")].pivot_table(index=["vi", "std"], columns="per", values=["n", "R"]).reset_index(); vb.columns = [f"{a}_{b}" if b else a for a, b in vb.columns]
    vb = vb[(vb.n_Entw >= 50) & (vb.n_Test >= 50)]
    print(f"BRUTTO (ohne Gebuehren): R > 0 in beiden Zeitraeumen {100 * ((vb.R_Entw > 0) & (vb.R_Test > 0)).mean():.1f} % der Varianten; Median R {vb.R_Entw.median():+.3f} / {vb.R_Test.median():+.3f}")
    for col in ("bed", "thr", "zeile", "L", "tf", "aus", "std"):
        print(f"\nMedian (CME-Kosten) nach {col}:"); print(v.groupby(col)[["PF_Entw", "PF_Test", "R_Entw", "R_Test"]].median().round(3).to_string())
