# r804a2 (ERKUNDUNG, NUR NQ 2010-2018): B-Ausbruch nach Abstand des Levels (zum Vortagesschluss / zur 09:30-Eroeffnung), mit F07; A nach Luecke; Vol-Regime je Teil.
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
D = lade("daten/nq_1m_db.parquet"); m_ = D["JAHR"] <= 2018; D = vorbereiten({k: v[m_] for k, v in D.items()})
jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if 2010 <= jt.get(t, 0) <= 2018))
T = kand(D, BASIS, True); T = T[T.tag.isin(kal)].reset_index(drop=True); V = tageskontext(D)
T["usd3"] = T.usd1 * 3; T["ibs"] = T.tag.map(V.ibs); T["volrang"] = T.tag.map(V.volrang); T["c_vor"] = T.tag.map(V.c_vor)
T["ab_schluss"] = T.d * (T.kurs - T.c_vor) / T.atr          # B: Level - Vortagesschluss (in Trade-Richtung), ATR
T["ab_offen"] = T.d * (T.kurs - T.o930) / T.atr             # B: Level - 09:30-Eroeffnung
T["ibs_dir"] = np.where(T.d == 1, T.ibs, 1 - T.ibs)          # 'gegen den Vortagesschluss': klein = Trade gegen die Vortagesrichtung
T["nacht"] = np.where(T.d == 1, T.onh >= T.vh, T.onl <= T.vl)
pfx = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def tab(X, col, bn, titel):
    print(f"\n--- {titel}")
    for lo, hi in zip(bn[:-1], bn[1:]):
        s = []
        for nm, msk in (("long", X.d == 1), ("short", X.d == -1), ("beide", X.d != 0)):
            v = X.usd3[msk & (X[col] >= lo) & (X[col] < hi)].to_numpy()
            s.append(f"{nm} {v.mean():+6.1f} PF {pfx(v):4.2f} n {len(v):4d}" if len(v) >= 10 else f"{nm} -")
        print(f"  {lo:>5g}..{hi:<5g} | " + " | ".join(s))
B = T[T.bot == "B"]; A = T[T.bot == "A"]
#tab(B, "ab_schluss", [-99, 0, .25, .5, .75, 1, 99], "B: Level minus Vortagesschluss (ATR, in Trade-Richtung)")
#tab(B, "ab_offen", [-99, .1, .25, .5, .75, 99], "B: Level minus 09:30-Eroeffnung (ATR)")
for nacht in ():
    tab(B[B.nacht == nacht], "ab_schluss", [-99, .25, .5, 99], f"B: Abstand zum Vortagesschluss, Level nachts {'SCHON' if nacht else 'NICHT'} beruehrt")
tab(B, "ibs_dir", [0, .25, .5, .75, 1.01], "B: Vortages-IBS in Trade-Richtung (long: IBS, short: 1-IBS)")
A = T[T.bot == "A"].assign(gabs=lambda x: x.gap.abs() / x.atr, gdir=lambda x: x.d * x.gap / x.atr)
tab(A, "gabs", [0, .05, .1, .2, .3, .5, 99], "A: |Luecke| (ATR)")
tab(A, "gdir", [-99, -.3, -.1, .1, .3, 99], "A: Luecke in Trade-Richtung (ATR; + = Impuls in Lueckenrichtung)")
tab(A, "ibs_dir", [0, .25, .5, .75, 1.01], "A: Vortages-IBS in Trade-Richtung")
for nm, X in (("A", A), ("B", B)): tab(X, "volrang", [0, .2, .4, .6, .8, 1.01], f"{nm}: Vol-Rang (ATR/Kurs, 250 Tage)")
for y in range(2010, 2019):
    s = T[T.tag.map(jt) == y]; lo = s.volrang < 1 / 3; b = (s.bot == "B") & (s.ibs_dir < .5)
    print(f"  {y}: tiefe Vol {s.usd3[lo].sum():+8,.0f} $ (n {lo.sum():3d}) sonst {s.usd3[~lo].sum():+8,.0f} | B gegen Vortag {s.usd3[b].sum():+8,.0f} (n {b.sum():3d}), B mit {s.usd3[(s.bot=='B') & ~(s.ibs_dir<.5)].sum():+8,.0f}")
