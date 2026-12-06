# r900: geschaetztes Orderflow-Delta (BVC) gegen reinen Preis, Kopf-an-Kopf. Vorab r900_vorab.json (Commit ad2f88d). Aufruf: cd backtest/nacht && python3 r900_fluss_vs_preis.py
import numpy as np, pandas as pd
s99 = open("r899_orderflow_lang.py").read()
exec(s99[:s99.index("# ---------- Diagnose")]); exec(s99[s99.index("# ---------- NQ-Futures"):s99.index("q(f\"  Redundanz")])
LOG = []
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
Nq = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna(); KA = pd.DataFrame({"R": Nq}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA = KA.dropna(); KA = KA[KA.d != 0]
o1800 = K.o[mi == 1080]; o1800.index = (o1800.index + pd.Timedelta(hours=6)).normalize(); o1800 = o1800[~o1800.index.duplicated()]
M = pd.DataFrame({"bvcN": np.sign(fN), "pN": np.sign(o930 - o1800), "bvcV": np.sign(fV.bvc), "pV": np.sign(o930 - o900)})
M.to_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r900_merkmale.parquet")
def adaptiv3(R, k, n=250):
    w = np.ones(len(R)); r = R.values
    for i in range(n, len(R)):
        rr, kk = r[i - n:i], k[i - n:i]
        if (kk == 2).any() and (kk == 0).any() and rr[kk == 2].mean() - rr[kk == 0].mean() > 0: w[i] = {0: 0.5, 1: 1.0, 2: 1.5}[k[i]]
    return w
H = []
for nm, D0 in (("KA", KA), ("ORB", O)):
    D = D0.join(M, how="inner").dropna(); n = 250
    bw = lambda col: adaptiv(D.R, (D[col] == D.d), n)
    W = {"bvcN": bw("bvcN"), "pN": bw("pN"), "bvcV": bw("bvcV"), "pV": bw("pV")}
    k = ((D.pV == D.d).astype(int) + (D.bvcN == D.d).astype(int)).values; W["komb"] = adaptiv3(D.R, k, n)
    h1, h2 = D.index.year <= 2017, D.index.year > 2017; ev = np.arange(len(D)) >= n
    def kopf(g, a, b):
        ga, gb = (D.R * W[a])[ev], (D.R * W[b])[ev]; d = ga - gb; t = d.mean() / d.std() * np.sqrt(len(d)) if d.std() > 0 else 0
        e1, e2 = h1[ev], h2[ev]; beide = sh(ga[e1]) > sh(gb[e1]) and sh(ga[e2]) > sh(gb[e2])
        H.append(dict(k=f"{g} {nm}: {a} vs {b}", p=pw(t), beide=beide, txt=f"Sharpe {sh(gb):.3f} -> {sh(ga):.3f} | H1 {sh(gb[e1]):.3f}->{sh(ga[e1]):.3f} | H2 {sh(gb[e2]):.3f}->{sh(ga[e2]):.3f} | Summe {gb.sum():+.0f}->{ga.sum():+.0f} R"))
    g0 = {"KA": ("G1", "G3", "G5", "G7"), "ORB": ("G2", "G4", "G6", "G8")}[nm]
    kopf(g0[0], "bvcN", "pN"); kopf(g0[1], "bvcV", "pV"); kopf(g0[3], "komb", "pV")
    A = (D.bvcN == D.d) & (D.pN != D.d); B_ = (D.pN == D.d) & (D.bvcN != D.d); a, b = D.R[A], D.R[B_]
    t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
    s1 = np.sign(D.R[A & h1].mean() - D.R[B_ & h1].mean()); s2 = np.sign(D.R[A & h2].mean() - D.R[B_ & h2].mean())
    H.append(dict(k=f"{g0[2]} {nm}: Divergenz Nacht", p=pw(t), beide=(s1 > 0 and s2 > 0),
                  txt=f"BVC ja/Preis nein: {a.mean():+.3f} (n {len(a)}) | Preis ja/BVC nein: {b.mean():+.3f} (n {len(b)}) | H1 {D.R[A & h1].mean():+.3f}/{D.R[B_ & h1].mean():+.3f} H2 {D.R[A & h2].mean():+.3f}/{D.R[B_ & h2].mean():+.3f}"))
    q(f"  {nm}: Divergenz-Tage Nacht {(D.bvcN != D.pN).mean():.0%}, Vor-Eroeffnung {(D.bvcV != D.pV).mean():.0%}; Einzelwerte Sharpe adaptiv: " + " ".join(f"{c} {sh((D.R * W[c])[ev]):.3f}" for c in W) + f" | Basis {sh(D.R[ev]):.3f}")
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"\nr900 - {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:28s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r900_log.txt", "w").write("\n".join(LOG) + "\n")
