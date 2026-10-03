# Runde 372e: Auswertung Tick-/Minuten-Charts (r372). Auswahl NUR im Lernzeitraum (erste 2/3), Test entscheidet.
# Je Sitzung x Chart-Familie (Tick / Minute): beste Lern-Regel (>= 5 Trades/Tag) -> Test; + Ruhe-Filter (Tempo <= Lern-60%-Quantil); + logistisches Modell (60 % behalten).
import sys; sys.argv = ["x"]
exec(open("nacht/r372.py").read().split("\nif __name__ == ")[0])
from metriken import kennzahlen
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
src9 = open("nacht/r369.py").read(); exec("def lucid" + src9.split("def lucid")[1].split("K = []; LU = []")[0])
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 50)
def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2) if len(v) else np.nan
DAT = {}
for sn in SITZ:
    z = np.load(f"nacht/r370_daten/r372_{sn}.npz"); A = z["A"]; tg = [str(t) for t in z["tage"]]; nL = int(len(tg) * 2 / 3)
    A = np.column_stack([A[:, :3], (A[:, 2] - 0.5) * 2, A[:, 3:]])   # Spalte 3 = netto $ (1 MNQ)
    DAT[sn] = dict(A=A, tage=tg, nL=nL, nT=len(tg) - nL, idx={ci: np.where(A[:, 0] == ci)[0] for ci in range(len(CFG))})
# Spalten: 0 cfg, 1 Tag, 2 brutto Pkt, 3 netto $, 4 art, 5 pos, 6 ts_in, 7.. Merkmale (15), letzte = ATR
FM = 7; TEMPO = FM + MERK.index("tempo")
def st(R, sn, wo):
    D = DAT[sn]; L = R[:, 1] < D["nL"]; R = R[L] if wo == "L" else R[~L]; n = D["nL"] if wo == "L" else D["nT"]; v = R[:, 3]
    return dict(tpd=round(len(v) / n, 1), wr=round((v > 0).mean() * 100, 1) if len(v) else 0, pf=pf(v), pnl=round(v.sum() / n, 1))
rows = []
for sn, D in DAT.items():
    for ci, (c, zz, (em, rr), z) in enumerate(CFG):
        R = D["A"][D["idx"][ci]]; a = st(R, sn, "L"); b = st(R, sn, "T")
        rows.append(dict(Sitzung=sn, ci=ci, Chart=CHARTS[c][0], Familie="Tick" if CHARTS[c][1] == 0 else "Minute", Swing_ATR=zz, Einstieg="1 Tick" if em == 0 else f"Retr {rr}", Ziel_ATR=z or "Hoch-Test",
                         TpT_L=a["tpd"], WR_L=a["wr"], PF_L=a["pf"], PnL_L=a["pnl"], TpT_T=b["tpd"], WR_T=b["wr"], PF_T=b["pf"], PnL_T=b["pnl"]))
