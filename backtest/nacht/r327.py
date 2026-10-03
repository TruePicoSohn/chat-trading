# Runde 327: Robustheit "Ichimoku NUR LONG + Choppiness < X" auf ECHTEN Binance-24/7-Daten (Spot, 20 Bp je Runde).
# Nachbarn: Ichimoku-Laengen (7/22/44, 9/26/52, 10/30/60, 12/36/72), Chop-Schwelle 45/50/55/60/kein, Chop-Laenge 10/14/20, Zeitebene 12h/1D/2D.
# Kontrolle: Muenze mit gleicher Zahl von Wechseln und gleicher Zeit im Markt (500 Ziehungen) -> p-Wert.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
b = pd.read_parquet("daten/btc_binance_1m_247.parquet"); b.index = pd.to_datetime(b.t, unit="s", utc=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); rng = np.random.default_rng(327); rows = []
for tf in ("12h", "1D", "2D"):
    x = b.resample(tf).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna(); h, l, c = x.h.to_numpy(), x.l.to_numpy(), x.c.to_numpy()
    ret = np.r_[0, np.diff(np.log(c))]; jahr = x.index.year.to_numpy(); per = np.where(jahr <= 2023, 0, np.where(jahr <= 2025, 1, 2))
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
    for (a_, b_, c2) in ((7, 22, 44), (9, 26, 52), (10, 30, 60), (12, 36, 72)):
        tk = (pd.Series(h).rolling(a_).max() + pd.Series(l).rolling(a_).min()).to_numpy() / 2; kj = (pd.Series(h).rolling(b_).max() + pd.Series(l).rolling(b_).min()).to_numpy() / 2
        sa = pd.Series((tk + kj) / 2).shift(b_).to_numpy(); sb = ((pd.Series(h).rolling(c2).max() + pd.Series(l).rolling(c2).min()) / 2).shift(b_).to_numpy()
        ichi = ((c > np.fmax(sa, sb)) & (tk > kj)).astype(float)
        for cl, th in itertools.product((10, 14, 20), (45, 50, 55, 60, 101)):
            if th == 101 and cl != 14: continue
            chop = 100 * np.log10(pd.Series(tr).rolling(cl).sum().to_numpy() / (pd.Series(h).rolling(cl).max() - pd.Series(l).rolling(cl).min()).to_numpy()) / np.log10(cl)
            pos = ichi * (chop < th); ps = np.r_[0, pos[:-1]]; r = ps * ret - np.abs(np.diff(np.r_[0, ps])) * 20 / 1e4 / 2
            q = [pf(r[(per == k) & (r != 0)]) for k in range(3)]; eq = np.exp(np.cumsum(r)); dd = (eq / np.maximum.accumulate(eq) - 1).min()
            rows.append(dict(TF=tf, Ichimoku=f"{a_}/{b_}/{c2}", Chop_Laenge=cl, Chop_unter=("kein Filter" if th == 101 else th), PF_L=round(q[0], 2), PF_P=round(q[1], 2), PF_T=round(q[2], 2),
                             Endwert_100=round(100 * eq[-1]), max_DD=f"{dd * 100:.0f}%", im_Markt=f"{ps.mean():.0%}", Wechsel=int(np.abs(np.diff(ps)).sum())))
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print("Bestanden-Anteil je Zeitebene:", X.groupby("TF").besteht.mean().round(2).to_dict(), "| je Ichimoku:", X.groupby("Ichimoku").besteht.mean().round(2).to_dict(),
      "| je Chop-Schwelle:", X.groupby("Chop_unter").besteht.mean().round(2).to_dict())
print(X[X.TF == "1D"].to_string(index=False))
# Muenze fuer Standard (1D, 9/26/52, Chop 14 < 50)
s = X[(X.TF == "1D") & (X.Ichimoku == "9/26/52") & (X.Chop_laenge if False else X.Chop_Laenge == 14) & (X.Chop_unter == 50)]
x = b.resample("1D").agg(c=("c", "last")).dropna(); ret = np.r_[0, np.diff(np.log(x.c.to_numpy()))]
print("\nStandard:", s.to_dict("records"))
