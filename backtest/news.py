# News-Tage: 08:30/10:00-Datenveroeffentlichungen (aus Volumensprung erkannt) + FOMC 14:00 (Fed-Kalender)
# Frage: bestimmt die Reaktion auf die News den Trend des restlichen Tages?
import sys, re; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools, lib, scalp
exec(open("levelscalp.py").read().split("SESS =")[0])
# ---- FOMC-Termine (zweiter Tag = Entscheidung 14:00 NY)
s = open("../fomc.htm").read(); parts = re.split(r'>(\d{4}) FOMC Meetings<', s); fomc = []
MON = {m[:3]: i+1 for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}
for i in range(1, len(parts), 2):
    for m, dd in re.findall(r'fomc-meeting__month[^>]*><strong>([A-Za-z/]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', parts[i+1], re.S):
        if "(" in dd or "notation" in dd.lower(): continue
        tag2 = re.findall(r"\d+", dd)[-1]; mo = m.split("/")[-1] if "-" in dd and "/" in m else m.split("/")[0]
        if "/" in m: mo = m.split("/")[1]
        fomc.append(pd.Timestamp(int(parts[i]), MON[mo[:3]], int(tag2)))
fomc = sorted(set(fomc)); print("FOMC-Termine:", len(fomc), fomc[:3], fomc[-3:])
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["datum"] = ny.dt.tz_localize(None).dt.normalize()
# ---- Datenveroeffentlichungen aus Volumen: Kerze um HH:MM vs. Median der 5 Minuten davor
def news_tage(hhmm, faktor=4):
    x = d[(d.nymin >= hhmm - 5) & (d.nymin <= hhmm)]
    g = x.groupby("tag")
    vor = g.apply(lambda z: z.loc[z.nymin < hhmm, "v"].median()); jetzt = g.apply(lambda z: z.loc[z.nymin == hhmm, "v"].sum())
    return set((jetzt / vor.clip(lower=1))[lambda s_: s_ > faktor].index)
N830 = news_tage(8*60+30); N1000 = news_tage(10*60)
tag_datum = d.groupby("tag").datum.last()
FOMC = set(tag_datum[tag_datum.isin(fomc)].index)
alle_tage = tag_datum.index
print("Tage:", len(alle_tage), "| 08:30-News:", len(N830), "| 10:00-News:", len(N1000), "| FOMC:", len(FOMC))
# ---- Reaktion und Rest des Tages
px = d.set_index(["tag", "nymin"]).c
def preis(tag, m):
    try: return px.loc[(tag, m)]
    except KeyError: return np.nan
def studie(tage, t0, dauer, ende=16*60+5):
    r = []
    for tg in tage:
        a = preis(tg, t0 - 1); b = preis(tg, t0 + dauer - 1); e = preis(tg, ende)
        if np.isnan(a) or np.isnan(b) or np.isnan(e): continue
        r.append((tg, np.sign(b - a), b - a, e - b))
    return pd.DataFrame(r, columns=["tag", "dir", "reakt", "rest"])
print("\nFolgt der Rest des Tages der News-Reaktion? (Punkte Gold, Rest = bis 16:05)")
for name, tage, t0 in (("08:30 News", N830, 8*60+30), ("08:30 KEINE News", set(alle_tage) - N830, 8*60+30),
                       ("10:00 News", N1000, 10*60), ("FOMC 14:00", FOMC, 14*60), ("14:00 kein FOMC", set(alle_tage) - FOMC, 14*60)):
    for dauer in (5, 15, 30):
        st = studie(tage, t0, dauer)
        if st.empty: continue
        folg = st.dir * st.rest; y = pd.to_datetime(st.tag, unit="D").dt.year
        print(f"{name:18s} Reaktion {dauer:2d}min: n={len(st):4d}  Trefferquote Richtung={np.mean(folg>0):.2f}  Folge-Punkte Mittel={folg.mean():+.2f}"
              f"  t={folg.mean()/folg.std()*np.sqrt(len(folg)):+.2f}  bis23={folg[y<2024].mean():+.2f} ab24={folg[y>=2024].mean():+.2f}")
pd.to_pickle(dict(N830=N830, N1000=N1000, FOMC=FOMC), "news_tage.pkl")

# ---- Als Trade: Einstieg nach der Reaktion in deren Richtung, Stop = Gegenseite der Reaktionsspanne, Ziel kR oder Tagesschluss
print("\nNews-Trade (Einstieg nach Reaktion, optional nur mit Trend):")
def news_trade(tage, t0, dauer, k, trendab):
    x = d[d.tag.isin(tage) & (d.nymin >= t0) & (d.nymin < t0 + dauer)]
    g = x.groupby("tag").agg(H=("h", "max"), L=("l", "min"), c=("c", "last"), tc=("t_close", "last"), tr=("trend", "last"))
    a0 = d[d.tag.isin(tage) & (d.nymin == t0 - 1)].set_index("tag").c
    g = g.join(a0.rename("a"), how="inner")
    dr = np.sign(g.c - g.a).astype(int); g = g[dr != 0]; dr = dr[dr != 0]
    if trendab: keep = dr * g.tr >= trendab; g = g[keep]; dr = dr[keep]
    stop = np.where(dr == 1, g.c - g.L, g.H - g.c) + 2 * tick
    a = scalp.min_stop(scalp.auftr(g.tc, dr, stop, k * stop if k else np.zeros(len(g))), tick, pv, 3)
    return lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
for (name, tage, t0), dauer, k, ta in itertools.product((("08:30", N830, 8*60+30), ("10:00", N1000, 10*60), ("FOMC", FOMC, 14*60)),
                                                        (5, 15), (0, 2), (0, 3)):
    tr = news_trade(tage, t0, dauer, k, ta)
    if len(tr) < 15: continue
    y = pd.to_datetime(tr.t, unit="s").dt.year
    print(f"{name:6s} {dauer:2d}min Ziel={'Tagesschluss' if k==0 else f'{k}R':12s} Trend>={ta}: n={len(tr):4d} wr={np.mean(tr.R>0):.2f} "
          f"PF={scalp.pf(tr.R):.2f} bis23={scalp.pf(tr.R[y<2024]):.2f} ab24={scalp.pf(tr.R[y>=2024]):.2f} Long/Short={int((tr.dir==1).sum())}/{int((tr.dir==-1).sum())}")
