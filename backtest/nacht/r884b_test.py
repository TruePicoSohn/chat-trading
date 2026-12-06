# r884b: Orderflow-Ereignisse x Rahmen x Zeiteinheit auf MNQ-Tick-Kerzen. Vorab r884_vorab.json (Commit 8589603). Aufruf: cd backtest/nacht && python3 r884b_test.py
import numpy as np, pandas as pd, numba
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
KOST, GRENZE = 1.5, pd.Timestamp("2025-12-01")
@numba.njit
def lauf(o, h, l, c, tagid, sig, sd, art, lim, gueltig, maxb, kost):
    """sig[i] Richtung am Schluss i; art 0 = Markt naechste Eroeffnung, 1 = Limit lim[i] ab i+1 fuer gueltig Kerzen; sd Stopabstand bzw. Stop-Kurs (art 1); Ziel 2R; Ausstieg Zeit/Sitzungsende."""
    n = len(c); E = np.zeros(n, np.int64); R = np.zeros(n); RP = np.zeros(n); z = 0; i = 0
    while i < n - 1:
        if sig[i] == 0: i += 1; continue
        d = sig[i]; j = i + 1
        if tagid[j] != tagid[i]: i += 1; continue
        if art == 0:
            e = o[j]; st = e - d * sd[i]; s0 = 1
        else:
            e = np.nan; jj = j
            while jj < n and jj <= i + gueltig and tagid[jj] == tagid[i]:
                if (d == 1 and l[jj] <= lim[i]) or (d == -1 and h[jj] >= lim[i]):
                    e = o[jj] if d * (o[jj] - lim[i]) <= 0 else lim[i]; break
                jj += 1
            if np.isnan(e): i += 1; continue
            j = jj; st = sd[i]
            if d * (e - st) <= 0: i += 1; continue
            if e == o[jj]: s0 = 1                                                          # Fuellung zur Eroeffnung (Luecke): Pfad ab nahem Extrem
            else:
                # Fuellung im Kerzenverlauf: vorsichtig zuerst Stop pruefen; Ziel nur mit dem Extrem NACH der Fuellung
                if (d == 1 and l[jj] <= st) or (d == -1 and h[jj] >= st):
                    Rp0 = d * (e - st); E[z] = j; R[z] = (d * (st - e) - kost) / Rp0; RP[z] = Rp0; z += 1; i = jj + 1; continue
                fill_zuerst = (h[jj] - o[jj] >= o[jj] - l[jj]) if d == 1 else (h[jj] - o[jj] < o[jj] - l[jj])   # Fuellseite ist das nahe Extrem
                s0 = 2 if fill_zuerst else 3                                               # 3 = Rest der Kerze ueberspringen
        Rp = d * (e - st); tp = e + d * 2 * Rp; px = np.nan; k = j; s = s0
        while k < n and tagid[k] == tagid[i]:
            if h[k] - o[k] < o[k] - l[k]: nr, fr = h[k], l[k]
            else: nr, fr = l[k], h[k]
            while s < 3:
                p = o[k] if s == 0 else (nr if s == 1 else fr)
                if d * (p - st) <= 0: px = p if s == 0 else st; break
                if d * (p - tp) >= 0: px = p if s == 0 else tp; break
                s += 1
            if not np.isnan(px): break
            if k - j + 1 >= maxb or k + 1 >= n or tagid[k + 1] != tagid[i]: px = c[k]; break
            k += 1; s = 0
        E[z] = j; R[z] = (d * (px - e) - kost) / Rp; RP[z] = Rp; z += 1; i = k + 1
    return E[:z], R[:z], RP[:z]
