# r622: Kern-Bot auf BTC auf allen passenden Zeitrahmen (Nutzer: "jetzt mit Bitcoin auf alle Zeit-Charts"). Binance BTCUSDT 1-Min 2021-01..2026-10 (wie r615).
# Standard (B per Stop-Order, getestet) und Kerzenschluss-Modus (EA v1.20) auf M1/M2/M3/M5/M6/M10/M15/M30, nur eine Position, max. 3 Trades/Tag.
# Zwei Stop-Einstellungen: (a) "MT5-Einstellung" Stop max. 150 $ / min. 4 $ (wie die Vantage-Tests des Nutzers -> A praktisch blockiert), (b) kursproportional
# (150/23.000 = 0,652 % / 4/23.000, wie r615). Kosten 12 $ je Trade und BTC (aus dem Vantage-MT5-Bericht des Nutzers abgeleitet); Tagessperre 600 $ bei 3 MNQ-Aequivalent
# -> kursproportional 0,435 % je BTC (r615). Ergebnisse in $ je 0,1 BTC (0,1 Lot). Kriterium wie r618: Zeitrahmen "gleichwertig oder besser" nur, wenn PF UND Sharpe
# in 2021-23 UND 2024-26 >= Standard derselben Stop-Einstellung. Selbsttest: Kerzenschluss tf=1 hat A Trade fuer Trade wie Standard.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r615_btc_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0])
TFS = (1, 2, 3, 5, 6, 10, 15, 30)

def kandidaten_tf(P, tf, j0, j1):
    tr = []; spannen = []; schluss = []; vor = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)] if WT[a] < 5 else ii[:0]
        atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if len(r) and np.isfinite(atr) and vor is not None and j0 <= JA[r[0]] <= j1 and MI[r[0]] == 570:
            ref = schluss[-1]; rMax = P["rMaxAbs"] if P["rMaxAbs"] else P["rMaxRel"] * ref; rMin = P["rMinAbs"] if P["rMinAbs"] is not None else P["rMinRel"] * ref
            lock = P["lockAbs"] if P["lockAbs"] else P["lockRel"] * ref * P["wert"] * P["qty"]; kost = lambda e: P["kostAbs"] if P["kostAbs"] is not None else P["kostRel"] * e
            ks = MI[ii] // tf; gr = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]]); bars = []
            for g0, g1 in zip(gr, np.r_[gr[1:], len(ii)]):
                jj = ii[g0:g1]; bars.append((int(ks[g0]) * tf, O[jj[0]], H[jj].max(), L[jj].min(), C[jj[-1]], int(jj[-1])))
            bs = {x[0]: x for x in bars}; nx = lambda jl: jl + 1 if jl + 1 < b else None
            sx = (954 // tf) * tf; ende = nx(bs[sx][5]) if sx in bs and nx(bs[sx][5]) is not None else int(r[-1]); rO = O[r[0]]
            sa = ((570 + P["aMin"] - 1) // tf) * tf
            if sa in bs and sa >= 570:
                _, o_, h_, l_, c_, jl = bs[sa]; mv = c_ - rO; je = nx(jl)
                if je is not None and je < ende and abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv)); R = P["aStop"] * atr
                    if rMin <= R <= rMax:
                        e = O[je]; p, kx = ausstieg(je, e, d, c_ - d * R, c_ + d * P["aZiel"] * R, ende)
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=je, j_aus=kx, pkt=p - kost(e), R=abs(e - (c_ - d * R)), lock=lock, ref=ref))
            RB = min(max(P["bStop"] * atr, rMin), rMax); sv = (569 // tf) * tf
            for lv, d in ((vor[0], 1), (vor[1], -1)):
                if sv in bs and sv < 570 and ((d == 1 and bs[sv][4] >= lv) or (d == -1 and bs[sv][4] <= lv)): continue
                for s_, o_, h_, l_, c_, jl in bars:
                    if s_ < 570 or s_ >= P["bBis"]: continue
                    if (d == 1 and h_ >= lv) or (d == -1 and l_ <= lv):
                        if (d == 1 and c_ >= lv + P["tick"]) or (d == -1 and c_ <= lv - P["tick"]):
                            je = nx(jl)
                            if je is not None and je < ende:
                                e = O[je]; p, kx = ausstieg(je, e, d, c_ - d * RB, c_ + d * P["bZiel"] * RB, ende)
                                tr.append(dict(tag=tag, bot="B", d=d, j_ein=je, j_aus=kx, pkt=p - kost(e), R=abs(e - (c_ - d * RB)), lock=lock, ref=ref))
                        break
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min()); schluss.append(C[r[-1]])
    return pd.DataFrame(tr).dropna()

if __name__ == "__main__":
    pd.set_option("display.width", 250); setze(lade_btc())
    EIN = {"MT5-Einstellung (Stop max 150 $)": dict(rMaxAbs=150.0, rMinAbs=4.0, lockAbs=600.0), "kursproportional (Stop max 0,652 %)": {}}   # MT5: Sperre 600 $ absolut wie im EA
    z = []; tj = pd.Series(JA, index=TAG).groupby(level=0).first()
    for en, ae in EIN.items():
        P = dict(BASIS, kostAbs=12.0, qty=0.1, **ae)
        T0 = kandidaten(P, 2021, 2026); T1 = kandidaten_tf(P, 1, 2021, 2026)
        a0 = T0[T0.bot == "A"].reset_index(drop=True); a1 = T1[T1.bot == "A"].reset_index(drop=True)
        assert len(a0) == len(a1) and np.allclose(a0.pkt.values, a1.pkt.values), f"Selbsttest A {en}: {len(a0)} vs {len(a1)}"
        print(f"SELBSTTEST {en}: A {len(a1)} Trades identisch", flush=True)
        for nm, T in [("Standard (Stop-Order)", T0)] + [(f"Kerzenschluss M{tf}", kandidaten_tf(P, tf, 2021, 2026)) for tf in TFS]:
            X = regeln(T, P)
            for zr in ((2021, 2023), (2024, 2026), (2021, 2026)):
                Xz = X[X.tag.map(tj).between(*zr)]; k = kennz(Xz, *zr)
                z.append({"Stop-Einstellung": en, "Variante": nm, "Zeitraum": f"{zr[0]}-{zr[1] % 100:02d}", "Trades": k["Trades"], "PF": k["PF"], "Sharpe": k["Sharpe"],
                          "$/Monat (0,1 BTC)": k["$/Monat (1 BTC)"], "max. Rueckgang $": k["max. Rueckgang $"]})
            print(en, nm, "fertig", flush=True)
    R = pd.DataFrame(z); R.to_csv("nacht/r622_btc_zeitrahmen.csv", index=False)
    for en in EIN:
        S = R[(R["Stop-Einstellung"] == en)]; print(f"\n===== {en} ====="); print(S.drop(columns=["Stop-Einstellung"]).to_string(index=False))
        B = S[S.Variante.str.startswith("Standard")].set_index("Zeitraum")
        for nm in S.Variante.unique()[1:]:
            V = S[S.Variante == nm].set_index("Zeitraum")
            gut = all(V.loc[p, "PF"] >= B.loc[p, "PF"] and V.loc[p, "Sharpe"] >= B.loc[p, "Sharpe"] for p in ("2021-23", "2024-26"))
            print(f"  {nm}: {'gleichwertig oder besser' if gut else 'schlechter als Standard'}")
