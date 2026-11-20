# Runde 509: David-V2-Logik (EMA-Trend mit ATR-Neutralzone + RSI-Pullback-Kreuz, Stop k*ATR14, Ziel RR, Gewinn-Absicherung 1,6R -> +0,2R,
# Tagesverlust-Grenze 2R je UTC-Tag, eine Position) auf Gold, 4 Jahre echte Ticks (HistData 2023-25, Binance 2026), 1-s-Ausfuehrung.
# (1) Nachbarschaft: TF 30/60/120/240 min (Serverzeit NY+7), RSI 30/35/40, ATR-Stop 1,0/1,5/2,0, RR 1,5/2/3, Puffer 0/0,25/0,5, Absicherung an/aus, EMA 100/200/300.
# (2) Kontrolle "Gold steigt": zufaellige Long-Einstiege im Aufwaertstrend (gleiche Ausstiege), 100x.
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
JAHRE = {"XAUH23": 2023, "XAUH24": 2024, "XAUH25": 2025, "XAU": 2026}; KOSTEN = 0.30

def kerzen_srv(asset, tf, versatz_min=0):
    k = pd.read_parquet(f"daten/hf/{asset}_1s.parquet", columns=["o", "h", "l", "c"]); s = k.index.to_numpy()
    srv = pd.to_datetime(s, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7) - pd.Timedelta(minutes=versatz_min)
    g = srv.floor(f"{tf}min")
    a = k.groupby(g.to_numpy(), sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    ende = k.groupby(g.to_numpy(), sort=True).apply(lambda x: x.index[-1]) if False else pd.Series(s).groupby(g.to_numpy()).max()
    a["s_last"] = ende.reindex(a.index).to_numpy(); return a

def indik(a, ema_n):
    c = a.c; e = c.ewm(span=ema_n, adjust=False).mean().to_numpy()
    d = c.diff(); ag = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); al = (-d).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = (100 - 100 / (1 + ag / al.where(al > 0))).fillna(50).to_numpy()
    pc = c.shift(1); tr = pd.concat([a.h - a.l, (a.h - pc).abs(), (a.l - pc).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    return c.to_numpy(), e, rsi, atr

@numba.njit(cache=True)
def handel(s0, c, hi, lo, e_sec, e_dir, e_stopd, rr, sicher, kosten, tag_stop):
    n = len(c); m = len(e_sec); R = np.full(m, np.nan); t_ein = np.full(m, -1, np.int64); frei = -1; tag_akt = -1; tag_r = 0.0
    for k in range(m):
        i = e_sec[k] - s0 + 1
        if i <= frei or i >= n - 2: continue
        tag = (i + s0) // 86400
        if tag != tag_akt: tag_akt = tag; tag_r = 0.0
        if tag_r <= -tag_stop: continue
        d = e_dir[k]; ein = c[i]; sd = e_stopd[k]
        if sd <= 0: continue
        sl = ein - d * sd; tp = ein + d * rr * sd; trig = ein + d * 1.6 * sd; lock = ein + d * 0.2 * sd; gesichert = not sicher; aus = np.nan; q = i + 1
        while q < n:
            if (d == 1 and lo[q] <= sl) or (d == -1 and hi[q] >= sl):
                aus = min(sl, hi[q]) if d == 1 else max(sl, lo[q]); break
            if (d == 1 and hi[q] >= tp) or (d == -1 and lo[q] <= tp): aus = tp; break
            if not gesichert and ((d == 1 and hi[q] >= trig) or (d == -1 and lo[q] <= trig)): sl = lock; gesichert = True
            q += 1
        if np.isnan(aus): continue
        R[k] = ((aus - ein) * d - kosten) / sd; t_ein[k] = i + s0; frei = q
        tag_r += R[k]
    return R, t_ein

if __name__ == "__main__":
    zeilen = []; kontrolle = []; rng = np.random.default_rng(509)
    for asset, jahr in JAHRE.items():
        s0, c1, hi, lo, *_ = raster(asset)
        for tf in (30, 60, 120, 240):
            a = kerzen_srv(asset, tf); s_next = a.s_last.to_numpy() + 1     # Signal = erste Sekunde nach Kerzenschluss
            for ema_n in (100, 200, 300):
                c, e, rsi, atr = indik(a, ema_n); gueltig = np.arange(len(c)) >= 2 * ema_n
                for rsi_l, mult, rr, puf, sich in itertools.product((30, 35, 40), (1.0, 1.5, 2.0), (1.5, 2.0, 3.0), (0.0, 0.25, 0.5), (True, False)):
                    up = c > e + puf * atr; dn = c < e - puf * atr; rp = np.roll(rsi, 1)
                    lg = up & (rp <= rsi_l) & (rsi > rsi_l) & gueltig; sh = dn & (rp >= 100 - rsi_l) & (rsi < 100 - rsi_l) & gueltig
                    idx = np.flatnonzero(lg | sh)
                    if len(idx) < 5: continue
                    d = np.where(lg[idx], 1, -1).astype(np.int64)
                    R, te = handel(s0, c1, hi, lo, s_next[idx].astype(np.int64), d, mult * atr[idx], rr, sich, KOSTEN, 2.0)
                    ok = np.isfinite(R); r = R[ok]; dd = d[ok]
                    zeilen.append(dict(jahr=jahr, tf=tf, ema=ema_n, rsi=rsi_l, mult=mult, rr=rr, puffer=puf, sicher=sich, n=len(r), pf=pf(r), R=r.sum(),
                                       pf_long=pf(r[dd == 1]), pf_short=pf(r[dd == -1]), R_long=r[dd == 1].sum(), R_short=r[dd == -1].sum()))
                    if tf == 60 and ema_n == 200 and rsi_l == 35 and mult == 1.5 and rr == 2.0 and puf == 0.25 and sich:
                        kand = np.flatnonzero(up & gueltig); nl = int((d == 1).sum())
                        for z in range(100):
                            w = np.sort(rng.choice(kand, nl, replace=False))
                            Rz, _ = handel(s0, c1, hi, lo, s_next[w].astype(np.int64), np.ones(nl, np.int64), mult * atr[w], rr, sich, KOSTEN, 2.0)
                            kontrolle.append(dict(jahr=jahr, pf=pf(Rz[np.isfinite(Rz)]), R=np.nansum(Rz)))
            print(asset, tf, "fertig", flush=True)
        del c1, hi, lo
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r509_david_nachbarn.csv", index=False); K = pd.DataFrame(kontrolle)
    key = ["tf", "ema", "rsi", "mult", "rr", "puffer", "sicher"]
    B = Z[(Z.tf == 60) & (Z.ema == 200) & (Z.rsi == 35) & (Z.mult == 1.5) & (Z.rr == 2.0) & (Z.puffer == 0.25) & Z.sicher]
    print("\nBasis (David H1-Einstellung, Vektor-Nachbau):"); print(B[["jahr", "n", "pf", "R", "pf_long", "pf_short", "R_long", "R_short"]].to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print("\nKontrolle zufaellige Long-Einstiege im Aufwaertstrend (gleiche Anzahl, gleiche Ausstiege):")
    for j, g in K.groupby("jahr"): print(f"  {j}: PF Median {g.pf.median():.2f} (90 % {g.pf.quantile(0.9):.2f}), R Median {g.R.median():+.1f}")
    print("\nNachbarschaft je Jahr und Zeiteinheit (Anteil PF>1 / Median-PF):")
    print(Z.groupby(["tf", "jahr"]).pf.agg(lambda x: f"{(x > 1).mean():.0%} / {x.median():.2f}").unstack().to_string())
    P = Z.pivot_table(index=key, columns="jahr", values="pf"); alle = (P > 1).all(axis=1)
    print(f"\nPF>1 in allen 4 Jahren: {alle.sum()} von {len(P)} ({alle.mean():.0%})")
    S = Z.pivot_table(index=key, columns="jahr", values="R").sum(axis=1); print(f"Gewinn ueber 4 Jahre: {(S > 0).mean():.0%} der Nachbarn")
    for col in ("tf", "ema", "rsi", "mult", "rr", "puffer", "sicher"):
        g = Z.groupby([col, "jahr"]).pf.median().unstack(); print(f"  {col}: " + " | ".join(f"{i}: " + "/".join(f"{v:.2f}" for v in row) for i, row in g.iterrows()))
    L = Z.groupby("jahr")[["R_long", "R_short"]].median(); print("\nMedian R Long vs Short je Jahr:\n" + L.to_string(float_format=lambda v: f"{v:+.1f}"))
