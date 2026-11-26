# r654: Vorab nacht/r654_vorab.json. Bot GNF-ORB (4 Varianten), R-Bilanz mit/ohne Schlupf-Stress, LucidFlex chronologisch + Monte-Carlo. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r650_nacht_ny_pruefung.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
s39 = open("nacht/r639_f5_kontogroesse.py").read(); exec(s39[s39.index("GROESSEN = {"):s39.index("def f5_tage")] + s39[s39.index("def lauf("):s39.rindex('if __name__ == "__main__":')])
RISIKO = {"25K": (150, 20), "50K": (300, 40), "100K": (450, 60), "150K": (675, 100)}

def trades(T, kend_col, stopart, schlupf):
    atrv = T.ATRv.values; a = T.a.values; k20, k0820, kend, k12, kz = T.k72000.values, T.k30000.values, T[kend_col].values, T.k43200.values, T.k59100.values
    ok = (k20 >= a) & (k0820 > k20) & (kend > k0820) & (k12 > kend) & (kz > k12) & np.isfinite(atrv)
    r = np.where(ok, MC[np.maximum(k0820 - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); out = []
    for i in np.flatnonzero(ok & (np.abs(r) > 0.5 * atrv)):
        k0, k1, kx, kzz = int(k0820[i]), int(kend[i]), int(k12[i]), int(kz[i]); orh, orl = float(MH[k0:k1].max()), float(ML[k0:k1].min()); sd = 1 if r[i] > 0 else -1
        hit = np.flatnonzero(MH[k1:kx] > orh) if sd > 0 else np.flatnonzero(ML[k1:kx] < orl)
        if not len(hit): continue
        rr = k1 + hit[0]; ein = max(orh, float(MO[rr])) if sd > 0 else min(orl, float(MO[rr]))
        st = (orh + orl) / 2 if stopart == "Mitte" else (orl if sd > 0 else orh); risiko = abs(ein - st)
        if risiko <= 0: continue
        seg = ML[rr + 1:kzz] if sd > 0 else MH[rr + 1:kzz]; hs = np.flatnonzero(seg <= st) if sd > 0 else np.flatnonzero(seg >= st)
        aus = (min(st, float(MO[rr + 1 + hs[0]])) if sd > 0 else max(st, float(MO[rr + 1 + hs[0]]))) if len(hs) else float(MO[kzz])
        out.append((int(T.d.values[i]), JAHR_TAG[T.d.values[i]], sd * (aus - ein) - 0.22 - schlupf, risiko + 0.22 + schlupf))
    return pd.DataFrame(out, columns=["d", "jahr", "net", "risk"])

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 30900, 31800, 43200, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    kal = T.d.values; pos = {d: n for n, d in enumerate(kal)}; jt = JAHR_TAG[kal]; zl = []; zr = []
    for spn, kc in (("08:20-08:35", "k30900"), ("08:20-08:50", "k31800")):
        for stn in ("Mitte", "Gegenseite"):
            for sch in (0.0, 0.2):
                X = trades(T, kc, stn, sch); R = (X.net / X.risk).values; eq = np.cumsum(R); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
                zr.append(dict(Variante=f"{spn} / {stn}", Schlupf=sch, N=len(X), je_Jahr=round(len(X) / 17.7), Treffer=round(100 * (X.net > 0).mean()), PF=round(pf_(X.net.values), 2),
                               R_Trade=round(R.mean(), 3), R_Jahr=round(R.sum() / 17.7, 1), DD_R=round(dd, 1), R_je_Jahr={int(j): round(float(R[X.jahr.values == j].sum()), 1) for j in range(2009, 2027)}))
                for gr, K in GROESSEN.items():
                    rd, cap = RISIKO[gr]; tage = [[] for _ in kal]; capn = 0
                    for rw in X.itertuples():
                        n_ = max(1, int(rd // (rw.risk * 10)))
                        if n_ > cap: n_ = cap; capn += 1
                        tage[pos[rw.d]].append((n_ * 10 * rw.net, n_ * 10 * rw.risk))
                    for pess in (False, True):
                        st = lauf(tage, K, pess); rng = np.random.default_rng(654); MC_ = []
                        for _ in range(3000):
                            seq = []
                            while len(seq) < 252: s0 = rng.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                            MC_.append(lauf(seq[:252], K, pess)["netto"])
                        MC_ = np.array(MC_)
                        zl.append({"Variante": f"{spn} / {stn}", "Schlupf": sch, "Konto": gr, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Evals": st["evals"], "bestanden": st["bestanden"],
                                   "Auszahlungen": st["ausz"], "Ausz_$": round(st["ausz_usd"]), "Gebuehren_$": st["gebuehren"], "NETTO_17J_$": round(st["netto"]),
                                   "NETTO_$/Jahr": round(st["netto"] / 17.7), "MC12_Median": round(float(np.median(MC_))), "MC12_5%": round(float(np.quantile(MC_, 0.05))),
                                   "MC12_P>0_%": round(100 * float((MC_ > 0).mean())), "an_Obergrenze_%": round(100 * capn / max(len(X), 1))})
                print(f"{spn} / {stn} Schlupf {sch} fertig", flush=True)
    Rz = pd.DataFrame(zr); L = pd.DataFrame(zl); L.to_csv("nacht/r654_lucid.csv", index=False); Rz.to_csv("nacht/r654_r_bilanz.csv", index=False)
    print("\nR-BILANZ (R = Abstand Einstieg-Stop + Kosten):"); print(Rz.drop(columns=["R_je_Jahr"]).to_string(index=False))
    for _, rw in Rz[Rz.Schlupf == 0.2].iterrows(): print(f"  {rw.Variante} mit Schlupf: R je Jahr {rw.R_je_Jahr}")
    print("\nLUCIDFLEX (chronologisch 2009-03..2026-11; Monte-Carlo 12 Monate):"); print(L.to_string(index=False))
