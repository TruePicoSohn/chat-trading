# r832: Instagram-Gold-Bots optimieren - Zeitfenster, Abstaende relativ zur ATR14, Gitter nur in Trendrichtung. Vorab r832_vorab.json (Commit 433917d).
# Lernen 2009-17, Pruefen 2018-26. Jeder Tick, Mittelkurs, Stops zum Kurs. Aufruf: cd backtest/nacht && python3 r832_insta_opt.py
import glob, numpy as np, pandas as pd, pyarrow.parquet as pq, numba
exec(open("r831_insta_gold.py").read().split("A_D = ")[0].replace("@numba.njit(cache=True)", "@numba.njit"))   # sar() (r831 v2), entpacke

@numba.njit(cache=True)
def gitter2(m, g, N, tp, sl, seite):
    """Stop-Gitter O(1) je Tick: N Buy-Stops ueber / N Sell-Stops unter p0 (seite 1 = nur Buy, -1 = nur Sell, 0 = beide); Korb zu bei >= tp, <= -sl (sl<0: kein Stop), Fensterende."""
    n = len(m); brut = 0.0; runden = 0; p0 = m[0]; nb = 0; ns = 0; sb = 0.0; ss = 0.0
    for j in range(n):
        p = m[j]
        if seite >= 0:
            while nb < N and p >= p0 + g * (nb + 1): nb += 1; sb += p
        if seite <= 0:
            while ns < N and p <= p0 - g * (ns + 1): ns += 1; ss += p
        cnt = nb + ns
        if cnt > 0:
            s = nb * p - sb + ss - ns * p
            if s >= tp or (sl > 0 and s <= -sl) or j == n - 1:
                brut += s; runden += cnt; p0 = p; nb = 0; ns = 0; sb = 0.0; ss = 0.0
    return brut, runden

# Selbstpruefung gitter2 gegen gitter (r831) bei beidseitig auf erfundener Reihe
_m = np.cumsum(np.random.default_rng(1).normal(0, 0.2, 20000)) + 2000.0
a1, a2 = gitter(_m, 0.3, 11, 3.0, 3.0); b1, b2 = gitter2(_m, 0.3, 11, 3.0, 3.0, 0)
assert abs(a1 - b1) < 1e-6 and a2 == b2, (a1, b1, a2, b2)

FEN = {"W0": (60, 1290), "W1": (420, 600), "W2": (780, 960)}
GV = [(w, f, ex, sd) for w in FEN for f in (0.02, 0.05, 0.10) for ex in ("10/10", "20/-") for sd in ("beide", "trend")]
SV = [(w, f) for w in FEN for f in (0.05, 0.10, 0.20)]
dateien = sorted(glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet"))
hoch, tief, schluss, zeilen = [], [], [], []
for i, fpath in enumerate(dateien):
    D = entpacke(pq.read_table(fpath)); mid = ((D.bid.to_numpy() + D.ask.to_numpy()) / 2).astype(np.float64)
    t = D.t.to_numpy() // 1000; mi = (t % 86400) // 60; ok = np.isfinite(mid)
    if ok.sum() < 3600: continue
    tag = pd.Timestamp(int(t[0]), unit="s").normalize()
    if len(schluss) >= 20:
        atr = float(np.mean(np.array(hoch[-14:]) - np.array(tief[-14:]))); trend = 1 if schluss[-1] > np.mean(schluss[-20:]) else -1
        z = {"tag": tag}
        for w, (a, b) in FEN.items():
            sel = ok & (mi >= a) & (mi < b); m = mid[sel]
            if len(m) < 500:
                continue
            for (w2, f, ex, sd) in GV:
                if w2 != w: continue
                g = f * atr; tm, sm = (10, 10) if ex == "10/10" else (20, -1)
                z[f"G|{w}|{f}|{ex}|{sd}|g"], z[f"G|{w}|{f}|{ex}|{sd}|n"] = gitter2(m, g, 11, tm * g, sm * g if sm > 0 else -1.0, 0 if sd == "beide" else trend)
            for (w2, f) in SV:
                if w2 != w: continue
                z[f"S|{w}|{f}|g"], z[f"S|{w}|{f}|n"] = sar(m, f * atr)
        zeilen.append(z)
    hoch.append(mid[ok].max()); tief.append(mid[ok].min()); schluss.append(mid[ok][-1])
    if i % 500 == 0: print(f"{i}/{len(dateien)} {tag.date()}", flush=True)
R = pd.DataFrame(zeilen).set_index("tag").fillna(0.0); R.to_parquet("r832_tage.parquet")
LOG = []
def q(s): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
L, P = R.index.year <= 2017, R.index.year >= 2018
namen = [f"G|{w}|{f}|{ex}|{sd}" for (w, f, ex, sd) in GV] + [f"S|{w}|{f}" for (w, f) in SV]
E = []
for nm in namen:
    br, nr = R[nm + "|g"], R[nm + "|n"]; net = lambda c: br - nr * c
    E.append(dict(nm=nm, tageL=int((nr[L] > 0).sum()), rund=nr[nr > 0].mean(), pfL=pf(net(0.2)[L]), pfP=pf(net(0.2)[P]), pfP35=pf(net(0.35)[P]),
                  sumL=net(0.2)[L].sum(), sumP=net(0.2)[P].sum(), brutL=pf(br[L]), brutP=pf(br[P])))
E = pd.DataFrame(E).sort_values("pfL", ascending=False)
q(f"r832 - {len(R)} Tage | 45 Varianten | Kosten 0,20 $ je Runde | Summe in $ je 0,01 Lot (1 oz)")
for _, e in E.iterrows():
    q(f"  {e.nm:34s} Tage L {e.tageL:4d} | Runden/Tag {e.rund:6.1f} | brutto PF L {e.brutL:.2f} P {e.brutP:.2f} | netto PF Lernen {e.pfL:.2f} ({e.sumL:+8,.0f}) | Pruefen {e.pfP:.2f} ({e.sumP:+8,.0f}) | Pruefen 0,35: {e.pfP35:.2f}")
zul = E[(E.pfL > 1.1) & (E.tageL >= 200)]; best = zul[(zul.pfP > 1.1) & (zul.pfP35 > 1.0)]
q(f"\n  zulaessig im Lernen: {len(zul)} von 45 | davon in der Pruefung bestanden: {len(best)}")
q(f"=============== ERGEBNIS r832: " + (", ".join(best.nm) if len(best) else "KEINE Variante besteht die Pruefung"))
open("r832_log.txt", "w").write("\n".join(LOG) + "\n")
