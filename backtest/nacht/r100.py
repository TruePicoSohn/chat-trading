# Runde 100: weitere Kalender-Effekte aus der Literatur, MES/MNQ (Kontrolle MGC/MCL), Long/Short in der Hauptsitzung 09:30 -> 15:59,
# Stop 0,5 x Tagesspanne-Schnitt (nur Vortage), Kosten 1,24 $ + 1 Tick je Seite. Zeitraeume 2021-23 | 01/24-06/25 | 07/25-09/26.
#  1) Vor-Feiertag: Tag vor US-Boersenfeiertag (NYSE) -> Long.
#  2) Uebernacht-Umkehr ("Tug of War", Lou/Polk/Skouras 2019): Richtung 16:00 Vortag -> 09:30 umkehren (fade) bzw. folgen.
#  3) Optionsverfall: OPEX-Woche (Woche mit 3. Freitag) Long; Woche danach Long (Kontrolle erwartet schwach).
#  Kontrolle: gleiche Regel an allen anderen Tagen.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from pandas.tseries.holiday import USFederalHolidayCalendar, GoodFriday
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01")); rows = []
fe = USFederalHolidayCalendar().holidays("2021-01-01", "2026-12-31"); fe = fe.union(pd.DatetimeIndex(GoodFriday.dates("2021-01-01", "2026-12-31")))
fe = fe[~fe.month_name().isin(["October", "November"]) | (fe.day > 20)]     # Columbus/Veterans: Boerse offen -> nur NYSE-Feiertage behalten (Thanksgiving bleibt)
def bericht(name, m, g):
    if len(g) < 20: return
    R = g.R.to_numpy(); t = g.t.to_numpy(); P = [(t < T24), (t >= T24) & (t < T257), (t >= T257)]
    pf = [scalp.pf(R[p]) if p.sum() >= 5 else np.nan for p in P]
    rows.append(dict(m=m, strategie=name, n=len(R), wr=(R > 0).mean(), pf=scalp.pf(R), pf_21_23=pf[0], pf_24_H125=pf[1], pf_test=pf[2], usd_je_trade=g.usd.mean()))
for m in ("ES", "MNQ", "MGC", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); nm = d.nymin.to_numpy()
    s0, s1 = {"ES": (570, 960), "MNQ": (570, 960), "MGC": (500, 810), "MCL": (540, 870)}[m]
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = (tg.H - tg.L).rolling(14).mean().shift()
    kal = (pd.to_datetime(d.groupby("tag").t.first(), unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None)
    x = d[(nm >= s0) & (nm < s1)]; g = x.groupby("tag"); O = g.o.first(); C = g.c.last(); T0 = g.t.first()
    ov = O / d[nm == 959].drop_duplicates("tag").set_index("tag").c.shift().reindex(O.index) - 1        # Uebernacht-Rendite 16:00 -> Sitzungsbeginn
    H = {tg_: gg for tg_, gg in x.groupby("tag")}
    def trade(tg_, dr):
        gg = H[tg_]; sd = 0.5 * rng.get(tg_, np.nan)
        if not np.isfinite(sd) or sd <= 0: return None
        o = gg.o.to_numpy(); h = gg.h.to_numpy(); l = gg.l.to_numpy(); c = gg.c.to_numpy(); ein = o[0] + dr * tick; stop = ein - dr * sd
        hit = np.flatnonzero(l <= stop) if dr == 1 else np.flatnonzero(h >= stop)
        aus = ((min(o[hit[0]], stop) - tick) if dr == 1 else (max(o[hit[0]], stop) + tick)) if len(hit) else c[-1] - dr * tick
        usd = dr * (aus - ein) * pv - 1.24; return (T0[tg_], usd / (sd * pv), usd)
    def lauf(name, tage_dr):
        r = [trade(tg_, dr) for tg_, dr in tage_dr if tg_ in H]; r = [q for q in r if q is not None]
        if r: bericht(name, m, pd.DataFrame(r, columns=["t", "R", "usd"]))
    k = kal.reindex(O.index); nxt = k.shift(-1)
    kk = k.dropna().sort_values(); vor_fe = []
    for f in fe:                                   # letzter Handelstag VOR dem Feiertag (CME hat an Feiertagen verkuerzte Sitzungen)
        vorher = kk[kk < f]
        if len(vorher) and (f - vorher.iloc[-1]).days <= 4: vor_fe.append(vorher.index[-1])
    feiertag_tags = set(kk[kk.isin(fe)].index)
    rest = [tg_ for tg_ in O.index if tg_ not in set(vor_fe) and tg_ not in feiertag_tags]
    lauf("Vor-Feiertag Long", [(t_, 1) for t_ in vor_fe]); lauf("KONTROLLE uebrige Tage Long", [(t_, 1) for t_ in rest])
    for art, f in (("faden", -1), ("folgen", 1)):
        for schw in (0.0, 0.003):
            tl = [(t_, int(f * np.sign(ov[t_]))) for t_ in O.index if np.isfinite(ov.get(t_, np.nan)) and abs(ov[t_]) > schw]
            lauf(f"Uebernacht-Bewegung {art} (|Nacht| > {schw:.1%})", tl)
    third_fri = lambda dt_: dt_ + pd.Timedelta(days=(4 - dt_.weekday()) % 7 + 14)
    wk = pd.Series({tg_: k[tg_] for tg_ in O.index if pd.notna(k[tg_])})
    opex = wk.apply(lambda dt_: third_fri(dt_.replace(day=1)))
    in_opex = [t_ for t_, dt_ in wk.items() if 0 <= (opex[t_] - dt_).days <= 4]
    nach_opex = [t_ for t_, dt_ in wk.items() if 3 <= (dt_ - opex[t_]).days <= 7]
    andere = [t_ for t_ in wk.index if t_ not in set(in_opex) | set(nach_opex)]
    lauf("OPEX-Woche Long", [(t_, 1) for t_ in in_opex]); lauf("Woche nach OPEX Long", [(t_, 1) for t_ in nach_opex]); lauf("KONTROLLE andere Wochen Long", [(t_, 1) for t_ in andere])
    print(m, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r100.pkl"); pd.set_option("display.width", 250)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
