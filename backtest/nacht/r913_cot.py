# r913: COT Nasdaq als adaptive Bestaetigung ORB/KA/KB. Vorab r913_vorab.json. Aufruf: cd backtest/nacht && python3 r913_cot.py
import glob, zipfile, numpy as np, pandas as pd
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")]); exec(s01[s01.index("X = pd.read_parquet"):s01.index("H = []")])
LOG = []
T = []
for f in sorted(glob.glob("/home/user/btc/cftc/deacot*.zip")):
    z = zipfile.ZipFile(f); d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False, dtype={"CFTC Contract Market Code": str})
    T.append(d[["CFTC Contract Market Code", "As of Date in Form YYYY-MM-DD", "Open Interest (All)", "Noncommercial Positions-Long (All)", "Noncommercial Positions-Short (All)"]])
C = pd.concat(T); C.columns = ["code", "dat", "oi", "nl", "ns"]; C = C[C.code.str.strip() == "209742"]; C["dat"] = pd.to_datetime(C.dat); C = C.drop_duplicates("dat").sort_values("dat").set_index("dat")
net = (C.nl - C.ns) / C.oi; dl = net.diff(); zz = (net - net.rolling(156, min_periods=52).mean()) / net.rolling(156, min_periods=52).std()
dl.index = dl.index + pd.Timedelta(days=6); zz.index = zz.index + pd.Timedelta(days=6)
q(f"r913 - COT Nasdaq-Mini: {len(C)} Wochen {C.index[0].date()} - {C.index[-1].date()}")
tage = pd.date_range("2009-01-01", "2026-12-31"); cD = np.sign(dl.reindex(tage, method="ffill")); cZ = np.sign(zz.reindex(tage, method="ffill"))
KB = pd.read_parquet("r905_kb_fut.parquet")[["d", "R"]]; H = []
def teste(nm, D0, x, n=250):
    D = D0[x.reindex(D0.index).notna()].copy(); D["b"] = (x.reindex(D.index) == D.d)
    w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    H.append(dict(k=nm, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
for i, (nm, D0) in enumerate((("ORB", O), ("KA", KA), ("KB", KB))): teste(f"C{i + 1} {nm} x COT_D", D0, cD)
for i, (nm, D0) in enumerate((("ORB", O), ("KA", KA), ("KB", KB))): teste(f"C{i + 4} {nm} x COT_Z", D0, cZ)
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:15s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r913_log.txt", "w").write("\n".join(LOG) + "\n")
