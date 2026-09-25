# Runde 71: Podcast Massi Safi (Platz 2 Futures-WM) - "Little Rizzy" + Bollinger "Realitaet" + Tageszeit-Saisonalitaet.
#  Little Rizzy (Abwaertstrend): zwei fallende Pivot-Hochs H1 > H2 bilden die Trendlinie; tiefstes Tief L zwischen H1 und H2;
#  D = Trendlinie ueber L minus L; Ziel = L - D. Einstieg: erste Kerze nach H2, die unter der Bollinger-Mitte (20, 2) schliesst (noch ueber L);
#  Stop ueber H2 (Trendlinienbruch). Nur wenn Ziel >= Stop-Abstand. Aufwaerts gespiegelt. Zeitrahmen 5m / 15m / 60m.
#  Filter: Muster oben/unten im Band (H2 ueber der Mitte bei Short), keine NY-Eroeffnung 09:30-10:30, Trend.
#  Saisonalitaet: NY-Sitzung vs. Nacht je Markt; "Long ab 18:00 bis 09:25" (erlaubt, da flat zwischen 16:10 und 18:00).
import sys, itertools, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, lib
from trend5 import trend_minute
rows = []; SPEICHER = {}
def speichern(m, name, tr):
    R = tr.R.to_numpy(); y = pd.to_datetime(tr.t_aus, unit="s").dt.year.to_numpy(); jp = [scalp.pf(R[y == j]) for j in (2022, 2023, 2024, 2025)]
    rows.append(dict(m=m, strategie=name, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_min_jahr=np.nanmin(jp)))
    SPEICHER[(m, name)] = tr[["t_ein", "t_aus", "R", "stop"]].reset_index(drop=True)
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); minst = 3 * (2 * tick * pv + 1.24) / pv
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tt1 = trend_minute(m)
    # ---------- Saisonalitaet: Rendite je Sitzung (in Tages-ATR), Anteil positiver Tage
    nm = d.nymin
    def ret(von, bis):
        a = d[nm == von].drop_duplicates("tag").set_index("tag").o; b = d[nm == bis - 1].drop_duplicates("tag").set_index("tag").c
        return (b - a).dropna()
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); A = (tg.H - tg.L).rolling(14).mean().shift()
    for sn, (v, b) in {"Nacht 18:00-09:30": (1080, 570), "NY 09:30-16:00": (570, 960), "Asien 18:00-02:00": (1080, 120), "London 02:00-08:00": (120, 480)}.items():
        if v > b:   # ueber Mitternacht: Eroeffnung 18:00 gehoert zum selben Handelstag (tag beginnt 18:00)
            r_ = ret(v, b) if False else (d[nm == b - 1].drop_duplicates("tag").set_index("tag").c - d[nm == v].drop_duplicates("tag").set_index("tag").o).dropna()
        else: r_ = ret(v, b)
        rr = (r_ / A.reindex(r_.index)).dropna()
        print(f"{m} {sn:20s} Tage {len(rr)} | Ø {rr.mean():+.3f} ATR | positiv {(rr > 0).mean():.0%}", flush=True)
    # Long / Short ueber Nacht (18:05 rein, 09:25 raus), Stop 0,5 Tages-ATR
    x = d[nm == 1085].drop_duplicates("tag"); At = x.tag.map(A).to_numpy(); ok = np.isfinite(At)
    for rich in (1, -1):
        for tn, tmin in (("-", -9), ("Trend >= 2", 2)):
            tv = rich * tt1.reindex(x.t.to_numpy() + 60).fillna(0).to_numpy()
            mk = ok & (tv >= tmin) & (0.5 * np.nan_to_num(At) >= minst)
            a = pd.DataFrame({"t": x.t.to_numpy()[mk] + 60, "dir": rich, "typ": 0, "px": 0.0, "stop": 0.5 * At[mk], "ziel": 0.0, "bis": 0})
            tr = lib.backtest(SA, a, flat=565, tick=tick, pv=pv, fee=1.24)
            if len(tr) >= 50: speichern(m, f"Nacht {'Long' if rich == 1 else 'Short'} 18:05-09:25 | {tn}", tr)
    # ---------- Little Rizzy
    for tfm in (5, 15, 60):
        k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), nymin=("nymin", "first")).reset_index(drop=True)
        h, l, c = k.h.to_numpy(), k.l.to_numpy(), k.c.to_numpy(); n = len(c); tz = k.t.to_numpy() + 60 * tfm; knm = k.nymin.to_numpy()
        mid = pd.Series(c).rolling(20).mean().to_numpy(); sd = pd.Series(c).rolling(20).std().to_numpy(); up = mid + 2 * sd; lo = mid - 2 * sd
        tv = tt1.reindex(tz).fillna(0).to_numpy()
        P = 2
        ph = [i for i in range(P, n - P) if h[i] == h[i - P:i + P + 1].max()]
        pl = [i for i in range(P, n - P) if l[i] == l[i - P:i + P + 1].min()]
        E = []
        for pivs, dr in ((ph, -1), (pl, 1)):
            for a_, b_ in zip(pivs[:-1], pivs[1:]):
                if b_ - a_ < 3 or b_ - a_ > 40: continue
                if dr == -1 and not h[b_] < h[a_]: continue
                if dr == 1 and not l[b_] > l[a_]: continue
                seg = np.arange(a_ + 1, b_)
                if dr == -1:
                    kx = seg[np.argmin(l[seg])]; ext = l[kx]; tl = h[a_] + (h[b_] - h[a_]) * (kx - a_) / (b_ - a_); D = tl - ext
                else:
                    kx = seg[np.argmax(h[seg])]; ext = h[kx]; tl = l[a_] + (l[b_] - l[a_]) * (kx - a_) / (b_ - a_); D = ext - tl
                if D <= 0: continue
                ziel = ext - D if dr == -1 else ext + D
                for j in range(b_ + P, min(b_ + P + 20, n)):     # Pivot erst P Kerzen spaeter bekannt
                    if (dr == -1 and (h[j] > h[b_] or c[j] < ext)) or (dr == 1 and (l[j] < l[b_] or c[j] > ext)): break
                    if (dr == -1 and c[j] < mid[j]) or (dr == 1 and c[j] > mid[j]):
                        st = (h[b_] - c[j] if dr == -1 else c[j] - l[b_]) + 2 * tick; zd = abs(c[j] - ziel)
                        bandlage = (h[b_] > mid[b_]) if dr == -1 else (l[b_] < mid[b_])
                        E.append((tz[j], dr, st, zd, bandlage, knm[j], tv[j])); break
        if not E: continue
        E = pd.DataFrame(E, columns=["t", "dir", "stop", "zd", "band", "nm", "tv"]).sort_values("t")
        E = E[(E.zd >= E.stop) & (E.stop >= minst)]
        for bf, nyf, (tn, tmin), zart in itertools.product((False, True), (False, True), (("-", -9), ("T>=2", 2)), ("Rizzy-Ziel", "Rizzy-Ziel max 3R")):
            x = E.copy()
            if bf: x = x[x.band]
            if nyf: x = x[~((x.nm >= 570) & (x.nm < 630))]
            x = x[x.dir * x.tv >= tmin]
            if len(x) < 40: continue
            zi = x.zd.to_numpy() if zart == "Rizzy-Ziel" else np.minimum(x.zd.to_numpy(), 3 * x.stop.to_numpy())
            a = pd.DataFrame({"t": x.t.to_numpy().astype(np.int64), "dir": x.dir.to_numpy().astype(np.int64), "typ": 0, "px": 0.0, "stop": x.stop.to_numpy(), "ziel": zi, "bis": 0})
            tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
            if len(tr) >= 40: speichern(m, f"Little Rizzy {tfm}m | Band {'oben/unten' if bf else 'egal'} | {'ohne NY-Eroeffnung' if nyf else 'alle Zeiten'} | {tn} | {zart}", tr)
        print(m, tfm, "m Rizzy-Signale", len(E), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r71.pkl"); pickle.dump(SPEICHER, open("nacht/r71_tr.pkl", "wb"))
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 100); pd.set_option("display.max_rows", 300); F = lambda v: f"{v:.2f}"
print(e.sort_values("pf", ascending=False).to_string(index=False, float_format=F))
