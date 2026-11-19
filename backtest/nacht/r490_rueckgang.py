# Runde 490: Rueckgang begrenzen fuer das ehrliche Portfolio (r489: Auswahl nur Lernteil). Regeln ohne Blick in den Test ausgewaehlt?
# -> Wir pruefen einfache, vorab sinnvolle Regeln (nicht optimiert) und zeigen Lernteil UND Testteil:
#   (a) max. gleichzeitige Positionen 1/2/3, (b) Tagesstopp nach -2R / -3R, (c) Wochenstopp nach -4R, (d) nur Gold-Kern (FVG/MSS Asien, AsienRange NY).
import numpy as np, pandas as pd
T = pd.read_csv("nacht/r489_trades.csv"); T["zeit"] = pd.to_datetime(T.t_ein, unit="s")
T["tag"] = (T.zeit.dt.tz_localize("UTC").dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
TEST_AB = pd.Timestamp("2026-07-28"); pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
# Haltedauer unbekannt in CSV -> Naeherung: Positionen gelten 2 h offen (15-Min-Strategien, Median-Haltedauer unbekannt) fuer die Gleichzeitigkeits-Regel
def regeln(D, max_pos=99, tag_stop=None, woche_stop=None, kern=False):
    if kern: D = D[D.strategie.str.contains("FVG-Ruecklauf Asien|MSS Asien|AsienRange NY")]
    out = []; offen = []; tag_r = {}; woche_r = {}
    for r in D.itertuples():
        offen = [x for x in offen if x > r.zeit]
        w = r.zeit.isocalendar()[:2]
        if len(offen) >= max_pos: continue
        if tag_stop is not None and tag_r.get(r.tag, 0) <= -tag_stop: continue
        if woche_stop is not None and woche_r.get(w, 0) <= -woche_stop: continue
        out.append(r.R); offen.append(r.zeit + pd.Timedelta(hours=2)); tag_r[r.tag] = tag_r.get(r.tag, 0) + r.R; woche_r[w] = woche_r.get(w, 0) + r.R
    r = np.array(out); eq = np.cumsum(r) if len(r) else np.array([0])
    return len(r), pf(r) if len(r) else np.nan, r.sum() if len(r) else 0, (np.maximum.accumulate(eq) - eq).max()
zeilen = []
for name, kw in (("alles", {}), ("max 1 Position", dict(max_pos=1)), ("max 2 Positionen", dict(max_pos=2)), ("Tagesstopp -2R", dict(tag_stop=2)),
                 ("Tagesstopp -3R", dict(tag_stop=3)), ("Wochenstopp -4R", dict(woche_stop=4)), ("max 2 + Tag -2R + Woche -4R", dict(max_pos=2, tag_stop=2, woche_stop=4)),
                 ("nur Gold-Kern", dict(kern=True)), ("Gold-Kern + max 1", dict(kern=True, max_pos=1))):
    for teil, D in (("Lernteil", T[T.zeit < TEST_AB]), ("Testteil", T[T.zeit >= TEST_AB])):
        n, p, s, dd = regeln(D, **kw); zeilen.append({"Regel": name, "Teil": teil, "Trades": n, "PF": round(p, 2), "R": round(s, 1), "max_Rueckgang_R": round(dd, 1)})
print(pd.DataFrame(zeilen).pivot_table(index="Regel", columns="Teil", values=["Trades", "PF", "R", "max_Rueckgang_R"], sort=False).to_string())
