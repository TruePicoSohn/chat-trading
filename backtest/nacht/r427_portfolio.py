# Runde 427 (Nutzer: "du kannst es besser"): PORTFOLIO aus zwei geprueften, echten Strategien statt Jagd nach PF 4.
#   S1 = r413 Asien+London CHoCH-Trend + Limit-Ruecksetzer (Tick-Renko), Walk-Forward-Trades Apr-Sep (WF-Zufallstest bestanden, p 0,010).
#   S2 = r417 CHoCH auf 1-Min-Renko, Limit-Einstieg, Schlusskurs-Stop, ganzer Tag, Walk-Forward-Trades Apr-Sep (r419_wf_trades.csv).
#   Tages-PnL je 1 MNQ, Korrelation, Kennzahlen einzeln/kombiniert, Prop 50K/2.000 $ (EOD-Trailing, fest ab Start) mit Tagesgrenze, Monte-Carlo.
import sys; _s = open("nacht/r413_london_plus.py").read(); exec(_s[:_s.rindex('\nif __name__')])
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    MON = [d[0][:7] for d in DATA]
    GG = [grid_tag(px, mi) for tg, px, mi in DATA]
    p1, v1, wahl, tage1 = wf(GG, MON, "Asien+London 18-9:30")
    S1 = pd.DataFrame({"tag": tage1, "pnl": v1}); S1.to_csv("nacht/r427_s1_trades.csv", index=False)
    S2 = pd.read_csv("nacht/r419_wf_trades.csv")[["tag", "pnl1"]].rename(columns={"pnl1": "pnl"})
    print(f"S1 Asien+London: {len(S1)} Trades PF {pf(S1.pnl.values):.3f} | S2 Renko6: {len(S2)} Trades PF {pf(S2.pnl.values):.3f}", flush=True)
    alle = sorted(set(S1.tag) | set(S2.tag)); d1 = S1.groupby("tag").pnl.sum().reindex(alle, fill_value=0); d2 = S2.groupby("tag").pnl.sum().reindex(alle, fill_value=0)
    print(f"Handelstage {len(alle)} ({alle[0]}..{alle[-1]}) | Korrelation der Tages-PnL: {np.corrcoef(d1, d2)[0, 1]:+.2f}")
    def kz(d, name):
        eq = d.cumsum(); dd = (eq - eq.cummax()).min()
        return dict(Strategie=name, PnL_Tag=round(d.mean(), 1), Std_Tag=round(d.std(), 1), Sharpe_Jahr=round(d.mean() / d.std() * np.sqrt(252), 2), max_Rueckgang=round(dd), Plus_Tage=f"{(d > 0).mean():.0%}",
                    schlechtester_Tag=round(d.min()), Gewinn_zu_Rueckgang=round(d.sum() / -dd, 2))
    K = [kz(d1, "S1 Asien+London (1 MNQ)"), kz(d2, "S2 Renko6 ganzer Tag (1 MNQ)"), kz(d1 + d2, "Portfolio S1+S2 (je 1 MNQ)")]
    pd.set_option("display.width", 220); print(); print(pd.DataFrame(K).to_string(index=False))
    T1 = S1.assign(s=1); T2 = S2.assign(s=2); TT = pd.concat([T1, T2])
    TAGE = {nm: [g.pnl.values for _, g in df.groupby("tag")] for nm, df in (("S1", T1), ("S2", T2))}
    TAGE["S1+S2"] = [TT[TT.tag == t].pnl.values for t in alle]
    def kappen(d, X):
        out = []; s = 0.0
        for x in d:
            out.append(x); s += x
            if X and s <= -X: break
        return np.array(out)
    def prop(tl):
        bal = 50000.0; hoch = bal
        for d in tl:
            for x in d:
                bal += x
                if bal <= min(hoch - 2000, 50100): return bal - 50000, True
            hoch = max(hoch, bal)
        return bal - 50000, False
    rng = np.random.default_rng(3)
    print("\nProp 50K / 2.000 $ (Monte-Carlo 60 Handelstage, 3.000 Laeufe), je Strategie 1 MNQ:")
    for nm in ("S1", "S2", "S1+S2"):
        for X in (0, 150, 250):
            D = [kappen(d, X) for d in TAGE[nm]]; mc = [prop([D[k] for k in rng.integers(0, len(D), 60)]) for _ in range(3000)]
            print(f"  {nm:6s} Tagesgrenze {('keine' if X == 0 else f'-{X} $'):>7s}: gesprengt {np.mean([b for a, b in mc]):5.1%} | Median-Gewinn {np.median([a for a, b in mc]):+6.0f} $ | 10% {np.quantile([a for a, b in mc], 0.1):+6.0f} $", flush=True)
