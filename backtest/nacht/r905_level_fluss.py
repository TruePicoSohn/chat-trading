# r905: Kern-B auf NQ-Futures + Aufwand/Ergebnis vor dem Bruch des Vortages-Levels. Vorab r905_vorab.json. Aufruf: cd backtest/nacht && python3 r905_level_fluss.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); KOST = 0.00006
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
O_, H_, L_, C_, V_ = (K[x].to_numpy().astype(float) for x in "ohlcv"); MI = (ny.hour * 60 + ny.minute).to_numpy(); DAT = ny.normalize()
# Volumen je (Tag, Minute) fuer Uhrzeit-Normierung
VM = pd.DataFrame({"d": DAT, "m": MI, "v": V_}).pivot_table(index="d", columns="m", values="v", aggfunc="sum").reindex(columns=range(1440)).fillna(0.0)
CS = VM.cumsum(axis=1).values; tage_ix = {d: k for k, d in enumerate(VM.index)}
def vol_spanne(k, m0, m1): return CS[k, m1 - 1] - (CS[k, m0 - 1] if m0 > 0 else 0.0)
Z = []; sp = []; vH = vL = None
tg = pd.Series(np.arange(len(K))).groupby(DAT).agg(["first", "last"])
for tag, (i0, i1) in tg.iterrows():
    m = MI[i0:i1 + 1]; sel = np.flatnonzero((m >= 570) & (m < 960)) + i0
    if tag.day_of_week >= 5 or len(sel) < 300:
        continue
    r0 = sel[0]; iend_ = sel[np.searchsorted(MI[sel], 955)] if (MI[sel] >= 955).any() else None
    if MI[r0] == 570 and vH is not None and len(sp) >= 14 and iend_ is not None and MI[iend_] == 955:
        A = float(np.mean(sp[-14:])); pre = np.flatnonzero((m >= 0) & (m < 570)) + i0
        sH = len(pre) > 0 and C_[pre[-1]] >= vH; sL = len(pre) > 0 and C_[pre[-1]] <= vL
        for i in sel:
            if MI[i] >= 720: break
            d = 0
            if not sH and H_[i] >= vH: d, lv = 1, vH
            elif not sL and L_[i] <= vL: d, lv = -1, vL
            if d:
                e = max(lv, O_[i]) if d == 1 else min(lv, O_[i]); R = 0.3 * A
                x, _, _, _ = walk(O_, H_, L_, C_, i, 1 if e == O_[i] else 2, d, e, e - d * R, e + d * 2 * R, iend_)
                k = tage_ix[tag]; mm = MI[i]; v15 = vol_spanne(k, mm - 15, mm) if mm >= 15 else np.nan
                ref = [vol_spanne(kk, mm - 15, mm) for kk in range(max(0, k - 20), k)]
                rv = v15 / np.mean(ref) if len(ref) >= 15 and np.mean(ref) > 0 else np.nan
                mv = abs(C_[i - 1] - O_[i - 15]) / A
                Z.append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, MOVE=mv, RV15=rv, EFF=mv / rv if rv and rv > 0 else np.nan, t=mm)); break
    rr = sel; sp.append(H_[rr].max() - L_[rr].min()); vH, vL = H_[rr].max(), L_[rr].min()
D = pd.DataFrame(Z).set_index("tag").sort_index().dropna()
ref849 = pd.read_parquet("r849_nasdaq.parquet")["KB|Basis"].dropna(); j = D.R.to_frame().join(ref849.rename("r849"), how="inner")
q(f"r905 - Kern-B NQ-Futures neu: {len(D)} Trades {D.index[0].date()} - {D.index[-1].date()} | PF {pf(D.R):.2f} Mittel {D.R.mean():+.3f} R | Abgleich r849: {len(j)} gemeinsame Tage, Korr {j.R.corr(j.r849):.2f}")
q(f"  Einstiegszeit Median {int(D.t.median()) // 60:02d}:{int(D.t.median()) % 60:02d} | Anteil vor 09:45 {(D.t < 585).mean():.0%}")
D["mEFF"] = D.EFF.rolling(100, min_periods=50).median().shift(1); D["mMOVE"] = D.MOVE.rolling(100, min_periods=50).median().shift(1); D = D.dropna()
F = {"K1 EFF": D.EFF > D.mEFF, "K2 RV15": D.RV15 > 1, "K3 MOVE": D.MOVE > D.mMOVE}
n = 250; ev = np.arange(len(D)) >= n; h1, h2 = (D.index.year <= 2017)[ev], (D.index.year > 2017)[ev]; W = {}; H = []
for k_, b in F.items():
    W[k_] = adaptiv(D.R, b, n); g = (D.R * W[k_])[ev]; R2 = D.R[ev]; dd = g - R2; t = dd.mean() / dd.std() * np.sqrt(len(dd))
    beide = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    H.append(dict(k=k_, p=pw(t), beide=beide, txt=f"Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | b/nicht {D.R[b].mean():+.3f}/{D.R[~b].mean():+.3f} (Anteil {b.mean():.0%})"))
ga, gb = (D.R * W["K1 EFF"])[ev], (D.R * W["K3 MOVE"])[ev]; dd = ga - gb; t = dd.mean() / dd.std() * np.sqrt(len(dd))
H.append(dict(k="K4 EFF vs MOVE", p=pw(t), beide=sh(ga[h1]) > sh(gb[h1]) and sh(ga[h2]) > sh(gb[h2]), txt=f"Sharpe {sh(gb):.3f}->{sh(ga):.3f} | H1 {sh(gb[h1]):.3f}->{sh(ga[h1]):.3f} | H2 {sh(gb[h2]):.3f}->{sh(ga[h2]):.3f}"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); mm_ = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(mm_) + 1) / mm_; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"\n  {mm_} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:15s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
D.to_parquet("r905_kb_fut.parquet"); open("r905_log.txt", "w").write("\n".join(LOG) + "\n")
