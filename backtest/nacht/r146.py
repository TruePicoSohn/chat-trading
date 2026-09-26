# Runde 146: Volumenprofil-Strategien NEU mit korrektem Profil (r145 zeigte: r138 legte POC/VAH/VAL 50+ Pkt daneben).
# Profil: Vorwoche (So 18:00 - Fr) bzw. Vortag (18:00-17:00 NY), 1000 Zeilen, Value Area 70 %.
#   "HL"   = Kerzenvolumen gleichmaessig ueber Hoch-Tief der 1m-Kerze verteilt (r145: VAH/VAL ~1-1,5 Pkt genau, POC ~6-8 Pkt)
#   "TICK" = exakt aus echten Trades (nur MBT 2025-2026, Databento)
# Maerkte: MNQ, MGC, MES (CME 1m 09/2021-09/2026, unangepasste Preise, Profil nur wenn gleicher Kontrakt), BTC-Binance 1m (5 J., HL),
#          MBT (CME Micro-BTC, 1m aus echten Ticks 2025-2026, HL und TICK).
# Strategien auf 15m-Schlusskursen, Einstieg Market naechste 1m-Eroeffnung +1 Tick, Stop/Ziel auf 1m (Stop zuerst), flat 16:10 NY:
#   SweepMSS  = Nutzer-Regel: Docht durch Level, Schluss zurueck, danach 15m-Schluss ueber letztes Swing-Hoch (Short gespiegelt), max 8 Kerzen
#   Sweep     = nur Docht durch Level + Schluss zurueck, sofort rein (ohne MSS)
#   Akzeptanz = zwei 15m-Schluesse in Folge ausserhalb VAH/VAL -> Ausbruch mitgehen
#   80%-Regel = Tag eroeffnet 09:30 ausserhalb der Value Area, zwei 15m-Schluesse zurueck in der VA -> zur Gegenseite, Stop hinter Tagesextrem
# Ziele: Gegenseite der VA / POC / 1R / 2R.  Filter: -, mit 60m-Trend (EMA20), gegen Trend.  Fenster: RTH 09:30-15:45 oder ganzer Tag.
# Kontrolle: Muenzwurf-Richtung. Lernzeit bis 2023 / Pruefung ab 2024 (MBT: 2025 / 2026). Gebuehr je Runde: MNQ/MGC/MES 2,48 $, MBT/BTC 4 $.
import sys, os, glob, itertools; os.environ["ROH"] = "1"
import numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt
src = open("nacht/r63.py").read(); exec(src[src.index("@numba.njit\ndef sim2"):src.index("rows = []; SPEICHER")].replace("@numba.njit", "@__import__('numba').njit"))
ZEILEN = 1000

def va(hist, mitte):
    p = int(np.argmax(hist)); a = b = p; s = hist[p]; g = hist.sum()
    while s < 0.7 * g and (a > 0 or b < len(hist) - 1):
        x = hist[a - 1] if a > 0 else -1; y = hist[b + 1] if b < len(hist) - 1 else -1
        if x >= y: a -= 1; s += x
        else: b += 1; s += y
    return mitte[p], mitte[b], mitte[a]
def prof_hl(l, h, v):
    lo, hi = l.min(), h.max()
    if hi <= lo or v.sum() <= 0: return None
    w = (hi - lo) / ZEILEN; i = np.clip(((l - lo) / w).astype(int), 0, ZEILEN - 1); j = np.clip(((h - lo) / w).astype(int), 0, ZEILEN - 1)
    x = v / (j - i + 1); df = np.zeros(ZEILEN + 1); np.add.at(df, i, x); np.add.at(df, j + 1, -x)
    return va(np.cumsum(df)[:ZEILEN], lo + (np.arange(ZEILEN) + 0.5) * w)
def prof_tick(px, sz):
    lo, hi = px.min(), px.max()
    if hi <= lo: return None
    hist, k = np.histogram(px, bins=ZEILEN, range=(lo, hi), weights=sz); return va(hist, (k[:-1] + k[1:]) / 2)
def perioden(t_s):
    ny = pd.to_datetime(t_s, unit="s", utc=True).tz_convert("America/New_York") + pd.Timedelta(hours=6)
    return {"Woche": ny.to_period("W-SUN").astype(str).to_numpy(), "Tag": ny.strftime("%Y-%m-%d").to_numpy()}
