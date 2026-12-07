# r929: Bot-Gewichtung im FTMO-Konto. Vorab r929_vorab.json. Aufruf: cd backtest/nacht && python3 r929_gewichtung.py
import itertools, numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
B = pd.read_parquet("r836_bots.parquet").reindex(dt).fillna(0)
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
orb = (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0); kad = ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
def setze(wN, wG, wB, wU, wO):
    globals()["Y"] = (wN * (B.NASDAQ_CASH + kad) + wG * B.GOLD + wB * (B.BTC + l20) + wU * B.USDJPY + wO * orb).rename("y")
    globals()["C"] = wN * B.cR9 + wG * B.cGold
GIT = list(itertools.product([0.75, 1.0], [0.5, 0.75, 1.0, 1.25], [0.5, 1.0, 1.5, 2.0], [0.5, 1.0, 1.5], [0.75, 1.0]))
setze(1, 1, 1, 1, 1); B0 = lauf("2021-01-01", "2023-12-31", "C0", n=500); v0 = (B0.verl > 0).mean(); a0 = B0.summe.median()
q(f"r929 - Basis LERNEN 2021-23: {a0 / 48:,.0f} $/Mon, Verlust {v0:.0%} | {len(GIT)} Kombinationen")
R = []
for w in GIT:
    setze(*w); E = lauf("2021-01-01", "2023-12-31", "C0", n=500); R.append(dict(w=w, a=E.summe.median(), v=(E.verl > 0).mean()))
R = pd.DataFrame(R); ok = R[R.v <= v0]; best = ok.sort_values("a", ascending=False).head(5)
q("  beste 5 im Lernen (Verlust <= Basis): " + " | ".join(f"N{w[0]} G{w[1]} B{w[2]} U{w[3]} O{w[4]}: {a / 48:,.0f} $ ({v:.0%})" for w, a, v in zip(best.w, best.a, best.v)))
wsel = best.w.iloc[0]
for nm, w in (("Basis", (1, 1, 1, 1, 1)), ("Auswahl", wsel)):
    setze(*w); r = [f"PRUEFEN {nm} {w}:"]
    for von, bis, zn in (("2024-01-01", "2026-12-31", "2024-26"), ("2021-01-01", "2026-12-31", "2021-26")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: {E.summe.median() / 48:,.0f} $/Mon, Verlust {(E.verl > 0).mean():.0%}"); globals()[f"E_{nm}_{zn}"] = E
    r.append(f"schlechtester Tag 2021-26 {(Y + C)[dt >= '2021-01-01'].min():+,.0f}"); q(" | ".join(r))
a, b = globals()["E_Basis_2024-26"], globals()["E_Auswahl_2024-26"]
ok_ = b.summe.median() > a.summe.median() and (b.verl > 0).mean() <= (a.verl > 0).mean() + 0.02
q(f"  -> {'BESTANDEN' if ok_ else 'nicht bestanden'}")
R.assign(w=R.w.astype(str)).to_csv("r929_gitter.csv", index=False); open("r929_log.txt", "w").write("\n".join(LOG) + "\n")
