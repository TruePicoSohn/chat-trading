# r916: Orderflow letzte Stunde fuer die 9 Rueckkauf-Regeln. Vorab r916_vorab.json. Aufruf: cd backtest/nacht && python3 r916_r9_fluss.py
import numpy as np, pandas as pd
exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0])
REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]; T9 = []
for s in REG:
    _, tr, ed = ibs_tage(s, 0.10); T9.append(pd.DataFrame({"tag": pd.to_datetime(ed.values).normalize(), "R": tr / 10000.0, "regel": s}))
T9 = pd.concat(T9).sort_values("tag").set_index("tag")
s01 = open("r901_volumen.py").read(); exec(s01[:s01.index("F = {")])
LOG = []
L = fenster(900, 958); TT = fenster(570, 958)
f = {"U1": rel(L.v) > 1, "U2a": rel((L.c - L.o).abs() / L.v) > 1, "U2b": rel((L.c - L.o).abs() / L.v) < 1, "U3": rel(TT.v) > 1}
ok_ = rel(L.v).notna() & rel(TT.v).notna()
q(f"r916 - 9 Rueckkauf-Regeln: {len(T9)} Trades {T9.index[0].date()} - {T9.index[-1].date()}, Mittel {T9.R.mean() * 100:+.3f} % je Trade")
H = []; n = 250
for k, b in f.items():
    D = T9[ok_.reindex(T9.index).fillna(False).values].copy(); D["b"] = b.reindex(D.index).fillna(False).values
    w = adaptiv(D.R, D.b, n); ev = np.arange(len(D)) >= n; R2 = D.R[ev]; w2 = w[ev] / w[ev].mean(); g = R2 * w2; d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    H.append(dict(k=k, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[D.b].mean() * 100:+.3f}/{D.R[~D.b].mean() * 100:+.3f} % (Anteil {D.b.mean():.0%}) | aktiv {(w[ev] != 1).mean():.0%}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:4s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r916_log.txt", "w").write("\n".join(LOG) + "\n")
