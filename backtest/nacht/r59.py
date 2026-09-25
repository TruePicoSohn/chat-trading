# Runde 59: IFVG auf dem 1m-Chart mit Kontext aus hoeheren Zeitrahmen (nur abgeschlossene HTF-Kerzen, kein Repaint):
# EMA-Trend 15m/60m/240m, Tagesbias, IFVG-Richtung 15m/60m, Preis in offener 15m/60m-FVG, 60m-RSI, Sweeps.
# Daten ab 12/2024; Auswahl 2025, Pruefung 01-09/2026.
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, ".")
import markt, scalp, lib
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")])
A0 = pd.Timestamp("2025-01-01", tz="UTC").timestamp(); GRENZE = pd.Timestamp("2026-01-01", tz="UTC").timestamp(); MON = 20.8
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); u = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean(); w = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + u / w.replace(0, np.nan))).to_numpy()
def kerzen(d, tfm):
    k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
    k["tz"] = k.t // (60 * tfm) * 60 * tfm + 60 * tfm        # Zeitpunkt, ab dem die Kerze abgeschlossen ist
    return k
def zuordnen(tz, t):     # Index der letzten abgeschlossenen HTF-Kerze zum Zeitpunkt t
    return np.searchsorted(tz, t, side="right") - 1
m = sys.argv[1]; tick, pv = markt.SPEC[m]
d = markt.lade(m); d = d[d.t >= pd.Timestamp("2024-11-15", tz="UTC").timestamp()].reset_index(drop=True)
SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
o, h, l, c = (d[x].to_numpy(float) for x in "ohlc"); nym = d.nymin.to_numpy(); t1 = d.t.to_numpy(np.int64); tclose = t1 + 60; tag = d.tag.to_numpy()
pc = np.r_[c[0], c[:-1]]; atr1 = np.r_[np.nan, pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()[:-1]]
# ---- HTF-Merkmale je 1m-Kerze (am Schluss der 1m-Kerze bekannt)
H = {}
for tfm in (5, 15, 60, 240):
    k = kerzen(d, tfm); ix = zuordnen(k.tz.to_numpy(), tclose); ok = ix >= 0; ix = np.maximum(ix, 0)
    kc = k.c.to_numpy()
    for n in (20, 50):
        H[f"ema{n}_{tfm}"] = np.where(ok, np.sign(kc[ix] - ema(kc, n)[ix]), 0)
    if tfm == 60: H["rsi60"] = np.where(ok, rsi(kc)[ix], 50)
    if tfm in (15, 60):
        ko, kh, kl = k.o.to_numpy(), k.h.to_numpy(), k.l.to_numpy()
        # IFVG-Richtung auf dem HTF: letzte Inversion (Signal) und ihr Alter
        s = np.array(signale(ko, kh, kl, kc, 3, False)); sj = s[:, 0].astype(int); sd = s[:, 1].astype(int); stz = k.tz.to_numpy()[sj]
        q = np.searchsorted(stz, tclose, side="right") - 1
        H[f"ifvg{tfm}"] = np.where((q >= 0) & (tclose - stz[np.maximum(q, 0)] <= (4 if tfm == 15 else 24) * 3600), sd[np.maximum(q, 0)], 0)
        # offene FVG-Zonen: bullisch [h[A], l[C]] gueltig bis ein HTF-Schluss darunter; baerisch gespiegelt
        n = len(kc); inb = np.zeros(len(c), bool); ins = np.zeros(len(c), bool)
        for C in range(2, n):
            A = C - 2
            for pol in (1, -1):
                if pol == 1 and kl[C] > kh[A]: lo_, hi_ = kh[A], kl[C]
                elif pol == -1 and kh[C] < kl[A]: lo_, hi_ = kh[C], kl[A]
                else: continue
                ende = C + 1
                while ende < n and ende < C + 96 and not ((pol == 1 and kc[ende] < lo_) or (pol == -1 and kc[ende] > hi_)): ende += 1
                i0 = np.searchsorted(tclose, k.tz.iloc[C], side="left"); i1 = np.searchsorted(tclose, k.tz.iloc[min(ende, n - 1)], side="left")
                seg = slice(i0, i1)
                inn = (l[seg] <= hi_) & (h[seg] >= lo_)
                if pol == 1: inb[seg] |= inn
                else: ins[seg] |= inn
        H[f"fvgL{tfm}"] = inb; H[f"fvgS{tfm}"] = ins
    print(m, "HTF", tfm, flush=True)
