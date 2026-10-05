# Runde 445: GAMMA-HEDGING-EFFEKT (Baltussen/Da/Lammers/Martens 2021): Tagesrendite bis kurz vor Schluss setzt sich in den letzten 15-30 Min fort
#   (Haendler mit negativem Gamma sichern nach). Signal: Rendite Vortagesschluss (16:00) bzw. 09:30 -> Einstiegszeit (15:00/15:30/15:45), Mindestbetrag 0 / 0,5 / 1 %%.
#   Handel in Signalrichtung Markt +1 Tick bis 15:59 (-1 Tick), 0,5 Pkt Gebuehr. 3 Teile + Monatsbild. Kontrolle: Gegenrichtung.
import sys, itertools; _s = open("nacht/r428_grosssuche.py").read(); exec(_s[:_s.rindex('\nif __name__')])
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken(); O, C, tod = B["O"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64); tage = np.unique(tag); nT = len(tage)
    g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; rows = []
    vortag = {}
    for k in tage:
        ii = np.flatnonzero((tag == k) & (tod < 960));
        if len(ii): vortag[k] = C[ii[-1]]
    for ref, ein, mind, mod in itertools.product(("Vortagesschluss", "09:30"), (900, 930, 945), (0.0, 0.005, 0.01), ("mit", "gegen")):
        v = []; tv = []
        for j, k in enumerate(tage):
            ii = np.flatnonzero(tag == k); t_ = tod[ii]
            if ref == "Vortagesschluss":
                if j == 0 or tage[j - 1] not in vortag: continue
                r0 = vortag[tage[j - 1]]
            else:
                a = np.flatnonzero(t_ >= 570)
                if not len(a): continue
                r0 = O[ii[a[0]]]
            e_i = np.flatnonzero(t_ >= ein); x_i = np.flatnonzero(t_ <= 959)
            if not len(e_i) or not len(x_i) or t_[e_i[0]] > ein + 2: continue
            ie = ii[e_i[0]]; ix = ii[x_i[-1]]; ret = C[ie - 1] / r0 - 1
            if abs(ret) < mind or ret == 0: continue
            d = np.sign(ret) * (1 if mod == "mit" else -1); v.append((((C[ix] - d * TK) - (O[ie] + d * TK)) * d - 0.5) * 2.0); tv.append(k)
        v = np.array(v); tv = np.array(tv)
        rows.append((ref, f"{ein // 60:02d}:{ein % 60:02d}", mind, mod, len(v), (v > 0).mean(), pf(v[tv < g1]), pf(v[(tv >= g1) & (tv < g2)]), pf(v[tv >= g2]), pf(v), v.mean()))
    R = pd.DataFrame(rows, columns=["Bezug", "Einstieg", "Mindest_Rendite", "Modus", "Trades", "WR", "PF1", "PF2", "PF3", "PF_ges", "USD_je_Trade"])
    print(R.round(2).to_string(index=False)); R.to_csv("nacht/r445_gamma.csv", index=False)
