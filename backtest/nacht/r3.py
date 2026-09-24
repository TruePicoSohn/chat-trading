# Runde 3: Tiefenpruefung Montag-Effekt und Pre-FOMC (MNQ, ES, MGC): Jahre, Teilzeiten, Stop-Varianten
import sys; sys.path.insert(0, "."); import numpy as np, pandas as pd, markt
NT = pd.read_pickle("news_tage.pkl"); FOMC = set(NT["FOMC"])
pd.set_option("display.width", 220)
for m in ("MNQ", "ES", "MGC"):
    tick, pv = markt.SPEC[m]; kost = 2 * tick * pv + 1.24; d = markt.lade(m)
    sym = d.groupby("tag").sym.nunique(); gut = sym[sym == 1].index
    d = d[d.tag.isin(gut)]
    g = d.groupby("tag")
    def at(mm, col="c"): return d[d.nymin == mm].groupby("tag")[col].last()
    o18 = d[d.nymin == 18*60].groupby("tag").o.first()
    dow = pd.Series(pd.to_datetime(gut, unit="D").dayofweek, index=gut)   # Handelstag-Datum (tag = Datum des Tagesendes?)
    teile = {"So-Abend 18:00-02:00": (o18, at(2*60 - 1)), "02:00-09:30": (at(2*60 - 1), at(9*60 + 29)),
             "09:30-16:00": (at(9*60 + 29), at(15*60 + 59)), "ganz 18:00-16:00": (o18, at(15*60 + 59))}
    print(f"\n==== {m}  (Kosten {kost:.2f} $ je Trade)")
    for nm, (a, b) in teile.items():
        r = ((b - a) * pv - kost).dropna()
        for wd in (0,):
            x = r[dow.reindex(r.index) == wd]; y = pd.to_datetime(x.index, unit="D").year
            print(f"Montag {nm:22s} n={len(x)} WR={(x>0).mean():.2f} Mittel={x.mean():7.1f} t={x.mean()/x.std()*np.sqrt(len(x)):5.2f} | "
                  + " ".join(f"{j}:{x[y==j].mean():6.1f}" for j in range(2021, 2027)))
    # Montag ganz, mit Stop: groesster Rueckgang unter Einstieg
    lo = d.groupby("tag").apply(lambda z: z.loc[z.nymin < 16*60, "l"].min()); ein = o18
    mo = [t for t in gut if dow[t] == 0 and t in ein.index]
    for sp in (0.005, 0.01, 0.02):
        r = []
        for t in mo:
            e = ein[t]; s = e * (1 - sp)
            if lo.get(t, e) <= s: r.append((s - e) * pv - kost - tick * pv)
            else: r.append((at(15*60+59).get(t, e) - e) * pv - kost)
        r = pd.Series(r); print(f"Montag ganz mit Stop {sp*100:.1f}%: WR={(r>0).mean():.2f} PF={r[r>0].sum()/-r[r<0].sum():.2f} Mittel={r.mean():.1f}")
    # Pre-FOMC: verschiedene Fenster
    tags = np.array(sorted(gut)); fo = [t for t in tags if t in FOMC]
    c = d.set_index(["tag", "nymin"]).c
    for nm, (tv, mv, tf, mf) in {"Vortag 16:00 -> 13:55": (1, 15*60+59, 0, 13*60+54), "18:00 -> 13:55": (0, None, 0, 13*60+54),
                                 "09:30 -> 13:55": (0, 9*60+29, 0, 13*60+54), "Vortag 09:30 -> 13:55": (1, 9*60+29, 0, 13*60+54)}.items():
        r = []
        for t in fo:
            i = np.searchsorted(tags, t); v = tags[i - tv] if tv else t
            try:
                a = o18[t] if mv is None else c.loc[(v, mv)]; b = c.loc[(t, mf)]
            except KeyError: continue
            r.append(((b - a) * pv - kost, t))
        x = pd.Series([q[0] for q in r], index=[q[1] for q in r]); y = pd.to_datetime(x.index, unit="D").year
        print(f"Pre-FOMC {nm:24s} n={len(x)} WR={(x>0).mean():.2f} Mittel={x.mean():7.1f} t={x.mean()/x.std()*np.sqrt(len(x)):5.2f} | "
              + " ".join(f"{j}:{x[y==j].mean():6.1f}" for j in range(2021, 2027)))