# Tag: Vortagesschluss, Tagesoeffnung, Asia/London-Niveaus
g = d.groupby("tag"); TG = pd.DataFrame({"op": g.o.first(), "cl": g.c.last(), "hi": g.h.max(), "lo": g.l.min()}); TG["vc"] = TG.cl.shift(1); TG["vh"] = TG.hi.shift(1); TG["vl"] = TG.lo.shift(1)
tg = TG.reindex(tag)
kk = pd.DataFrame({"tag": tag, "h": h, "l": l}); dhi = kk.groupby("tag").h.cummax().to_numpy(); dlo = kk.groupby("tag").l.cummin().to_numpy()
rows = []
for K, ch in itertools.product((1, 3), (False, True)):
    s = np.array(signale(o, h, l, c, K, ch)); j = s[:, 0].astype(np.int64); dr = s[:, 1].astype(np.int64); ext = s[:, 2]
    st = np.abs(c[j] - ext) + tick
    F = {"-": np.ones(len(j), bool)}
    for tfm in (5, 15, 60, 240):
        for n in (20, 50): F[f"EMA{n} {tfm}m"] = H[f"ema{n}_{tfm}"][j] == dr
    F["Tag ueber Vortagesschluss"] = np.sign(c[j] - tg.vc.to_numpy()[j]) == dr
    F["Tagesoeffnung"] = np.sign(c[j] - tg.op.to_numpy()[j]) == dr
    F["IFVG 15m gleiche Richtung"] = H["ifvg15"][j] == dr; F["IFVG 60m gleiche Richtung"] = H["ifvg60"][j] == dr
    F["in 15m-FVG"] = np.where(dr == 1, H["fvgL15"][j], H["fvgS15"][j]); F["in 60m-FVG"] = np.where(dr == 1, H["fvgL60"][j], H["fvgS60"][j])
    F["RSI60 nicht ueberdehnt"] = np.where(dr == 1, H["rsi60"][j] < 70, H["rsi60"][j] > 30)
    F["RSI60 Ruecksetzer"] = np.where(dr == 1, H["rsi60"][j] < 50, H["rsi60"][j] > 50)
    F["Sweep Vortag"] = np.where(dr == 1, dlo[j] < tg.vl.to_numpy()[j], dhi[j] > tg.vh.to_numpy()[j])
    F["Discount/Premium"] = np.where(dr == 1, c[j] < (dhi[j] + dlo[j]) / 2, c[j] > (dhi[j] + dlo[j]) / 2)
    F["Stop 1-3 ATR"] = (st >= atr1[j]) & (st <= 3 * atr1[j])
    namen = list(F); kombis = [(x,) for x in namen] + list(itertools.combinations(namen[1:], 2))
    for (zn, (z0, z1)), fk in itertools.product({"NY 08-12": (480, 720), "NY 09:30-11:30": (570, 690), "NY 08-16": (480, 970), "London 03-08": (180, 480), "alle": (0, 1440)}.items(), kombis):
        mk0 = (st >= 4 * tick) & (nym[j] >= z0) & (nym[j] < z1) & (tclose[j] >= A0)
        for f in fk: mk0 = mk0 & F[f]
        for rich in ("beide", "long", "short"):
            mk = mk0 if rich == "beide" else mk0 & (dr == (1 if rich == "long" else -1))
            if mk.sum() < 80: continue
            for crv in (0.5, 0.75, 1.0, 1.5, 2.0):
                a = pd.DataFrame({"t": tclose[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": crv * st[mk], "bis": 0})
                tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                if len(tr) < 80: continue
                R = tr.R.to_numpy(); tt = tr.t_aus.to_numpy(); A = R[tt < GRENZE]; B = R[tt >= GRENZE]
                rows.append(dict(m=m, K=K, cisd="HT" if ch else "Er", zeit=zn, filter=" + ".join(fk), rich=rich, crv=crv, n=len(R), mon=len(R) / MON,
                                 wr=(R > 0).mean(), pf=scalp.pf(R), pf_a=scalp.pf(A), wr_a=(A > 0).mean(), n_b=len(B), pf_b=scalp.pf(B), wr_b=(B > 0).mean() if len(B) else np.nan))
    print(m, K, ch, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r59_{m}.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); F2 = lambda v: f"{v:.2f}"
x = e[e.mon >= 8]
print(f"\n=== {m} 1m: {len(e)} Kombis, Anteil PF>1: {(e.pf > 1).mean():.2f}")
print("-- ohne HTF-Filter (Basis):"); print(e[(e.filter == "-") & (e.mon >= 8)].sort_values("pf_a", ascending=False).head(8).to_string(index=False, float_format=F2))
print("-- Top 30 nach PF 2025 (>= 8 Trades/Monat), rechts 2026:"); print(x.sort_values("pf_a", ascending=False).head(30).to_string(index=False, float_format=F2))
print("-- 2025 UND 2026 PF >= 1,2 (>= 8 Trades/Monat):"); y = x[(x.pf_a >= 1.2) & (x.pf_b >= 1.2)]; print(len(y)); print(y.sort_values("pf", ascending=False).head(30).to_string(index=False, float_format=F2))
print("-- welche Filter tauchen in den robusten Kombis am haeufigsten auf:"); print(pd.Series([f for fk in y["filter"] for f in fk.split(" + ")]).value_counts().head(15).to_string())