G = pd.DataFrame(rows); G.to_csv("nacht/r372e_grund.csv", index=False)
print(f"Varianten {len(G)} | PF_L > 1: {(G.PF_L > 1).mean():.1%} | PF_T > 1: {(G.PF_T > 1).mean():.1%} | beide: {((G.PF_L > 1) & (G.PF_T > 1)).mean():.1%}")
print("\nMedian PF Lernen | Test je Chart x Sitzung:")
P = G.groupby(["Chart", "Sitzung"]).agg(L=("PF_L", "median"), T=("PF_T", "median")).round(2); P["x"] = P.L.map("{:.2f}".format) + " | " + P["T"].map("{:.2f}".format)
print(P.x.unstack().reindex([c[0] for c in CHARTS]).to_string())
print("\nMedian PF je Einstieg / Ziel (Lernen | Test):"); print(G.groupby("Einstieg")[["PF_L", "PF_T"]].median().round(2).to_string()); print(G.groupby("Ziel_ATR")[["PF_L", "PF_T"]].median().round(2).to_string())
# Beste Lern-Regel je Sitzung x Familie, robust: Median PF_L ueber Nachbar-Charts der Familie (Tick 500-2000, Minute 1-5)
NACHB = {"Tick": ["T500", "T1000", "T1500", "T2000"], "Minute": ["M1", "M2", "M3", "M5"]}
ERG = []; WAHL = {}
for sn in SITZ:
    for fam, nb in NACHB.items():
        F = G[(G.Sitzung == sn) & G.Chart.isin(nb)]
        N = F.groupby(["Swing_ATR", "Einstieg", "Ziel_ATR"]).agg(PF_L_med=("PF_L", "median"), PF_L_min=("PF_L", "min"), TpT=("TpT_L", "median")).reset_index()
        N = N[N.TpT >= 5].sort_values("PF_L_med", ascending=False)
        if not len(N): continue
        r = N.iloc[0]; K_ = F[(F.Swing_ATR == r.Swing_ATR) & (F.Einstieg == r.Einstieg) & (F.Ziel_ATR == r.Ziel_ATR)].sort_values("PF_L", ascending=False)
        for k in K_.itertuples():
            D = DAT[sn]; R = D["A"][D["idx"][k.ci]]; L = R[:, 1] < D["nL"]
            th = np.quantile(R[L, TEMPO], 0.6) if L.sum() > 20 else np.inf; Rr = R[R[:, TEMPO] <= th]; a = st(Rr, sn, "L"); b = st(Rr, sn, "T")
            X = np.nan_to_num(R[:, FM:FM + len(MERK)]); y = (R[:, 3] > 0).astype(int)
            if L.sum() > 100:
                sc = StandardScaler().fit(X[L]); lr = LogisticRegression(C=0.05, max_iter=2000).fit(sc.transform(X[L]), y[L]); s = lr.predict_proba(sc.transform(X))[:, 1]
                thm = np.quantile(s[L], 0.4); Rm = R[s >= thm]; am = st(Rm, sn, "L"); bm = st(Rm, sn, "T")
            else: am = bm = dict(tpd=0, wr=0, pf=np.nan, pnl=0)
            ERG.append(dict(Sitzung=sn, Chart=k.Chart, Regel=f"Swing {k.Swing_ATR} ATR, {k.Einstieg}, Ziel {k.Ziel_ATR}", Robust_PF_L_med=round(r.PF_L_med, 2),
                            ohne_L=f"{k.PF_L:.2f} ({k.TpT_L}/T, {k.WR_L:.0f}%)", ohne_T=f"{k.PF_T:.2f} ({k.TpT_T}/T, {k.WR_T:.0f}%, {k.PnL_T:+.0f}$)",
                            ruhig_L=f"{a['pf']:.2f} ({a['tpd']}/T)", ruhig_T=f"{b['pf']:.2f} ({b['tpd']}/T, {b['wr']:.0f}%, {b['pnl']:+.0f}$)",
                            Modell_L=f"{am['pf']:.2f} ({am['tpd']}/T)", Modell_T=f"{bm['pf']:.2f} ({bm['tpd']}/T, {bm['wr']:.0f}%, {bm['pnl']:+.0f}$)", ci=k.ci, PF_T=k.PF_T, PF_T_ruhig=b["pf"], PF_T_mod=bm["pf"]))
E = pd.DataFrame(ERG); E.to_csv("nacht/r372e_wahl.csv", index=False)
print("\n=== Beste LERN-Regel je Sitzung x Familie (robust ueber Nachbar-Charts), alle Charts der Familie: ohne / ruhig / Modell -> TEST ===")
print(E.drop(columns=["ci", "PF_T", "PF_T_ruhig", "PF_T_mod"]).to_string(index=False))
print("\nAnteil TEST PF > 1: ohne", f"{(E.PF_T > 1).mean():.0%}", "| ruhig", f"{(E.PF_T_ruhig > 1).mean():.0%}", "| Modell", f"{(E.PF_T_mod > 1).mean():.0%}")
print("Median TEST PF: ohne", E.PF_T.median(), "| ruhig", E.PF_T_ruhig.median(), "| Modell", E.PF_T_mod.median())
