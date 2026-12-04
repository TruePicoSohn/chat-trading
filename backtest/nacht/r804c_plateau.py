# r804c (beschreibend, nach r804b): H1-Plateau - Schwelle 0,10-0,60 ATR in beiden Zeitraeumen, je Jahr im Pruefen; dazu B allein.
import numpy as np, pandas as pd
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
for per, pf_, skal, (j0, j1) in (("pruefen", "daten/mnq_1m_db.parquet", False, (2019, 2026)), ("lernen", "daten/nq_1m_db.parquet", True, (2010, 2018))):
    D = lade(pf_); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
    T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True)
    ab = (T.d * (T.kurs - (T.o930 - T.gap)) / T.atr).to_numpy(); isB = (T.bot == "B").to_numpy()
    yb, ob = tagesreihe(T, kal); J = pd.Series(jt.reindex(kal).to_numpy(), index=kal)
    p(f"\n{per}: Basis Sharpe {sh(yb):.2f}, {yb.sum()/(len(kal)/21):+.0f} $/M")
    for s in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60):
        y, o = tagesreihe(T, kal, maske=~isB | (ab >= s)); k = kennz(y, o)
        p(f"  Schwelle {s:.2f}: Sharpe {k['sharpe']:.2f} | {k['mon']:+,} $/M | PF {k['pf']} | DD {k['dd']:,} | B gestrichen {int((isB & (ab < s)).sum())}")
    y, _ = tagesreihe(T, kal, maske=~isB | (ab >= 0.25))
    p("  je Jahr Basis -> H1: " + " | ".join(f"{yy}: {yb[J == yy].sum():+,.0f} -> {y[J == yy].sum():+,.0f}" for yy in sorted(J.unique())))
    v = T.usd1[isB & (ab < 0.25)].to_numpy() * 3; w = T.usd1[isB & (ab >= 0.25)].to_numpy() * 3
    p(f"  B-Kandidaten nah (<0,25): n {len(v)}, Schnitt {v.mean():+.1f} $, PF {v[v>0].sum()/-v[v<0].sum():.2f} | fern: n {len(w)}, Schnitt {w.mean():+.1f} $, PF {w[w>0].sum()/-w[w<0].sum():.2f}")
open("nacht/r804c_log.txt", "w").write("\n".join(LOG) + "\n")
