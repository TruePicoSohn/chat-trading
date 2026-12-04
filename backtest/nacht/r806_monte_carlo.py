# r806 (beschreibend): Monte Carlo Kern-Bot V2 vs. V2+H1 (B nur bei Level >= 0,25 ATR vom Vortagesschluss), Tagesreihen MNQ 2019-26, 3 MNQ.
# Block-Bootstrap (10 Tage). Jahrespfade 252 Tage; Lucid 50K Eval: Ziel +3.000 $, Grenze 2.000 $ nachlaufend (Tagesschluss), max. 120 Tage.
import numpy as np, pandas as pd
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
D = lade("daten/mnq_1m_db.parquet"); D = vorbereiten(D)
jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if 2019 <= jt.get(t, 0) <= 2026))
T = kand(D, BASIS, False); T = T[T.tag.isin(kal)].reset_index(drop=True)
ab = (T.d * (T.kurs - (T.o930 - T.gap)) / T.atr).to_numpy(); isB = (T.bot == "B").to_numpy()
R = {"V2 (live)": tagesreihe(T, kal)[0].to_numpy(), "V2 + H1": tagesreihe(T, kal, maske=~isB | (ab >= 0.25))[0].to_numpy()}
rng = np.random.default_rng(806); N = 10000; BLK = 10
def pfade(y, n):
    st = rng.integers(0, len(y) - BLK, size=(N, n // BLK + 1)); return y[(st[:, :, None] + np.arange(BLK)).reshape(N, -1)[:, :n]]
for nm, y in R.items():
    P = pfade(y, 252); eq = P.cumsum(1); dd = (np.maximum.accumulate(eq, 1) - eq).max(1); j = eq[:, -1]
    E = np.minimum(pfade(y, 120), 1150).cumsum(1);   # Lucid-Eval: Live-Bot kappt Gewinntage bei 1.150 $ (TagesDeckel) peak = np.maximum.accumulate(np.maximum(E, 0), 1); grenze = np.minimum(peak, 2000) - 2000  # Lucid: Grenze steigt bis Startkapital
    ok = E >= 3000; tot = E <= grenze
    t_ok = np.where(ok.any(1), ok.argmax(1), 999); t_tot = np.where(tot.any(1), tot.argmax(1), 999)
    bestanden = (t_ok < t_tot) & (t_ok < 999)
    p(f"\n{nm}: Jahresgewinn Median {np.median(j):+,.0f} $ | 5 % schlecht {np.percentile(j,5):+,.0f} | 95 % gut {np.percentile(j,95):+,.0f} | Verlustjahr {np.mean(j<0):.0%}")
    p(f"   max. Rueckgang im Jahr: Median {np.median(dd):,.0f} $ | 95 % {np.percentile(dd,95):,.0f} $ | Rueckgang > 5.000 $: {np.mean(dd>5000):.0%}")
    p(f"   Lucid 50K Eval (3 MNQ): bestanden {bestanden.mean():.0%} | Konto weg {np.mean((t_tot < t_ok)):.0%} | Tage bis bestanden Median {np.median(t_ok[bestanden])+1:.0f}")
open("nacht/r806_log.txt", "w").write("\n".join(LOG) + "\n")
