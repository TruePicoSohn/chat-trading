# r560: Nasdaq-100 1-Minuten-Kerzen 2020-2026 aus den HistData-Tick-Sekunden (NQH20..NQH26, Bid/Ask-Mitte, Broker-Kurs) -> daten/nq_1m_hd.parquet
# Kostenloser Ersatz fuer MNQ-Futures-Minuten. Abgleich mit echtem MNQ (daten/mnq_1m_delta.parquet, 09/2025-09/2026, 09:14-16:14 NY).
import glob, numpy as np, pandas as pd
teile = []
for p in sorted(glob.glob("daten/hf/NQH2[0-6]_1s.parquet")):
    d = pd.read_parquet(p, columns=["o", "h", "l", "c", "sp", "n"])
    m = (d.index.to_numpy() // 60) * 60; g = d.groupby(m)
    k = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "sp": g.sp.median().astype("float32"), "n": g.n.sum().astype("int32")})
    teile.append(k); print(p, len(k), flush=True)
K = pd.concat(teile); K = K[~K.index.duplicated()].sort_index(); K.index = pd.to_datetime(K.index, unit="s"); K.index.name = "zeit_utc"
K.to_parquet("daten/nq_1m_hd.parquet"); print("gesamt", len(K), K.index[0], K.index[-1])
# Abgleich
M = pd.read_parquet("daten/mnq_1m_delta.parquet"); M.index = pd.to_datetime(M.t, unit="s")
j = M.index.intersection(K.index)
rm, rk = M.c.reindex(j).pct_change(), K.c.reindex(j).pct_change()
sek = ((j - pd.Timestamp(0)) // pd.Timedelta("1s")).to_numpy(); ok = (rm.notna() & rk.notna()).to_numpy() & (np.diff(np.r_[0, sek]) == 60)   # Fehler v1: asi8 je nach Aufloesung nicht ns
print(f"gemeinsame Minuten {len(j)}, Korrelation 1-Min-Renditen {np.corrcoef(rm[ok], rk[ok])[0,1]:.3f}, "
      f"Richtung gleich {100*(np.sign(rm[ok]) == np.sign(rk[ok])).mean():.1f} %, Basis MNQ-Index Median {np.median(M.c.reindex(j) - K.c.reindex(j)):.1f} Pkt")
tag = j.floor("D"); bas = (M.c.reindex(j) - K.c.reindex(j)).groupby(tag).median()
print("Basis je Monat (Median, Pkt):", bas.groupby(bas.index.to_period("M")).median().round(0).to_dict())
