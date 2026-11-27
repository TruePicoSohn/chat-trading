# r666b: Nutzer: "wenn es die letzten 2 Jahre sehr gut plus war, heisst es nicht, dass es gut fuer den jetzigen Markt ist?" - Diagnose (kein neues Urteil):
# F5 vs. V2 (A-Stop an der Range-Gegenseite) vs. V7 (B bis 11:00): (1) gepaarter Block-Bootstrap der Tagesergebnisse, (2) juengste 6/12 Monate,
# (3) LucidFlex 50K/150K (r639-Regeln, chronologisch + Monte-Carlo). NUR TICKS, 11/2024-11/2026.
import sys, io, contextlib, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m6 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
m39 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
kandidaten2, regeln, KAL, P5 = m6["kandidaten2"], m6["regeln"], m6["KAL"], m6["P5"]; f5_tage, lauf, GROESSEN = m39["f5_tage"], m39["lauf"], m39["GROESSEN"]
DAT = pd.to_datetime([pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(d)) for d in KAL])

T0 = kandidaten2(P5); TV = {"F5": T0, "V2": kandidaten2(P5, a_rangestop=2.0), "V7": T0[(T0.bot != "B") | (T0.mi_ein < 660)]}
Y = {nm: regeln(T, P5).groupby("tag").usd.sum().reindex(KAL, fill_value=0.0).values for nm, T in TV.items()}
sh = lambda y: y.mean() / y.std() * np.sqrt(252) if y.std() > 0 else np.nan
dd = lambda y: (np.maximum.accumulate(np.r_[0, np.cumsum(y)])[1:] - np.cumsum(y)).max()

print("(1) Gepaarter Block-Bootstrap (20-Tage-Bloecke, 5.000x, 3 MNQ):")
rng = np.random.default_rng(6662); n = len(KAL)
for nm in ("V2", "V7"):
    ds, dm = [], []
    for _ in range(5000):
        idx = np.concatenate([np.arange(s, s + 20) for s in rng.integers(0, n - 20, n // 20 + 1)])[:n]
        ds.append(sh(Y[nm][idx]) - sh(Y["F5"][idx])); dm.append((Y[nm][idx].sum() - Y["F5"][idx].sum()) / (n / 21))
    ds, dm = np.array(ds), np.array(dm)
    print(f"  {nm} - F5: Sharpe-Unterschied echt {sh(Y[nm]) - sh(Y['F5']):+.2f}, 90-%-Bereich {np.quantile(ds, 0.05):+.2f} .. {np.quantile(ds, 0.95):+.2f}, "
          f"P(besser) {np.mean(ds > 0):.0%} | $/Monat-Unterschied {np.mean(dm):+.0f}, 90 % {np.quantile(dm, 0.05):+.0f} .. {np.quantile(dm, 0.95):+.0f}")

print("\n(2) Zeitfenster (3 MNQ): Sharpe | $/Monat | groesster Rueckgang")
ende = DAT[-1]
for fn, m in (("erste 12 Monate", DAT < DAT[0] + pd.DateOffset(months=12)), ("letzte 12 Monate", DAT > ende - pd.DateOffset(months=12)),
              ("letzte 6 Monate", DAT > ende - pd.DateOffset(months=6)), ("letzte 3 Monate", DAT > ende - pd.DateOffset(months=3))):
    print(f"  {fn:17s} " + " | ".join(f"{nm}: {sh(y[m]):.2f} / {y[m].sum() / (m.sum() / 21):+.0f} / {dd(y[m]):.0f}" for nm, y in Y.items()))
print("  Halbjahre $ (F5 / V2): ", {f"{d.year}-H{1 + (d.month > 6)}": None for d in DAT[:1]} and
      {k: (round(Y['F5'][g_].sum()), round(Y['V2'][g_].sum())) for k, g_ in pd.Series(range(n), index=DAT).groupby([DAT.year, (DAT.month > 6) + 1]).apply(lambda s: s.values).items()})

print("\n(3) LucidFlex (r639-Regeln; Monte-Carlo 3.000 x 12 Monate, 20-Tage-Bloecke; 'voller Stop' = vorsichtig):")
for gr, qty in (("50K", 3), ("150K", 7)):
    K = GROESSEN[gr]
    for nm in ("F5", "V2", "V7"):
        tage = f5_tage(TV[nm], qty, KAL)
        for pess in (False, True):
            s = lauf(tage, K, pess); r2 = np.random.default_rng(5); R = []; P_ = []
            for _ in range(3000):
                seq = []
                while len(seq) < 252: s0 = r2.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                x = lauf(seq[:252], K, pess); R.append(x["netto"]); P_.append(x["platzt"])
            R = np.array(R); P_ = np.array(P_)
            print(f"  {gr} {qty} MNQ {nm} {'voller Stop' if pess else 'Trade-Ende'}: 2 J. echt netto {s['netto']:+.0f} $ ({s['platzt']} geplatzt, {s['ausz']} Auszahlungen) | "
                  f"MC Median {np.median(R):+.0f} $, P(>0) {np.mean(R > 0):.0%}, schlechteste 5 % {np.quantile(R, 0.05):+.0f} $, Ø geplatzt {P_.mean():.2f}")