def ema(x, n):
    a = 2 / (n + 1); o = np.empty(len(x)); o[0] = x[0]
    for i in range(1, len(x)): o[i] = a * x[i] + (1 - a) * o[i - 1]
    return o

def mbt_bars():
    rows = []
    for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
        d = pd.read_parquet(f, columns=["t", "price", "size"])
        if len(d) == 0: continue
        g = d.groupby(d.t // 60000).agg(o=("price", "first"), h=("price", "max"), l=("price", "min"), c=("price", "last"), v=("size", "sum"))
        g["t"] = g.index * 60; rows.append(g.reset_index(drop=True))
    d = pd.concat(rows).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["nymin"] = ny.dt.hour * 60 + ny.dt.minute
    # Kontraktwechsel des Continuous (Volumen-Roll) erkennen: Sprung > 0,6 % zwischen zwei Minuten innerhalb 5 Min -> neue "sym"
    spr = (d.o / d.c.shift() - 1).abs().fillna(0) > 0.006; d["sym"] = spr.cumsum().astype(str); return d
def mbt_tickprofile(art):
    out = {}
    for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
        d = pd.read_parquet(f, columns=["t", "price", "size"])
        if len(d): out.setdefault("x", []).append(d)
    d = pd.concat(out["x"]); key = perioden(d.t.to_numpy() // 1000)[art]; res = {}
    for k, idx in pd.Series(np.arange(len(d))).groupby(key):
        i = idx.to_numpy(); p = prof_tick(d.price.to_numpy()[i], d["size"].to_numpy(float)[i])
        if p: res[k] = p
    return res

def levels(d, art, quelle):
    key = perioden(d.t.to_numpy())[art]; sym = d.sym.to_numpy(); lv = {}; psym = {}
    tp = mbt_tickprofile(art) if quelle == "TICK" else None
    for k, idx in pd.Series(np.arange(len(d))).groupby(key):
        i = idx.to_numpy(); s = set(sym[i])
        if len(s) != 1: continue
        p = tp.get(k) if tp is not None else prof_hl(d.l.to_numpy()[i], d.h.to_numpy()[i], d.v.to_numpy(float)[i])
        if p and d.l.to_numpy()[i].min() <= p[0] <= d.h.to_numpy()[i].max(): lv[k] = p; psym[k] = s.pop()
    ks = sorted(lv); vor = {ks[q]: (lv[ks[q - 1]], psym[ks[q - 1]]) for q in range(1, len(ks))}
    P = np.full((len(d), 3), np.nan)
    for q, (k, s) in enumerate(zip(key, sym)):
        if k in vor and vor[k][1] == s: P[q] = vor[k][0]
    return P

def signale(d, P, tick, piv=2, max_k=8):
    g = (d.t // 900).to_numpy(); ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
    h1, l1 = d.h.to_numpy(), d.l.to_numpy()
    O = d.o.to_numpy()[ia]; C = d.c.to_numpy()[ix]; H = np.maximum.reduceat(h1, ia); L = np.minimum.reduceat(l1, ia)
    J = ix; LV = P[ia]; NM = d.nymin.to_numpy()[ia]; TG = perioden(d.t.to_numpy()[ia])["Tag"]; n = len(C); S = []
    ph = np.full(n, np.nan); pl = np.full(n, np.nan); a_ = b_ = np.nan
    for i in range(n):
        if i >= 2 * piv:
            m = i - piv
            if H[m] == H[m - piv:i + 1].max(): a_ = H[m]
            if L[m] == L[m - piv:i + 1].min(): b_ = L[m]
        ph[i] = a_; pl[i] = b_
    def ziele(dr, px, stop, poc, vah, val):
        z = {"1R": stop, "2R": 2 * stop}
        g_ = (vah - px) if dr == 1 else (px - val)
        if g_ > tick: z["Gegenseite"] = g_
        p_ = (poc - px) * dr
        if p_ > tick: z["POC"] = p_
        return z
    for i in range(1, n - 1):
        poc, vah, val = LV[i]
        if np.isnan(poc): continue
        for lvl, lname in ((val, "VAL"), (vah, "VAH"), (poc, "POC")):
            for dr in ((1,) if lname == "VAL" else (-1,) if lname == "VAH" else (1, -1)):
                if not ((L[i] < lvl < C[i]) if dr == 1 else (H[i] > lvl > C[i])): continue
                ext = L[i] if dr == 1 else H[i]; stop = abs(C[i] - ext) + tick
                S.append(("Sweep", lname, J[i], dr, stop, ziele(dr, C[i], stop, poc, vah, val)))
                ref = ph[i - 1] if dr == 1 else pl[i - 1]
                if np.isnan(ref): continue
                for q in range(i, min(i + max_k + 1, n)):
                    if q > i and ((dr == 1 and L[q] < ext) or (dr == -1 and H[q] > ext)): break
                    if (dr == 1 and C[q] > ref) or (dr == -1 and C[q] < ref):
                        stop = abs(C[q] - ext) + tick; S.append(("SweepMSS", lname, J[q], dr, stop, ziele(dr, C[q], stop, poc, vah, val))); break
        if i >= 2 and not np.isnan(LV[i - 2][0]):
            for dr, lvl, lname in ((1, vah, "VAH"), (-1, val, "VAL")):
                if (C[i] - lvl) * dr > 0 and (C[i - 1] - lvl) * dr > 0 and (C[i - 2] - lvl) * dr <= 0:
                    ext = min(L[i - 1], L[i]) if dr == 1 else max(H[i - 1], H[i]); stop = abs(C[i] - ext) + tick
                    S.append(("Akzeptanz", lname, J[i], dr, stop, {"1R": stop, "2R": 2 * stop, "3R": 3 * stop}))
    # 80 %-Regel je Tag
    for tag in pd.unique(TG):
        w = np.flatnonzero((TG == tag) & (NM >= 570) & (NM < 945))
        if len(w) < 3 or NM[w[0]] != 570: continue
        poc, vah, val = LV[w[0]]
        if np.isnan(poc): continue
        o = O[w[0]]; dr = -1 if o > vah else 1 if o < val else 0
        if dr == 0: continue
        for k in range(1, len(w)):
            a, b = w[k - 1], w[k]
            if val < C[a] < vah and val < C[b] < vah:
                ext = H[w[0]:b + 1].max() if dr == -1 else L[w[0]:b + 1].min(); stop = abs(C[b] - ext) + tick
                S.append(("80%-Regel", "VA", J[b], dr, stop, ziele(dr, C[b], stop, poc, vah, val))); break
    return S

def trend60(d):
    k = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); e = ema(k.c.to_numpy(), 20); tz = (k.t.to_numpy() // 3600 + 1) * 3600
    ix = np.searchsorted(tz, d.t.to_numpy() + 60, side="right") - 1; r = np.where(ix >= 0, np.sign(k.c.to_numpy()[np.maximum(ix, 0)] - e[np.maximum(ix, 0)]), 0)
    return r

def lauf(name, d, tick, pv, fee, quellen, split):
    d = d.reset_index(drop=True); arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tr = trend60(d); nm = d.nymin.to_numpy(); jahr = pd.to_datetime(d.t, unit="s").dt.year.to_numpy(); minst = 3 * (2 * tick * pv + fee / 2) / pv
    rows = []; rng = np.random.default_rng(11)
    for quelle, art in itertools.product(quellen, ("Woche", "Tag")):
        S = signale(d, levels(d, art, quelle), tick); print(f"  {name} {quelle} {art}: {len(S)} Signale", flush=True)
        if not S: continue
        X = pd.DataFrame(S, columns=["strat", "lvl", "j", "dr", "stop", "z"]); X = X[X.stop >= minst]
        muenz = np.where(rng.random(len(X)) < 0.5, 1, -1)
        for (st, lv), G in X.groupby(["strat", "lvl"]):
            zn = sorted(set(k for z in G.z for k in z))
            for zname, filt, fen, zuf in itertools.product(zn, ("-", "mit Trend", "gegen Trend"), ("RTH", "ganzer Tag"), (False, True)):
                g = G[G.z.map(lambda z: zname in z)]
                dr = g.dr.to_numpy() * (muenz[X.index.get_indexer(g.index)] if zuf else 1); j = g.j.to_numpy(np.int64)
                ok = np.ones(len(g), bool)
                if fen == "RTH": e = nm[np.minimum(j + 1, len(nm) - 1)]; ok &= (e >= 570) & (e < 945)
                if filt != "-": ok &= (tr[j] * dr > 0) if filt == "mit Trend" else (tr[j] * dr < 0)
                if ok.sum() < 20: continue
                zd = np.array([z[zname] for z in g.z])[ok]; sd = g.stop.to_numpy()[ok]
                o_ = np.argsort(j[ok], kind="stable")
                out = sim2(*arr, j[ok][o_], dr[ok][o_].astype(np.int64), sd[o_], zd[o_], 0.0, tick, pv, fee)
                m = ~np.isnan(out[:, 0]); R = out[m, 0]; usd = R * sd[o_][m] * pv; y = jahr[j[ok][o_][m]]
                rows.append(dict(markt=name, profil=quelle, periode=art, strat=st, level=lv, ziel=zname, filter=filt, fenster=fen, zufall=zuf,
                                 n_a=int((y < split).sum()), pf_a=markt.pf(usd[y < split]), usd_a=usd[y < split].sum(),
                                 n_b=int((y >= split).sum()), pf_b=markt.pf(usd[y >= split]), usd_b=usd[y >= split].sum(),
                                 n_25=int((y >= 2025).sum()), pf_25=markt.pf(usd[y >= 2025])))
    return rows

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); rows = []
    rows += lauf("MBT", mbt_bars(), 5.0, 0.1, 4.0, ("TICK", "HL"), 2026)
    for m, fee in (("MNQ", 2.48), ("MGC", 2.48), ("ES", 2.48), ("BTC", 4.0)):
        tick, pv = markt.SPEC[m]; rows += lauf(m if m != "BTC" else "BTC-Binance", markt.lade(m), tick, pv, fee, ("HL",), 2024)
    A = pd.DataFrame(rows); A.to_pickle("nacht/r146.pkl")
    A["min_pf"] = A[["pf_a", "pf_b"]].min(axis=1); E = A[(A.n_a >= 30) & (A.n_b >= 20)]
    print("\n== Gesamt: Anteil Kombis mit PF>1 in Lern- UND Pruefzeit (echt vs. Muenzwurf)")
    for mk, G in E.groupby("markt"):
        r, z = G[~G.zufall], G[G.zufall]
        print(f"{mk:12s} echt {len(r):4d} Kombis: beide>1 {((r.pf_a > 1) & (r.pf_b > 1)).mean():.0%} | Muenzwurf {len(z):4d}: {((z.pf_a > 1) & (z.pf_b > 1)).mean():.0%}")
    print("\n== Nutzer-Strategie (Wochenprofil, SweepMSS, Ziel Gegenseite, ohne Filter):")
    print(A[(~A.zufall) & (A.periode == "Woche") & (A.strat == "SweepMSS") & (A.ziel == "Gegenseite") & (A["filter"] == "-")]
          .drop(columns=["zufall", "min_pf"]).round(2).to_string(index=False))
    print("\n== Familien (Strategie x Periode) je Markt: Anteil beide>1 echt vs. Muenzwurf")
    F = E.groupby(["markt", "periode", "strat", "zufall"]).apply(lambda g: ((g.pf_a > 1) & (g.pf_b > 1)).mean()).unstack("zufall")
    F.columns = ["echt", "muenz"]; F["vorsprung"] = F.echt - F.muenz; print(F.sort_values("vorsprung", ascending=False).round(2).to_string())
    print("\n== Top 30 stabil (schlechterer PF aus Lern-/Pruefzeit), nur echt:")
    print(E[~E.zufall].sort_values("min_pf", ascending=False).head(30).drop(columns=["zufall"]).round(2).to_string(index=False))
    print("\n== Muenzwurf-Top 5 zum Vergleich (so hoch kommt reiner Zufall):")
    print(E[E.zufall].sort_values("min_pf", ascending=False).head(5).drop(columns=["zufall"]).round(2).to_string(index=False))
    print("\n== MBT: TICK-Profil vs. HL-Profil (gleiche Regeln), Median PF 2026:")
    M = A[(A.markt == "MBT") & (~A.zufall)]; print(M.groupby(["profil", "periode", "strat"]).pf_b.median().unstack("profil").round(2).to_string())
