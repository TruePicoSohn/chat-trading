# r651: Vorab nacht/r651_vorab.json. Bot "Gold-Nacht-Fortsetzung" (GNF) fest, R-Bilanz und LucidFlex-Simulation 2009-2026. NUR TICKS (5-s Bid/Ask).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
s39 = open("nacht/r639_f5_kontogroesse.py").read(); exec(s39[s39.index("GROESSEN = {"):s39.index("def f5_tage")] + s39[s39.index("def lauf("):s39.rindex('if __name__ == "__main__":')])
RISIKO = {"25K": (150, 10), "50K": (300, 20), "100K": (450, 20), "150K": (675, 20)}

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    k0, e, x, atrv = T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values
    ok = (k0 >= T.a.values) & (e > k0) & (x > e) & np.isfinite(atrv) & (atrv > 0)
    r = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k0, 0)], 0.0); q = np.abs(r) / np.where(ok, atrv, np.inf)
    sel = ok & (q > 0.5); i = np.flatnonzero(sel); sd = np.sign(r[i]).astype(np.int64)
    pnl = handel(e[i].astype(np.int64), x[i].astype(np.int64), sd, atrv[i], MO, MH, ML) - 0.22          # $/oz netto je Trade
    Rm = pnl / atrv[i]; jahr = JAHR_TAG[T.d.values[i]]; tag = T.d.values[i]
    eq = np.cumsum(Rm); ddR = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    print(f"GNF: {len(i)} Trades 2009-2026 ({len(i) / 17.7:.0f}/Jahr), Treffer {100 * (pnl > 0).mean():.0f} %, PF {pf_(pnl):.2f}, Mittel {Rm.mean():+.3f} R/Trade, "
          f"Summe {Rm.sum():+.1f} R, groesster Rueckgang {ddR:.1f} R, Stop getroffen ~{100 * (Rm <= -0.99).mean():.0f} %")
    print("R je Jahr:", {int(j): round(float(Rm[jahr == j].sum()), 1) for j in range(2009, 2027)})
    stufe = np.where(q[i] > 0.75, 2, 1)
    print(f"GNF-Stufen: Mittel {np.average(Rm, weights=stufe):+.3f} R je Einheit, Summe {(Rm * stufe).sum():+.1f} R (Stufe-2-Trades {int((stufe == 2).sum())}, deren Mittel {Rm[stufe == 2].mean():+.3f} R)", flush=True)
    kal = T.d.values[ok]; pos = {d: n for n, d in enumerate(kal)}
    z = []
    for vn in ("GNF-1", "GNF-Stufen"):
        for gr, K in GROESSEN.items():
            risk, cap = RISIKO[gr]; tage = [[] for _ in kal]
            for n in range(len(i)):
                einheit = max(1, int(risk // (atrv[i[n]] * 10))); kontr = min(cap, einheit * (stufe[n] if vn == "GNF-Stufen" else 1))
                tage[pos[tag[n]]].append((kontr * 10 * pnl[n], kontr * 10 * atrv[i[n]]))
            jt = JAHR_TAG[kal]
            for pess in (False, True):
                st = lauf(tage, K, pess); netto_j = {}
                for j in range(2009, 2027):
                    m = np.flatnonzero(jt == j)
                    if len(m): sj = lauf([tage[u] for u in m], K, pess); netto_j[j] = round(sj["netto"])
                z.append({"Variante": vn, "Konto": gr, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Evals": st["evals"], "geplatzt": st["platzt"], "bestanden": st["bestanden"],
                          "Auszahlungen": st["ausz"], "Ausz_$": round(st["ausz_usd"]), "Gebuehren_$": st["gebuehren"], "NETTO_$": round(st["netto"]),
                          "Jahre_netto_pos": sum(v > 0 for v in netto_j.values()), "Netto_je_Jahr(einzeln_gestartet)": netto_j})
    Z = pd.DataFrame(z); Z.to_csv("nacht/r651_lucid.csv", index=False)
    print("\nLucidFlex chronologisch 2009-03..2026-11 (je Jahr: Konto zu Jahresbeginn neu gestartet):")
    print(Z.drop(columns=["Netto_je_Jahr(einzeln_gestartet)"]).to_string(index=False))
    for _, rw in Z[(Z.Konto == "50K") & (Z.Pruefung == "voller Stop")].iterrows(): print(f"  {rw.Variante} 50K voller Stop je Jahr: {rw['Netto_je_Jahr(einzeln_gestartet)']}")
