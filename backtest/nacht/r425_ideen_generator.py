# Runde 425 (Nutzer: "1000 komplett neue Ideen, mind. PF 4"): Ideen-Generator weg von Renko/CHoCH. 10 Strategie-Familien auf 1-Min-Kerzen (OHLC, Volumen, Orderflow-Delta),
#   je Familie mehrere Parameter x 18 Ausstiege (Stop 0,5/1/2 ATR14, Ziel 1/2/3 x Stop, Zeitstopp 15/60 Min). Rund um die Uhr (18:00-16:00 NY), MNQ Jan-Sep 2026.
#   Ausfuehrung realistisch: Signal bei Kerzenschluss -> Einstieg Eroeffnung naechste Kerze +1 Tick; Stop +1 Tick (Luecke beruecksichtigt), Ziel = Limit (1 Tick durch),
#   Stop und Ziel in derselben Kerze -> Stop zuerst (vorsichtig). Lucid 1 $ je Runde. Ein Trade gleichzeitig. Tagesende glatt.
#   ERFOLG nur wenn PF >= 4 im Lernen (Jan-Jun) UND im Test (Jul-Sep) und >= 5 Trades/Tag.
import sys; _s = open("nacht/r421_meta_ml.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def balken():
    f = "nacht/r425_bars.npz"
    if os.path.exists(f): return dict(np.load(f))
    out = {k: [] for k in ("O", "H", "L", "C", "V", "DL", "tod", "tag", "vwap")}
    for k_, fn in enumerate(sorted(glob.glob(P + "trades_london/*.parquet"))):
        tg_ = os.path.basename(fn)[:10]; r = lade_tag_ml(tg_)
        if r is None: continue
        px_, mi_, vw_, cd_, cv_, op_ = r
        g = np.r_[0, np.flatnonzero(np.diff(mi_)) + 1, len(px_)]
        O = px_[g[:-1]]; C = px_[g[1:] - 1]; H = np.maximum.reduceat(px_, g[:-1]); L = np.minimum.reduceat(px_, g[:-1])
        cvl = cv_.astype(np.float64); cdl = cd_.astype(np.float64)
        V = np.diff(np.r_[0.0, cvl[g[1:] - 1]]); DL = np.diff(np.r_[0.0, cdl[g[1:] - 1]])
        for kk, vv in (("O", O), ("H", H), ("L", L), ("C", C), ("V", V), ("DL", DL), ("tod", mi_[g[:-1]]), ("tag", np.full(len(O), k_)), ("vwap", vw_[g[1:] - 1])): out[kk].append(vv)
    B = {k: np.concatenate(v) for k, v in out.items()}; np.savez(f, **B); return B
@numba.njit
def sim(O, H, L, C, tag, sig, stopd, zield, tmax):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); k = 0; pos = 0; e = 0.0; s = 0.0; z = 0.0; ti = 0
    for i in range(1, n):
        if pos == 0 and sig[i - 1] != 0 and tag[i] == tag[i - 1] and stopd[i - 1] > 0:
            pos = sig[i - 1]; e = O[i] + pos * TK; s = e - pos * stopd[i - 1]; z = e + pos * zield[i - 1]; ti = i
        if pos != 0:
            ende = i + 1 >= n or tag[i + 1] != tag[i]
            if (pos == 1 and L[i] <= s) or (pos == -1 and H[i] >= s):
                x = (min(O[i], s) if pos == 1 else max(O[i], s)) - pos * TK; res[k] = (x - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif (pos == 1 and H[i] >= z + TK) or (pos == -1 and L[i] <= z - TK):
                res[k] = (z - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
            elif i - ti >= tmax or ende:
                res[k] = (C[i] - pos * TK - e) * pos; rt[k] = tag[i]; k += 1; pos = 0
    return res[:k] - 0.5, rt[:k]
def rolling_tag(x, n, fn, tag):
    s = pd.Series(x); r = getattr(s.groupby(tag).rolling(n, min_periods=n), fn)().reset_index(level=0, drop=True).sort_index().to_numpy(); return r
def main():
    B = balken(); O, H, L, C, V, DL, tod, tag, vwap = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod", "tag", "vwap")); tag = tag.astype(np.int64)
    nT = len(np.unique(tag)); grenze = np.unique(tag)[int(nT * 2 / 3)]; print(f"Kerzen {len(O)}, Tage {nT}", flush=True)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = rolling_tag(tr_, 14, "mean", tag); atr = np.nan_to_num(atr)
    farbe = np.sign(C - O); SIG = {}
    def vorher(x, n, fn): return np.r_[np.nan, rolling_tag(x, n, fn, tag)[:-1]]
    for N in (5, 10, 20, 30, 60):
        hh = vorher(H, N, "max"); ll = vorher(L, N, "min"); s = np.where(C > hh, 1, np.where(C < ll, -1, 0))
        SIG[f"F1 Ausbruch {N}"] = s; SIG[f"F2 Fehlausbruch {N}"] = -s
    for n in (20, 60):
        m = rolling_tag(C, n, "mean", tag); sd = rolling_tag(C, n, "std", tag); zz = (C - m) / np.where(sd > 0, sd, np.nan)
        for kk in (2.0, 2.5, 3.0):
            s = np.where(zz > kk, 1, np.where(zz < -kk, -1, 0)); SIG[f"F3 Bollinger-Rueckkehr {n}/{kk}"] = -s; SIG[f"F4 Bollinger-Trend {n}/{kk}"] = s
    dv = (C - vwap) / np.where(atr > 0, atr, np.nan)
    for kk in (2.0, 4.0, 6.0):
        s = np.where(dv > kk, 1, np.where(dv < -kk, -1, 0)); SIG[f"F5 VWAP-Rueckkehr {kk}"] = -s; SIG[f"F5 VWAP-Trend {kk}"] = s
    for N in (10, 30):
        hh = vorher(H, N, "max"); ll = vorher(L, N, "min"); sd_ = rolling_tag(DL, N, "sum", tag)
        SIG[f"F6 Delta-Divergenz {N}"] = np.where((H >= hh) & (sd_ < 0), -1, np.where((L <= ll) & (sd_ > 0), 1, 0))
    va = vorher(V, 60, "mean")
    for m_ in (3.0, 5.0):
        s = np.where(V > m_ * va, farbe, 0); SIG[f"F7 Volumen-Explosion Fortsetzung {m_}"] = s; SIG[f"F7 Volumen-Explosion Umkehr {m_}"] = -s
    for N in (3, 5, 7):
        lauf = pd.Series(farbe).groupby((pd.Series(farbe) != pd.Series(farbe).shift()).cumsum()).cumcount().to_numpy() + 1
        s = np.where((lauf == N) & (farbe != 0), farbe, 0); SIG[f"F8 {N} gleiche Kerzen Fortsetzung"] = s; SIG[f"F8 {N} gleiche Kerzen Umkehr"] = -s
    sess = {"Asien": -360, "London": 180, "NY": 570}
    for sn, t0 in sess.items():
        for R in (5, 15, 30):
            s = np.zeros(len(O), int); d = pd.DataFrame({"tag": tag, "tod": tod, "H": H, "L": L, "C": C})
            rng_ = d[(d.tod >= t0) & (d.tod < t0 + R)].groupby("tag").agg(rh=("H", "max"), rl=("L", "min"))
            d = d.join(rng_, on="tag"); w = (d.tod >= t0 + R) & (d.tod < t0 + R + 120)
            br = np.where(w & (d.C > d.rh), 1, np.where(w & (d.C < d.rl), -1, 0)); erst = pd.Series(np.abs(br)).groupby(tag).cumsum().to_numpy() == 1
            SIG[f"F9 ORB {sn} {R} Min"] = np.where(erst, br, 0)
        for off in (0, 15, 30):
            for rich in (1, -1): SIG[f"F10 Uhrzeit {sn}+{off} {'Long' if rich == 1 else 'Short'}"] = np.where(tod == t0 + off, rich, 0)
    print(f"Signal-Varianten {len(SIG)} x 18 Ausstiege = {len(SIG) * 18} Ideen", flush=True)
    rows = []
    for nm, s in SIG.items():
        s = np.nan_to_num(s).astype(np.int64)
        for sm in (0.5, 1.0, 2.0):
            for rr in (1.0, 2.0, 3.0):
                for tm in (15, 60):
                    st = atr * sm; r, t = sim(O, H, L, C, tag, s, st, st * rr, tm); v = r * 2 - 1.0; vL = v[t < grenze]; vT = v[t >= grenze]
                    rows.append(dict(Idee=nm, Stop_ATR=sm, Ziel_R=rr, Zeitstopp=tm, Trades_Tag=round(len(v) / nT, 2), WR=round((v > 0).mean() * 100) if len(v) else 0,
                                     PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / nT, 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r425_ideen.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print(f"\nIdeen getestet: {len(R)}")
    ok = R[(R.PF_L >= 4) & (R.PF_T >= 4) & (R.Trades_Tag >= 5)]; print(f"ERFOLG (PF >= 4 in Lernen UND Test, >= 5 Trades/Tag): {len(ok)}"); print(ok.to_string(index=False) if len(ok) else "  keine")
    for lo in (0.5, 2, 5, 10, 20):
        q = R[R.Trades_Tag >= lo]; q2 = q[(q.PF_L > 1) & (q.PF_T > 1)]
        b = q.assign(m=np.minimum(q.PF_L, q.PF_T)).sort_values("m", ascending=False).head(1)
        print(f">= {lo:4} Trades/Tag: {len(q):4d} Ideen | in Lernen UND Test > 1: {len(q2):4d} | > 1,5: {((q.PF_L > 1.5) & (q.PF_T > 1.5)).sum():3d} | >= 4: {((q.PF_L >= 4) & (q.PF_T >= 4)).sum()} | bestes min(PF_L,PF_T): {b.m.iloc[0] if len(b) else 0:.2f} ({b.Idee.iloc[0] if len(b) else '-'})")
    print("\nTop 20 nach min(PF Lernen, PF Test), >= 2 Trades/Tag:"); q = R[R.Trades_Tag >= 2].assign(min_PF=lambda d: np.minimum(d.PF_L, d.PF_T)).sort_values("min_PF", ascending=False)
    print(q.head(20).to_string(index=False))
main()
