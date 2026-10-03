# Runde 334 (Zyklus 27): EQUITY-CURVE-TRADING und REGIME-GROESSE fuer den Sitzungsplan (nur Wissen bis gestern).
# A Plan nur handeln, wenn eigene Kapitalkurve ueber ihrem N-Tage-Mittel (N 10/20/50) bzw. letzte N Tage Summe > 0
# B Groesse nach ATR-Regime (MNQ-Tages-ATR vs. 1-Jahres-Median): 0,5x/1x/1,5x in hoch/niedrig
# C Pause nach k Verlusttagen in Folge (2/3/4); D Wochentag aus (je einer); E Groesse nach Plan-Vortag (nach Verlust 0,5x / nach Gewinn 0,5x)
# Kennzahlen: Summe, Sharpe, max. Rueckgang; Lucid (Regeln r285): erste Auszahlung, Netto Median/Mittel/25 %.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r285.py").read().split("R = [pfad")[0]); P0, T0 = p.copy(), t.copy()
import markt
d = markt.lade("MNQ"); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["nm"] = ny.dt.hour * 60 + ny.dt.minute
r = d[(d.nm >= 570) & (d.nm < 960)].groupby("dt").agg(h=("h", "max"), l=("l", "min")); atr = (r.h - r.l).rolling(14).mean(); reg = (atr / atr.rolling(250, min_periods=60).median()).shift(1)
REG = reg.reindex(TAGE).to_numpy(); WD = pd.to_datetime(pd.Series(TAGE)).dt.dayofweek.to_numpy()
def lucid(pp, tt):
    global p, t
    p, t = pp, tt; R = [pfad(s) for s in range(N - 20)]; R = [x for x in R if x is not None and TAGE[x["start"]] <= "2025-12-31"]
    netto = np.array([sum(b for _, b in x["aus"]) - x["geb"] for x in R]); return np.mean([len(x["aus"]) > 0 for x in R]), np.median(netto), netto.mean(), np.percentile(netto, 25)
rows = []
def zeig(nm, k):
    pp, tt = P0 * k, T0 * k; s = pd.Series(pp); eq = s.cumsum(); a_, med, mit, q25 = lucid(pp, tt)
    rows.append(dict(Regel=nm, Summe=round(pp.sum()), Sharpe=round(s.mean() / s.std() * np.sqrt(252), 2), maxDD=round((eq - eq.cummax()).min()), erste_Ausz=f"{a_:.0%}", Netto_Med=round(med), Netto_Mittel=round(mit), Netto_25=round(q25)))
    print(rows[-1], flush=True)
zeig("Basis", np.ones(N))
eqp = np.cumsum(P0)
for n_ in (10, 20, 50):
    ma = pd.Series(eqp).rolling(n_).mean().shift(1).to_numpy(); prev = np.r_[np.nan, eqp[:-1]]
    zeig(f"A Kapitalkurve ueber {n_}-T-Mittel", np.where(np.isnan(ma) | (prev >= ma), 1.0, 0.0))
    sm = pd.Series(P0).rolling(n_).sum().shift(1).to_numpy(); zeig(f"A letzte {n_} Tage Summe > 0", np.where(np.isnan(sm) | (sm > 0), 1.0, 0.0))
for hi, lo, nm in ((0.5, 1.0, "hohe Vola 0,5x"), (1.0, 0.5, "niedrige Vola 0,5x"), (1.5, 1.0, "hohe Vola 1,5x"), (1.0, 1.5, "niedrige Vola 1,5x")):
    zeig(f"B ATR-Regime: {nm}", np.where(np.nan_to_num(REG, nan=1) > 1, hi, lo))
verl = (P0 < 0).astype(int); serie = np.zeros(N, int)
for i in range(1, N): serie[i] = serie[i - 1] + 1 if verl[i - 1] else 0
for k in (2, 3, 4): zeig(f"C Pause nach {k} Verlusttagen in Folge", np.where(serie >= k, 0.0, 1.0))
for w, wn in enumerate("Mo Di Mi Do Fr".split()): zeig(f"D ohne {wn}", np.where(WD == w, 0.0, 1.0))
vt = np.r_[0, P0[:-1]]; zeig("E nach Verlusttag 0,5x", np.where(vt < 0, 0.5, 1.0)); zeig("E nach Gewinntag 0,5x", np.where(vt > 0, 0.5, 1.0))
pd.set_option("display.width", 220); R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv("nacht/r334.csv", index=False)
