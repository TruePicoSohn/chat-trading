# r618: Kern-Bot F5 im KERZENSCHLUSS-MODUS (MT5-EA v1.20, Schalter "Nur zum Kerzenschluss handeln") auf verschiedenen Zeitrahmen - Nutzer: "teste auch parallel
# auf andere Zeit-Charts". Nur MNQ 2021-heute, Logik wie r606, Kosten 1,74 Pkt, 3 MNQ, nur eine Position, Tagessperre 600 $. ATR/Vortageslevel aus Minuten (wie EA).
# Kerzen = Minuten zu tf-Kerzen ab Mitternacht NY gebuendelt (Vantage-Server = NY+7, fuer tf in {1,2,3,5,6,10,15,30} identisch ausgerichtet, Kerze beginnt 09:30).
#   A: Kerze, in der 09:44 liegt (Start < 09:45 <= Ende); Bewegung Schluss - Eroeffnung 09:30 > 0,15 ATR -> Einstieg zur Eroeffnung der naechsten Minute nach der
#      Kerze, Stop 0,25 ATR / Ziel 2R ab Kerzenschluss.
#   B: erste Kerze im Fenster 09:30-12:00 (Kerzenstart), deren Hoch das Vortageshoch beruehrt (bzw. Tief): SCHLIESST sie >= Level + 1 Tick -> Einstieg zur naechsten
#      Minute, Stop 0,3 ATR (max 150) / Ziel 2R ab Kerzenschluss; sonst heute nichts auf dieser Seite. Vor-Pruefung: Kerze, die um 09:30 endet, Schluss schon jenseits -> nichts.
#   Stop/Ziel beim Broker -> Minutenpfad. Zeitausstieg zur Eroeffnung der Minute nach der Kerze, in der 15:54 liegt.
# VORAB festgelegt: Ein Zeitrahmen gilt nur als "gleichwertig oder besser", wenn PF UND Sharpe in 2021-23 UND 2024-26 >= Standard (1 Min, Stop-Order, getestet).
# Selbsttest: Kerzenschluss-Modus mit tf=1 muss bei A Trade fuer Trade dem Standard entsprechen (B unterscheidet sich absichtlich).
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
TFS = (1, 2, 3, 5, 6, 10, 15, 30); TICK = 0.25

def kandidaten_tf(P, tf, j0, j1):
    tr = []; spannen = []; vor = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None and j0 <= JA[r[0]] <= j1 and MI[r[0]] == 570:
            ks = MI[ii] // tf; grenzen = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]]); bars = []
            for g0, g1 in zip(grenzen, np.r_[grenzen[1:], len(ii)]):
                jj = ii[g0:g1]; bars.append((int(ks[g0]) * tf, O[jj[0]], H[jj].max(), L[jj].min(), C[jj[-1]], int(jj[-1])))
            bs = {s: x for x in bars for s in [x[0]]}
            def naechste(jl): return jl + 1 if jl + 1 < b else None
            sx = (954 // tf) * tf; ende = None
            if sx in bs and naechste(bs[sx][5]) is not None: ende = naechste(bs[sx][5])
            if ende is None: ende = int(r[-1])
            rO = O[r[0]]
            # A
            sa = ((570 + P["aMin"] - 1) // tf) * tf
            if sa in bs and sa >= 570:
                _, o_, h_, l_, c_, jl = bs[sa]; mv = c_ - rO; je = naechste(jl)
                if je is not None and je < ende and abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv)); R = P["aStop"] * atr
                    if 4 <= R <= P["rMax"]:
                        sl = c_ - d * R; tp = c_ + d * P["aZiel"] * R; e = O[je]
                        p, kx = ausstieg(je, e, d, sl, tp, ende); tr.append(dict(tag=tag, bot="A", d=d, j_ein=je, j_aus=kx, pkt=p - KOST, R=abs(e - sl)))
            # B
            RB = min(max(P["bStop"] * atr, 4), P["rMax"]); sv = ((570 - 1) // tf) * tf
            for lv, d in ((vor[0], 1), (vor[1], -1)):
                if sv in bs and sv < 570 and ((d == 1 and bs[sv][4] >= lv) or (d == -1 and bs[sv][4] <= lv)): continue
                for s_, o_, h_, l_, c_, jl in bars:
                    if s_ < 570 or s_ >= P["bBis"]: continue
                    if (d == 1 and h_ >= lv) or (d == -1 and l_ <= lv):
                        if (d == 1 and c_ >= lv + TICK) or (d == -1 and c_ <= lv - TICK):
                            je = naechste(jl)
                            if je is not None and je < ende:
                                sl = c_ - d * RB; tp = c_ + d * P["bZiel"] * RB; e = O[je]
                                p, kx = ausstieg(je, e, d, sl, tp, ende); tr.append(dict(tag=tag, bot="B", d=d, j_ein=je, j_aus=kx, pkt=p - KOST, R=abs(e - sl)))
                        break
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min())
    return pd.DataFrame(tr).dropna()

if __name__ == "__main__":
    pd.set_option("display.width", 250); P = dict(BASIS, eine=True)
    T0 = kandidaten(P, 2021, 2026); T1 = kandidaten_tf(P, 1, 2021, 2026)
    a0 = T0[T0.bot == "A"].reset_index(drop=True); a1 = T1[T1.bot == "A"].reset_index(drop=True)
    ok = len(a0) == len(a1) and (a0.j_ein.values == a1.j_ein.values).all() and np.allclose(a0.pkt.values, a1.pkt.values)
    print(f"SELBSTTEST A (Kerzenschluss tf=1 vs Standard): {len(a1)} vs {len(a0)} Trades -> {'OK' if ok else 'ABWEICHUNG'}"); assert ok
    z = []
    for nm, T in [("Standard: 1 Min, Stop-Order (getestet)", T0)] + [(f"Kerzenschluss M{tf}", kandidaten_tf(P, tf, 2021, 2026)) for tf in TFS]:
        for zr in ((2021, 2023), (2024, 2026), (2021, 2026)):
            Tz = T[pd.Series(T.tag.values).map(pd.Series(JA, index=TAG).groupby(level=0).first()).between(*zr).values]
            k = kennz(Tz, P, zr); z.append({"Variante": nm, "Zeitraum": f"{zr[0]}-{zr[1] % 100:02d}", **{x: k[x] for x in ("Trades", "PF", "Sharpe", "$/Monat", "max. Rueckgang $")}})
        print(nm, "fertig", flush=True)
    R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r618_zeitrahmen.csv", index=False)
    S = R[R.Variante.str.startswith("Standard")].set_index("Zeitraum")
    for nm in R.Variante.unique()[1:]:
        V = R[R.Variante == nm].set_index("Zeitraum")
        gut = all(V.loc[p, "PF"] >= S.loc[p, "PF"] and V.loc[p, "Sharpe"] >= S.loc[p, "Sharpe"] for p in ("2021-23", "2024-26"))
        print(f"{nm}: {'gleichwertig oder besser (beide Zeitraeume)' if gut else 'schlechter als Standard'}")
