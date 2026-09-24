# Runde 1: Zeit-/Kalender-Effekte, reine Haltedauer-Trades mit Kosten (2 Ticks + Gebuehr), 4 Maerkte
import sys; sys.path.insert(0, "."); import numpy as np, pandas as pd, markt, pickle
GR = pd.Timestamp("2024-01-01")
NT = pd.read_pickle("news_tage.pkl"); FOMC = NT["FOMC"]
def px_at(d, minute):
    x = d[d.nymin == minute]; return x.groupby("tag").c.last()
def stat(r, name, m, rows):
    r = r.dropna(); 
    if len(r) < 30: return
    idx = pd.to_datetime(r.index, unit="D") if not isinstance(r.index, pd.DatetimeIndex) else r.index
    g, v = r[r > 0].sum(), -r[r < 0].sum()
    rows.append(dict(markt=m, test=name, n=len(r), wr=(r > 0).mean(), pf=g / v if v else np.inf, usd_mittel=r.mean(),
                     t=r.mean() / r.std() * np.sqrt(len(r)), IS=r[idx < GR].mean(), OOS=r[idx >= GR].mean()))
rows = []
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; kost = 2 * tick * pv + 1.24
    d = markt.lade(m)
    same = lambda a, b: a  # Kontraktwechsel ignoriert (je Tag gleicher Kontrakt pruefen)
    sym = d.groupby("tag").sym.nunique(); gut = sym[sym == 1].index
    P = {mm: px_at(d, mm).reindex(gut) for mm in (0, 2*60, 8*60+19, 8*60+49, 9*60+29, 9*60+59, 12*60+59, 13*60+29, 13*60+54, 15*60+29, 15*60+59, 16*60+9, 18*60)}
    o18 = d[d.nymin == 18*60].groupby("tag").o.first().reindex(gut)
    # 1 Intraday-Momentum: erste 30 min bestimmen Richtung der letzten 30 min
    for (a, b, c_, e_, nm) in ((8*60+19, 8*60+49, 12*60+59, 13*60+29, "COMEX 08:20-08:50 -> 13:00-13:30"),
                                (9*60+29, 9*60+59, 15*60+29, 15*60+59, "NYSE 09:30-10:00 -> 15:30-16:00"),
                                (8*60+19, 8*60+49, 15*60+29, 16*60+9, "08:20-08:50 -> 15:30-16:10")):
        s = np.sign(P[b] - P[a]); r = s * (P[e_] - P[c_]) * pv - kost; stat(r, "Momentum " + nm, m, rows)
    # Gao-Variante: Uebernacht + erste 30 min
    s = np.sign(P[9*60+59] - o18); r = s * (P[15*60+59] - P[15*60+29]) * pv - kost; stat(r, "Momentum 18:00-10:00 -> 15:30-16:00", m, rows)
    # 2 Nacht vs Tag (Long)
    stat((P[8*60+19] - o18) * pv - kost, "Long Nacht 18:00-08:20", m, rows)
    stat((P[16*60+9] - P[8*60+19]) * pv - kost, "Long Tag 08:20-16:10", m, rows)
    stat((P[2*60] - o18) * pv - kost, "Long Asien 18:00-02:00", m, rows)
    stat((P[8*60+19] - P[2*60]) * pv - kost, "Long London 02:00-08:20", m, rows)
    # 3 Monatswechsel: Tage relativ zum Monatsende (Handelstage), Long ganzer Handelstag 18:00->16:10
    tagret = (P[16*60+9] - o18) * pv - kost
    dt = pd.to_datetime(tagret.index, unit="D")
    ser = pd.Series(tagret.values, index=dt).sort_index()
    mon = ser.index.to_period("M"); pos = ser.groupby(mon).cumcount(); rueck = ser.groupby(mon).cumcount(ascending=False)
    stat(ser[(rueck == 0) | (pos <= 2)], "Monatswechsel Long (letzter + erste 3 Tage)", m, rows)
    stat(ser[(rueck > 0) & (pos > 2)], "Rest des Monats Long", m, rows)
    for wd, nmw in enumerate(["Mo", "Di", "Mi", "Do", "Fr"]):
        stat(ser[ser.index.dayofweek == wd], f"Wochentag {nmw} Long", m, rows)
    # 5 Pre-FOMC: Long 16:10 Vortag -> 13:55 FOMC-Tag
    tags = np.array(sorted(gut)); fo = [t for t in FOMC if t in set(tags)]
    r = []
    for t in fo:
        i = np.searchsorted(tags, t)
        if i == 0: continue
        v = tags[i - 1]
        if v in P[16*60+9].index and t in P[13*60+54].index:
            r.append(((P[13*60+54][t] - P[16*60+9][v]) * pv - kost, t))
    if r: stat(pd.Series([x[0] for x in r], index=pd.to_datetime([x[1] for x in r], unit="D")), "Pre-FOMC Long", m, rows)
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r1.pkl")
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print(e.round(2).to_string(index=False))
