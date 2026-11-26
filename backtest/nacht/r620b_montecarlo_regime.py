# r620b: Gegenprobe zu r620 - dieselbe LucidFlex-Monte-Carlo, aber mit Trades aus dem Python-Backtest (MNQ, Kosten 1,74 Pkt schon abgezogen, Kommission 0):
# Kerzenschluss M3 (wie der MT5-Test) und Standard 1 Min Stop-Order, jeweils fuer die SCHWAECHEREN Jahre 2021-23 und die STARKEN Jahre 2024-26.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; m = {"__name__": "modul"}                                   # getrennte Namensraeume (beide nutzen z. B. "O")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r618_zeitrahmen.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
    exec(open("nacht/r620_montecarlo_lucidflex.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)
P = dict(g["BASIS"], eine=True); TAGZ = pd.Series(g["JA"], index=g["TAG"]).groupby(level=0).first()

def angenommen(T):
    acc = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        of = []; an = []; n = 0
        for x in G.itertuples():
            of = [o for o in of if o.j_aus > x.j_ein]; geschl = sum(u for ja, u in an if ja <= x.j_ein)
            if geschl <= -P["limit"] or n >= P["maxT"] or of: continue
            acc.append((tag, x.pkt, x.R)); of.append(x); an.append((x.j_aus, x.pkt * 6)); n += 1
    return acc

def tage_liste(acc, j0, j1):
    alle = pd.bdate_range(f"{j0}-01-01", f"{j1}-12-31" if j1 < 2026 else "2026-11-23"); pos = {(t - pd.Timestamp("2000-01-01")).days: i for i, t in enumerate(alle)}
    L = [[] for _ in alle]
    for tag, p, r in acc:
        if tag in pos: L[pos[tag]].append((p, r))
    return L

z = []
for nm, T in (("Kerzenschluss M3", g["kandidaten_tf"](P, 3, 2021, 2026)), ("Standard 1 Min Stop-Order", g["kandidaten"](P, 2021, 2026))):
    acc = angenommen(T)
    for j0, j1 in ((2021, 2023), (2024, 2026)):
        m["TAGE"] = tage_liste(acc, j0, j1); pk = sum(p for tg in m["TAGE"] for p, _ in tg)
        for N in (2, 3, 4):
            R = m["mc"](N, False, 150.0)
            s = m["zus"](R, f"{nm} {j0}-{j1 % 100:02d}, {N} MNQ")
            z.append({k: s[k] for k in ("Einstellung", "Netto Median $", "5 %", "95 %", "P(Netto>0) %", "Evals gekauft", "Auszahlungen", "Ausz. $", "Gebuehren $", "P(>=1 Ausz.) %")} | {"Pkt/Kontrakt im Zeitraum": round(pk)})
R = pd.DataFrame(z); pd.set_option("display.width", 250); print(R.to_string(index=False)); R.to_csv("nacht/r620b_montecarlo_regime.csv", index=False)
