# r680: Nutzer: MT5-Bericht "Gold Alt Neu 2026" (XAUUSD M1 2026-01-01..2026-11-25, NEU 0,6 + ALT 0,6 Lot) -> LucidFlex wie r679 und Monte-Carlo.
# Monte-Carlo: 3.000 Jahre zu 252 Handelstagen; jeder Tag hat mit der Haeufigkeit aus dem Bericht einen Trade, Ergebnis + Risiko zufaellig aus den Bericht-Trades
# (mit Zuruecklegen). Je Pfad ein LucidFlex-Konto (r639-Regeln) -> Auszahlungen, Evals, Netto. Vergleich: dieselbe Rechnung mit den Trades 2023-26 (r679-Bericht).
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r679_lucid_aus_mt5.py").read().rsplit('if __name__ == "__main__":', 1)[0]; exec(src)
D26 = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/52411916-gold_2026_1_min.xlsx"
D2326 = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/f934cc03-neue_gold1min_gnv.xlsx"
SZ = [("150K", "wie Bericht: NEU 6 + ALT 6 MGC", 1.0, False), ("150K", "NEU 2 + ALT 2 MGC", 1 / 3, False), ("150K", "nur NEU 2 MGC", 1 / 3, True), ("50K", "NEU 1 + ALT 1 MGC", 1 / 6, False)]


def trades_sz(T, f, nur_neu):
    out = []
    for r in T.itertuples():
        beide = "NEU" in r.teil
        if nur_neu and not beide: continue
        k = f * (0.5 if nur_neu else 1.0); out.append((r.datum, r.gewinn * k - 1.24 * r.lots * 10 * k, r.risiko * k))
    return out


def montecarlo(tr, p_tag, K, pess, n=3000, tage=252, seed=680):
    rng = np.random.default_rng(seed); g = np.array([t[1] for t in tr]); rk = np.array([t[2] for t in tr]); res = []
    for _ in range(n):
        hat = rng.random(tage) < p_tag; idx = rng.integers(0, len(g), tage)
        tg = [[(g[idx[t]], rk[idx[t]])] if hat[t] else [] for t in range(tage)]
        st, _ = lauf(tg, list(range(tage)), K, pess); res.append((st["ausz"], st["ausz_usd"], st["evals"], st["ausz_usd"] - st["evals"] * K["preis"]))
    return np.array(res)


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T26 = lese(D26); T23 = lese(D2326)
    bt26 = len(pd.bdate_range(T26.datum.min(), "2026-11-25")); bt23 = len(pd.bdate_range(T23.datum.min(), "2026-11-25"))
    print(f"2026: {len(T26)} Trades, Summe {T26.gewinn.sum():,.0f} $, PF {T26.gewinn[T26.gewinn > 0].sum() / -T26.gewinn[T26.gewinn < 0].sum():.2f}, Trade-Tage {100 * T26.datum.nunique() / bt26:.0f} %")
    print(f"2023-26: {len(T23)} Trades, Summe {T23.gewinn.sum():,.0f} $, PF {T23.gewinn[T23.gewinn > 0].sum() / -T23.gewinn[T23.gewinn < 0].sum():.2f}, Trade-Tage {100 * T23.datum.nunique() / bt23:.0f} %")
    # ---------- tatsaechlicher Ablauf 2026
    kal = list(pd.bdate_range(T26.datum.min(), T26.datum.max())); rows = []
    for gr, nm, f, nn in SZ:
        tage = {}
        for d, g, rk in trades_sz(T26, f, nn): tage.setdefault(d, []).append((g, rk))
        tg = [tage.get(d, []) for d in kal]
        for pess in (True, False):
            st, ev = lauf(tg, kal, GR[gr], pess); E = pd.DataFrame(ev, columns=["datum", "art", "betrag"]); A = E[E.art == "Auszahlung"]; B = E[E.art == "bestanden"]
            rows.append(dict(Konto=gr, Groesse=nm, Pruefung="voller Stop" if pess else "Trade-Ende", Evals=st["evals"], bestanden=st["bestanden"],
                             geplatzt=st["platzt_eval"] + st["platzt_funded"], Eval_bestanden_am=", ".join(str(x.date()) for x in B.datum),
                             Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]), Netto=round(st["ausz_usd"] - st["evals"] * GR[gr]["preis"]),
                             Auszahlungstage=", ".join(f"{x.strftime('%d.%m.')}" for x in A.datum)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r680_lucid_2026.csv", index=False); print("\nTATSAECHLICH 2026 (Jan-Nov):"); print(R.to_string(index=False))
    # ---------- Monte-Carlo
    zz = []
    for basis, T, bt in (("2026", T26, bt26), ("2023-26", T23, bt23)):
        p_tag = T.datum.nunique() / bt
        for gr, nm, f, nn in SZ:
            tr = trades_sz(T, f, nn); p = p_tag * (T[T.teil.str.contains("NEU")].datum.nunique() / T.datum.nunique() if nn else 1.0)
            for pess in (True, False):
                M = montecarlo(tr, p, GR[gr], pess)
                zz.append(dict(Basis=basis, Konto=gr, Groesse=nm, Pruefung="voller Stop" if pess else "Trade-Ende",
                               Auszahlungen_Median=int(np.median(M[:, 0])), Auszahlungen_5_95=f"{int(np.quantile(M[:, 0], 0.05))}-{int(np.quantile(M[:, 0], 0.95))}",
                               Evals_Median=int(np.median(M[:, 2])), Evals_95=int(np.quantile(M[:, 2], 0.95)),
                               Netto_Median=int(np.median(M[:, 3])), Netto_5=int(np.quantile(M[:, 3], 0.05)), Netto_95=int(np.quantile(M[:, 3], 0.95)),
                               P_mind_1_Auszahlung=f"{100 * np.mean(M[:, 0] >= 1):.0f} %", P_Verlust=f"{100 * np.mean(M[:, 3] < 0):.0f} %"))
        print(f"  Monte-Carlo {basis} fertig", flush=True)
    Z = pd.DataFrame(zz); Z.to_csv("nacht/r680_montecarlo.csv", index=False); print("\nMONTE-CARLO je 12 Monate (3.000 Laeufe):"); print(Z.to_string(index=False))
