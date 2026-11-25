# r603: Nutzer: "die 600 max loss greift nicht?" - Tagessperre (nur geschlossene Verluste, keine Zwangsschliessung) vs. echter Tages-Not-Aus inkl. offener Verluste
# (Pine: Pruefung zum Kerzenschluss, Schliessen zur naechsten Eroeffnung, 1 Tick Schlupf) vs. kleinere Kontraktzahl. NUR 2 Jahre Ticks, Fassung 5, 1-Min-Kerzen aus Ticks.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0]
for alt in ('tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOM, R=abs(e - sl)))', 'tr.append(dict(tag=tag, bot="B", d=d, j_ein=k, j_aus=kx, pkt=p - KOM, R=abs(e - sl)))'):
    assert src.count(alt) == 1; src = src.replace(alt, alt[:-2] + ", e=e))")
g = {"__name__": "modul"}; exec(src, g)
O, C, TAG, MI = g["O"], g["C"], g["TAG"], g["MI"]; TK, KOM = 0.25, 1.24

def tage_lauf(T, qty, sperre, notaus, eine=False):
    """Fassung-5-Regeln Minute fuer Minute: Tagessperre nach geschlossenen Verlusten; Not-Aus: Tages-P&L (geschlossen + offen zum Kerzenschluss) <= -notaus -> alles zu."""
    aus = []
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        G = list(G.itertuples()); k0 = min(r.j_ein for r in G); k1 = max(r.j_aus for r in G)
        offen = []; geschl = 0.0; gesperrt = False; i = 0
        for k in range(k0, k1 + 1):
            for r in [o for o in offen if o.j_aus <= k]:                                   # eigene Ausstiege (Stop/Ziel/15:55)
                usd = r.pkt * 2 * qty; geschl += usd; aus.append(dict(tag=tag, usd=usd, art="normal")); offen.remove(r)
            while i < len(G) and G[i].j_ein == k:                                            # neue Einstiege zur Eroeffnung von k
                r = G[i]; i += 1
                if gesperrt or (sperre and geschl <= -sperre): continue
                if eine and offen: continue
                if any(o.d != r.d for o in offen): continue
                offen.append(r)
            while i < len(G) and G[i].j_ein < k: i += 1
            if notaus and offen and not gesperrt:
                mtm = sum((C[k] - o.e) * o.d * 2 * qty for o in offen)
                if geschl + mtm <= -notaus and k + 1 < len(O):
                    for o in offen:
                        usd = ((O[k + 1] - o.d * TK - o.e) * o.d - KOM) * 2 * qty; geschl += usd; aus.append(dict(tag=tag, usd=usd, art="Not-Aus"))
                    offen = []; gesperrt = True
        for r in offen: aus.append(dict(tag=tag, usd=r.pkt * 2 * qty, art="normal"))
    return pd.DataFrame(aus)

if __name__ == "__main__":
    pd.set_option("display.width", 230); pf = g["pf"]
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-12-01") - pd.Timestamp("2000-01-01")).days)))
    P = dict(g["BASIS"], eine=False, bBis=720, limit=600.0); T = g["kandidaten"](P); J2 = g["J2"]; z = []
    for nm, q, sp, na_, ein in (("Fassung 5 (3 MNQ, Tagessperre 600)", 3, 600, 0, False), ("+ Not-Aus 950 $ (MFFU)", 3, 600, 950, False), ("+ Not-Aus 600 $", 3, 600, 600, False),
                                ("2 MNQ je Bot, Tagessperre 400", 2, 400, 0, False), ("2 MNQ, nur eine Position, Sperre 400", 2, 400, 0, True),
                                ("3 MNQ, nur eine Position, Not-Aus 600", 3, 600, 600, True)):
        X = tage_lauf(T, q, sp, na_, ein); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0)
        sh = lambda m: round(y[m].mean() / y[m].std() * np.sqrt(252), 2)
        z.append({"Variante": nm, "Trades": len(X), "Not-Aus-Schliessungen": int((X.art == "Not-Aus").sum()), "PF": round(pf(X.usd.values), 2),
                  "Sharpe J1": sh(kal < J2), "Sharpe J2": sh(kal >= J2), "$/Monat": round(y.sum() / 24), "schlechtester Tag $": round(y.min()),
                  "Tage < -600 $": int((y < -600).sum()), "Tage < -1.000 $": int((y < -1000).sum()), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min())})
    R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r603_not_aus.csv", index=False)