M = pd.read_parquet("r882_mnq_tag.parquet"); H60 = pd.read_parquet("r884_mnq_60m.parquet").sort_values(["tag", "m"]).reset_index(drop=True)
H60["ema"] = H60.c.ewm(span=20, adjust=False).mean(); H60["ende"] = H60.tag + pd.to_timedelta(H60.m + 60, unit="m"); H60["tr60"] = np.sign(H60.c - H60.ema)
RC = H60.groupby("tag").c.last(); TT = np.sign(RC - RC.rolling(20).mean()).shift(1)            # Vortag ueber/unter SMA20
ERG = []
for tf in (1, 5, 15):
    B = pd.read_parquet(f"r884_mnq_{tf}m.parquet").sort_values(["tag", "m"]).reset_index(drop=True)
    o, h, l, c, v, dl, big = (B[x].to_numpy(float) for x in ("o", "h", "l", "c", "v", "delta", "big"))
    tagid = pd.factorize(B.tag)[0].astype(np.int64); dr = np.abs(dl) / np.maximum(v, 1); kr = np.sign(c - o)
    S = lambda x: pd.Series(x)
    q80, q60 = (S(dr).rolling(100, min_periods=50).quantile(qq).shift(1).values for qq in (0.8, 0.6))
    br = np.abs(big) / np.maximum(v, 1); q90b = S(br).rolling(100, min_periods=50).quantile(0.9).shift(1).values
    vmed = S(v).rolling(20, min_periods=10).median().shift(1).values; atr = S(h - l).rolling(14, min_periods=7).mean().shift(1).values
    c20max, c20min = S(c).rolling(20).max().values, S(c).rolling(20).min().values; d20 = S(dl).rolling(20).sum().values
    sig = {}
    sig["E1"] = np.where((dr >= q80) & (v >= 1.5 * vmed) & (np.sign(dl) == kr) & (kr != 0), kr, 0)
    sig["E2"] = np.where((v >= 2 * vmed) & (dr >= q80) & (np.sign(dl) == -kr) & (kr != 0), kr, 0)
    sig["E3"] = np.where((c >= c20max) & (d20 < 0), -1, np.where((c <= c20min) & (d20 > 0), 1, 0))
    sig["E5"] = np.where((br >= q90b) & (np.sign(big) == kr) & (kr != 0), kr, 0)
    h2, l2, dlm, drm, q60m = np.r_[np.nan, np.nan, h[:-2]], np.r_[np.nan, np.nan, l[:-2]], np.r_[np.nan, dl[:-1]], np.r_[np.nan, dr[:-1]], np.r_[np.nan, q60[:-1]]
    same = np.r_[False, False, (tagid[2:] == tagid[:-2])]
    fb = same & (l > h2) & (dlm > 0) & (drm >= q60m); fs = same & (h < l2) & (dlm < 0) & (drm >= q60m)
    sig["E4"] = np.where(fb, 1, np.where(fs, -1, 0)); lim4 = np.where(fb, l, np.where(fs, h, np.nan)); st4 = np.where(fb, h2 - 0.1 * atr, np.where(fs, l2 + 0.1 * atr, np.nan))
    # Rahmen
    ende = B.tag + pd.to_timedelta(B.m + tf, unit="m"); ix = np.searchsorted(H60.ende.values, ende.values, side="right") - 1
    tr60 = np.where(ix >= 0, H60.tr60.values[np.maximum(ix, 0)], 0)
    cpv = B.groupby("tag").pv.cumsum().values; cv = B.groupby("tag").v.cumsum().values; vw = np.sign(c - cpv / np.maximum(cv, 1))
    rt = {"C0": None, "C1": tr60, "C2": vw, "C3": TT.reindex(B.tag).values, "C4": np.sign(M.on_imb.reindex(B.tag).values)}
    for en, sg in sig.items():
        for cn, r_ in rt.items():
            s_ = sg if r_ is None else np.where(sg == np.nan_to_num(r_), sg, 0)
            s_ = s_.astype(np.int64)
            if en == "E4": Ei, Rr, Rp = lauf(o, h, l, c, tagid, s_, np.nan_to_num(st4), 1, np.nan_to_num(lim4), 20, 30, KOST)
            else:
                on = np.r_[o[1:], np.nan]; sd = np.where(s_ == 1, np.maximum(on - l, 0.5 * atr), np.maximum(h - on, 0.5 * atr))
                Ei, Rr, Rp = lauf(o, h, l, c, tagid, s_, np.nan_to_num(sd, nan=1e9), 0, np.zeros(1), 0, 30, KOST)
            if len(Ei) < 30: continue
            tg = B.tag.values[Ei]; L, P = tg < np.datetime64(GRENZE), tg >= np.datetime64(GRENZE); rl, rp = Rr[L], Rr[P]
            if len(rl) < 50 or len(rp) < 30: continue
            t = rl.mean() / rl.std() * np.sqrt(len(rl))
            ERG.append(dict(tf=tf, e=en, c=cn, nL=len(rl), nP=len(rp), pfL=pf(rl), pfP=pf(rp), mL=rl.mean(), mP=rp.mean(), p=pw(t), proTag=len(Rr) / B.tag.nunique(), p2=pf(rp - KOST / Rp[P])))
    q(f"  {tf} Min fertig ({sum(1 for e in ERG if e['tf'] == tf)} Varianten)")
E = pd.DataFrame(ERG)
E = E.sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1.0) & (E.nP >= 30)
q(f"\nr884 - {m} Varianten | BH-FDR q 0,10: {E.bh.sum()} | im Pruefen bestaetigt: {E.ok.sum()} | Pruefen PF > 1: {(E.pfP > 1).mean():.0%}")
q("  TF  Ereig Rahmen | Lernen n  PF   Mittel R  p      | Pruefen n  PF   Mittel R  dopp.K | Trades/Tag | BH ok")
for r in E.head(25).itertuples():
    q(f"  {r.tf:2d}  {r.e}    {r.c}    | {r.nL:5d} {r.pfL:5.2f} {r.mL:+.3f} {r.p:.4f} | {r.nP:5d} {r.pfP:5.2f} {r.mP:+.3f} {r.p2:5.2f} | {r.proTag:5.1f} | {'J' if r.bh else '-'} {'J' if r.ok else '-'}")
q("\n  Median PF je Ereignis (Lernen / Pruefen): " + " | ".join(f"{e}: {g.pfL.median():.2f}/{g.pfP.median():.2f}" for e, g in E.groupby("e")))
q("  Median PF je Rahmen  (Lernen / Pruefen): " + " | ".join(f"{e}: {g.pfL.median():.2f}/{g.pfP.median():.2f}" for e, g in E.groupby("c")))
q("  Median PF je Zeiteinheit (Lernen / Pruefen): " + " | ".join(f"{e} Min: {g.pfL.median():.2f}/{g.pfP.median():.2f}" for e, g in E.groupby("tf")))
E.to_csv("r884_ergebnis.csv", index=False); open("r884_log.txt", "w").write("\n".join(LOG) + "\n")
