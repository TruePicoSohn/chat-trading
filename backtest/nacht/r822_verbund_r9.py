# r822 (beschreibend): Nasdaq-Verbund (V3 + FVG-10m-MSNR-4h) zusaetzlich zu Kern-V2 + 9 Rueckkauf-Regeln im FTMO 200K Swing. Vorab r822_vorab.json (Commit 6b9187d).
# Werte in 100K-Einheiten, Ausgabe x2. Aufruf: cd backtest/nacht && python3 r822_verbund_r9.py
import numpy as np, pandas as pd
src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
LOG.clear()
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
F = 17.5 / 2.0                                                                   # 1 MNQ (2 $/Pkt) -> Kern-Groesse 100K (17,5 $/Pkt)
vf = ((T.V3 + T.FVG) * F).reindex(alle_idx).fillna(0)
nas = tb["Nasdaq"].reindex(alle_idx).fillna(0); rest = plan - nas
q(f"r822 - Kontrolle: Tage {len(alle_idx)}, V3+FVG an Plan-Tagen {(vf != 0).sum()} | Korr. V2(r770) zu Kern(r819) {np.corrcoef(nas, (T.Kern * F).reindex(alle_idx).fillna(0))[0, 1]:.2f}"
  f" | Korr. V3+FVG zu V2 {np.corrcoef(vf, nas)[0, 1]:.2f}, zu R9 {np.corrcoef(vf, r9a)[0, 1]:.2f}, zu Rest {np.corrcoef(vf, rest)[0, 1]:.2f}")
fB = nas.std() / (nas + vf).std()
V = {"P0 jetziger Plan (alle Bots + 9 Regeln)": plan + r9a,
     "PA + V3 + FVG gleiche $/Pkt": plan + r9a + vf,
     f"PB + V3 + FVG, Nasdaq-Teil x{fB:.2f} (Schwankung wie V2)": rest + r9a + fB * (nas + vf),
     "N0 nur Nasdaq: V2 + 9 Regeln": nas + r9a,
     "NA nur Nasdaq: V2 + V3 + FVG + 9 Regeln": nas + vf + r9a,
     f"NB nur Nasdaq: (V2+V3+FVG) x{fB:.2f} + 9 Regeln": fB * (nas + vf) + r9a}
dd = lambda x: float((x.cumsum().cummax() - x.cumsum()).max())
q("\nOhne Prop-Regeln, 200K, 2021-01..2026-11:")
for nm, r in V.items():
    y = 2 * r; mon = y.groupby(y.index.to_period("M")).sum(); pf = y[y > 0].sum() / -y[y < 0].sum()
    q(f"  {nm:52s} {mon.mean():+8,.0f} $/Monat | Sharpe {y.mean() / y.std() * np.sqrt(252):.2f} | PF {pf:.2f} | Rueckgang {dd(y):7,.0f} | schlechtester Tag {y.min():+7,.0f}"
      f" | Tage < -10.000: {(y < -10000).sum()} | Monate plus {(mon > 0).mean():.0%}")
ERG = {}
for puf in (0, 5000):
    q(f"\nFTMO 200K Swing, 47 Starts je 24 Monate, Puffer {2 * puf:,} $:")
    for nm, r in V.items():
        x = r.values; dt = r.index; n12, n24, verl, a1 = [], [], [], []
        for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS"):
            i0 = int(dt.searchsorted(s)); ev = []
            rr = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=24))), 2000, 1, log=ev, puffer=puf)
            n24.append(2 * (rr["netto"] + rr["offen"])); verl.append(rr["verl"])
            r12 = flotte(x, dt, i0, int(dt.searchsorted(s + pd.DateOffset(months=12))), 2000, 1, puffer=puf); n12.append(2 * (r12["netto"] + r12["offen"]))
            a = [d for d, nr, w, b in ev if w.startswith("Auszahlung")]; a1.append((a[0] - dt[i0]).days / 30.44 if a else np.nan)
        ERG[(puf, nm[:2])] = (np.median(n24), np.mean(verl))
        q(f"  {nm:52s} 12 M {np.median(n12):+8,.0f} (schlechtester {min(n12):+8,.0f}) | 24 M {np.median(n24):+8,.0f} (schlechtester {min(n24):+8,.0f})"
          f" | verloren {np.mean(verl):.2f}x | ohne Verlust {np.mean(np.array(verl) == 0):.0%} | 1. Auszahlung {np.nanmedian(a1):.1f} Mon.")
def besser(a, b): return ERG[(5000, a)][0] > ERG[(5000, b)][0] and ERG[(5000, a)][1] <= ERG[(5000, b)][1]
pl = [v for v in ("PA", "PB") if besser(v, "P0")]; na = [v for v in ("NA", "NB") if besser(v, "N0")]
q(f"\n=============== ERGEBNIS r822 (Puffer 10.000): mit allen Bots besser: {pl or 'keine'} | nur Nasdaq besser: {na or 'keine'} -> "
  + ("VERBUND AUFNEHMEN" if (pl or na) else "PLAN BLEIBT"))
open("r822_log.txt", "w").write("\n".join(LOG) + "\n")
