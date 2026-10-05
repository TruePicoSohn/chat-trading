# Runde 423 (Nutzer: "analysiere die CSV und versteh, wie man es besser definieren und erkennen kann, um genau die Trades zu machen"):
#   Teil 1: TradingView-Exporte (Direct Break Box 3, Sep/Okt; Export 2 Box 10, Jan-Aug): Gewinner vs Verlierer nach Uhrzeit/Sitzung/Wochentag/Richtung/Dauer/Vorverlusten.
#   Teil 2: dieselben Signale mit ECHTER Fuellung (Market, Stop 2 Steine auf 1-Min-Schluss + Notstop), Merkmale beim Einstieg; lesbarer Entscheidungsbaum
#           lernt Jan-Jun, Pruefung Jul-Sep. Regeln werden im Klartext ausgegeben.
import sys; _s = open("nacht/r421_meta_ml.py").read(); exec(_s[:_s.rindex('\nif __name__')])
from sklearn.tree import DecisionTreeRegressor, export_text
def teil1(datei, name):
    t = pd.read_csv(datei, parse_dates=["zeit"]); t["pnl1"] = t.pkt * 2 - 1
    t["std"] = t.zeit.dt.hour; t["sitzung"] = np.where((t["std"] >= 18) | (t["std"] < 3), "Asien", np.where(t["std"] < 9, "London", np.where(t["std"] < 16, "NY", "16-18")))
    t["wtag"] = t.zeit.dt.day_name(); t["vorverluste"] = 0
    s = 0; vv = []
    for x in t.pnl1: vv.append(s); s = s + 1 if x <= 0 else 0
    t["vorverluste"] = np.minimum(vv, 6)
    print(f"\n######## Teil 1: {name} ({len(t)} Trades, TradingView-Fuellung, je 1 MNQ) ########")
    print(f"Gewinner {(t.pnl1 > 0).mean():.0%} | Median-Gewinn {t.pkt[t.pkt > 0].median():.1f} Pkt | Median-Verlust {t.pkt[t.pkt <= 0].median():.1f} Pkt | Top-10 %% der Trades bringen {t.pnl1.nlargest(len(t) // 10).sum() / t.pnl1[t.pnl1 > 0].sum():.0%} des Bruttogewinns")
    for col in ("sitzung", "wtag", "dir", "vorverluste"):
        g = t.groupby(col).pnl1.agg(["count", lambda v: (v > 0).mean(), lambda v: pf(v.values), "sum"]); g.columns = ["Trades", "WR", "PF", "Summe"]
        print(f"-- nach {col}:"); print(g.round(2).to_string())
def main():
    teil1("nacht/tv_export/tv_trades_directbreak_aufbereitet.csv", "ChatGPT Direct Break, Renko 3")
    teil1("nacht/tv_export/tv_trades_2026-10-05_aufbereitet.csv", "Export 2, Renko 10")
    Z = pd.Timestamp("2026-01-02"); A = {k: [] for k in ("px", "am", "vw", "cd", "cv", "op")}; cdo = 0.0; cvo = 0.0
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag_ml(tg_)
        if r is None: continue
        px_, mi_, vw_, cd_, cv_, op_ = r; d0 = (pd.Timestamp(tg_) - Z).days
        A["px"].append(px_); A["am"].append(mi_ + d0 * 1440); A["vw"].append(vw_); A["cd"].append(cd_ + cdo); A["cv"].append(cv_ + cvo); A["op"].append(np.full(len(px_), op_, np.float32))
        cdo += float(cd_[-1]); cvo += float(cv_[-1])
    g = globals(); g["px"] = np.concatenate(A["px"]); g["am"] = np.concatenate(A["am"]); g["vw"] = np.concatenate(A["vw"]); g["cd"] = np.concatenate(A["cd"]).astype(np.float64)
    g["cv"] = np.concatenate(A["cv"]).astype(np.float64); g["op"] = np.concatenate(A["op"]); del A
    g["Z"] = Z; src = open("nacht/r421_meta_ml.py").read(); i0 = src.index("    def merkmale"); i1 = src.index("    ERG = []"); exec("\n".join(l[4:] for l in src[i0:i1].splitlines()), g)
    for box, L in ((3.0, 5), (10.0, 5), (6.0, 7)):
        r, isig, dr, sw, seit, tempo = signale(px, am, box, L); ok = ~np.isnan(r); r, isig, dr, sw, seit, tempo = r[ok], isig[ok], dr[ok], sw[ok], seit[ok], tempo[ok]
        X = g["merkmale"](isig, dr, sw, seit, tempo, box); y = r * 2 - 1.0; mon = np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in am[isig]])
        tr = mon <= "2026-06"; te = ~tr; nTL = len(set((am[isig[tr]] // 1440).tolist())); nTT = len(set((am[isig[te]] // 1440).tolist()))
        print(f"\n######## Teil 2: Box {box:g} L{L}, ECHTE Fuellung: {len(y)} Trades | Lernen Jan-Jun PF {pf(y[tr]):.2f} | Test Jul-Sep PF {pf(y[te]):.2f} ########")
        winner = y > 0
        d = pd.DataFrame({c: [X[c][winner & tr].median(), X[c][~winner & tr].median()] for c in X.columns}, index=["Gewinner", "Verlierer"]).T
        print("Median der Merkmale (Lernzeitraum):"); print(d.round(2).to_string())
        for ml in (150, 300):
            t_ = DecisionTreeRegressor(max_depth=3, min_samples_leaf=ml, random_state=0).fit(X[tr], y[tr])
            blatt_L = t_.apply(X[tr]); blatt_T = t_.apply(X[te]); gute = [b for b in np.unique(blatt_L) if y[tr][blatt_L == b].mean() > 0.5]
            sL = np.isin(blatt_L, gute); sT = np.isin(blatt_T, gute)
            print(f"\n-- Entscheidungsbaum (min. {ml} Trades je Blatt): Blaetter mit Ø > +0,5 $ im Lernen -> nur diese handeln")
            print(f"   Lernen: {sL.sum() / nTL:.1f} Trades/Tag PF {pf(y[tr][sL]):.2f} | TEST (ungesehen): {sT.sum() / nTT:.1f} Trades/Tag PF {pf(y[te][sT]):.2f} WR {(y[te][sT] > 0).mean():.0%} {y[te][sT].sum() / nTT:+.1f} $/Tag")
            if ml == 150: print("   Regeln:"); print("   " + export_text(t_, feature_names=list(X.columns), decimals=2).replace("\n", "\n   "))
main()
