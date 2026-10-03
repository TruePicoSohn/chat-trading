# Runde 303b: Kommt der BTC-Vorteil "HTF zustimmend" (r303) vom LTF-Ausloeser oder nur vom HTF-Trend? Kontrolle: ZUFAELLIGE 15m-Einstiegszeiten
# in HTF-Richtung (gleiche Anzahl wie ein typischer Ausloeser), halten 1 Tag, 8 Bp. 20 Ziehungen je HTF-Zustand.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r303.py").read().split("rows = []; rng")[0])
X = pd.read_csv("nacht/r303_mtf.csv.gz"); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1)
Z = X[(X.Markt == "BTC") & (X.Kontrolle == "mit") & (X.Modus == "zustimmend") & (X.LTF == "15min") & (X.Halten == 86400)]
m1 = markt.lade("BTC").reset_index(drop=True); T1 = m1.t.to_numpy(np.int64); C1 = np.log(m1.c.to_numpy(float)) * 1e4
jahr = pd.to_datetime(T1, unit="s", utc=True).year.to_numpy(); idx1 = pd.DatetimeIndex(pd.to_datetime(T1, unit="s", utc=True))
agg = dict(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")); rng = np.random.default_rng(5); out = []
q15 = np.unique(np.searchsorted(T1, (T1 // 900 + 1) * 900))[:-1]           # 1m-Index jeder 15m-Grenze
for htf in ("4h", "1D", "1W"):
    xh = m1.set_index(idx1).resample(htf).agg(**agg).dropna(); st = zustaende(xh); pos = np.searchsorted(sek(xh.index + pd.Timedelta(htf)), T1, side="right") - 1
    for sn, v_ in st.items():
        hs = np.where(pos >= 0, v_[np.clip(pos, 0, None)], 0)
        n_typ = int(Z[Z.HTF_Filter == f"{htf} {sn}"].N.median()) if (Z.HTF_Filter == f"{htf} {sn}").any() else 150
        for _ in range(20):
            I = np.sort(rng.choice(q15, n_typ * 3, replace=False)); D = hs[I].astype(np.int64); I, D = I[D != 0], D[D != 0]
            r, ok = sim(I, D, np.zeros(len(I), np.int64), T1, C1, 8.0, 86400); r = r[ok]; p = np.where(jahr[I[ok]] <= 2023, 0, np.where(jahr[I[ok]] <= 2025, 1, 2))
            out.append(dict(HTF=htf, Zustand=sn, PF_L=pf(r[p == 0]), PF_P=pf(r[p == 1]), PF_T=pf(r[p == 2]), N=len(r)))
R = pd.DataFrame(out); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
print("Zufallszeit in HTF-Richtung, 1 Tag halten:"); print(R.groupby("HTF")[["besteht", "PF_L", "PF_P", "PF_T"]].median(numeric_only=True).round(2).assign(bestanden=R.groupby("HTF").besteht.mean().round(3)))
print("\nZum Vergleich r303 (Ausloeser 15m + HTF zustimmend, 1 Tag):"); print(Z.assign(h=Z.HTF_Filter.str.split(" ").str[0]).groupby("h").agg(bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3))
