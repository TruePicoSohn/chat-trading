# Runde 121: MNQ ORB 09:15-09:30 OHNE Retest, erster 5m-Schluss ueber Hoch / unter Tief (bis 'bis'), Market-Einstieg zur Eroeffnung der naechsten
# Minute (+1 Tick Schlupf), Stop 1 Tick hinter dem anderen Box-Ende, Ziel k x Risiko (0 = bis 16:10). Filter: Trend (bib) optional.
# Kontrolle: Muenzwurf-Richtung am selben Zeitpunkt mit gleichem Stop-Abstand.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib, markt, scalp
import functools
@functools.lru_cache(None)
def laden(m):
    d, S, ctx = bib.signale(m); R_, B_, r60, tt = bib.filter_minute(m, d, S, ctx); return d, tt
def tage(m, k=2.0, bis=900, btf=5, tmin=0, zuf=False, rng=None):
    d, tt = laden(m); tick, pv = markt.SPEC[m]; minst = 3 * (2 * tick * pv + 1.24) / pv
    t = d.t.to_numpy(); o = d.o.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); nm = d.nymin.to_numpy(); tag = d.tag.to_numpy()
    g = np.flatnonzero(np.r_[True, tag[1:] != tag[:-1], True]); rows = []; zt = lambda i: f"{nm[i] // 60:02d}:{nm[i] % 60:02d}"
    for a0, a1 in zip(g[:-1], g[1:]):
        n_ = nm[a0:a1]; rg = (n_ >= 555) & (n_ < 570)
        if rg.sum() < 14: continue
        H = h[a0:a1][rg].max(); L = l[a0:a1][rg].min(); nach = a0 + np.flatnonzero((n_ >= 570) & (n_ < 1020))
        if not len(nach): continue
        datum = pd.Timestamp(t[nach[0]], unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %a")
        r = dict(datum=datum, H=H, L=L, ein_zeit="", ergebnis="kein Bruch", R=np.nan)
        for i in nach:
            if nm[i] >= bis: break
            if nm[i] % btf == btf - 1 and (c[i] > H or c[i] < L):
                dr = 1 if c[i] > H else -1
                if tmin and dr * tt[i] < tmin: r["ergebnis"] = "Trendfilter"; break
                if i + 1 >= a1 or nm[i + 1] >= 970: break
                j0 = i + 1; fill = o[j0] + dr * tick; sl = (L - tick) if dr == 1 else (H + tick)
                if zuf: dr2 = rng.choice([-1, 1]); risk = abs(fill - sl); dr = dr2; sl = fill - dr * risk
                risk = abs(fill - sl)
                if risk < minst or (fill - sl) * dr <= 0: r["ergebnis"] = "Stop ungueltig"; break
                tp = fill + dr * k * risk if k else np.nan; res = None; j = j0
                while j < a1:
                    if nm[j] >= 970: res = ("16:10", c[j - 1]); break
                    if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): res = ("SL", sl - dr * tick); break
                    if k and ((dr == 1 and h[j] >= tp) or (dr == -1 and l[j] <= tp)): res = ("TP", tp); break
                    j += 1
                if res is None: res = ("Schluss", c[a1 - 1])
                r.update(richtung="Long" if dr == 1 else "Short", ein_zeit=zt(j0), ein=fill, sl=sl, tp=tp, ergebnis=res[0] + " " + zt(min(j, a1 - 1)), R=((res[1] - fill) * dr * pv - 2 * 1.24) / (risk * pv)); break
        rows.append(r)
    e = pd.DataFrame(rows); e["jahr"] = e.datum.str[:4]; return e
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for tmin in (0, 2, 3):
        for k in (1, 2, 3, 4, 0):
            z = []
            for m in ("MNQD", "MNQ"):
                e = tage(m, k, 900, 5, tmin); R = e.R.dropna().to_numpy()
                c_ = tage(m, k, 900, 5, tmin, zuf=True, rng=np.random.default_rng(1)); Rc = c_.R.dropna().to_numpy()
                z.append(f"{len(R):4d} Tr ({len(R) / len(e):.0%}) Treffer {np.mean(R > 0):.0%} PF {scalp.pf(R):.2f} (Muenze {scalp.pf(Rc):.2f}) Jahre>1 {np.mean([scalp.pf(gg.R.dropna().to_numpy()) > 1 for _, gg in e.groupby('jahr')]):.0%}")
                if m == "MNQ" and tmin == 0 and k == 2: print("   MNQ je Jahr:", " ".join(f"{y}:{scalp.pf(gg.R.dropna().to_numpy()):.2f}" for y, gg in e.groupby("jahr")))
            print(f"Trend>={tmin} Ziel {'1:' + str(k) if k else 'bis 16:10'} | 2016-21: {z[0]} | 2021-26: {z[1]}", flush=True)
