# Runde 79: Feiertags- und News-Filter (Video "Set Files") auf das 22er-Paket (17 + 5 strenge aus r78).
#  Feiertag: US-Feiertage (NYSE-Kalender naeherungsweise) +/- 1 Handelstag und 24.12.-02.01. -> kein Einstieg
#  NFP: erster Freitag im Monat keine NY-Einstiege (ab 08:00)
#  News-Spitze (live umsetzbar): 1m-Spanne 08:30-08:34 bzw. 14:00-14:04 > 3x Durchschnitt der 1m-Spannen 06:00-08:30 -> danach an dem Tag keine neuen Einstiege
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt
from pandas.tseries.holiday import USFederalHolidayCalendar, GoodFriday, AbstractHolidayCalendar, Holiday
with contextlib.redirect_stdout(io.StringIO()):
    ECHT = gierig(lade_kand("nacht/r75_*_day_tr.pkl") + lade_kand("nacht/r77_*_day_tr.pkl"), "echt")
TR = pd.concat([blocke(v).assign(m=m_) for m_, v in ECHT.items()]).reset_index(drop=True)
ny = pd.to_datetime(TR.t_ein, unit="s", utc=True).dt.tz_convert("America/New_York"); nym = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
tagd = (ny.dt.tz_localize(None) + pd.Timedelta(hours=6)).dt.normalize()          # Handelstag (beginnt 18:00)
fe = USFederalHolidayCalendar().holidays("2021-01-01", "2026-12-31"); fe = fe.union(pd.DatetimeIndex([GoodFriday.dates("2021-01-01", "2026-12-31")]).ravel() if False else fe)
gf = pd.DatetimeIndex(GoodFriday.dates("2021-01-01", "2026-12-31")); fe = fe.union(gf)
bd = pd.offsets.BDay(1); nahe = fe.union(fe - bd).union(fe + bd)
feiertag = tagd.isin(nahe) | ((tagd.dt.month == 12) & (tagd.dt.day >= 24)) | ((tagd.dt.month == 1) & (tagd.dt.day <= 2))
nfp = (tagd.dt.dayofweek == 4) & (tagd.dt.day <= 7) & (nym >= 480) & (nym < 1080)
# News-Spitzen je Markt und Tag
spitze = np.zeros(len(TR), bool)
for m_ in TR.m.unique():
    d = markt.lade(m_); nm = d.nymin; rng = d.h - d.l
    basis = d[(nm >= 360) & (nm < 510)].groupby("tag").apply(lambda g: (g.h - g.l).mean())
    for t0 in (510, 840):
        sp = d[(nm >= t0) & (nm < t0 + 5)].groupby("tag").apply(lambda g: (g.h - g.l).max())
        hit = (sp > 3 * basis.reindex(sp.index)).fillna(False)
        tg_ids = pd.Series(d.tag.to_numpy(), index=d.t.to_numpy())
        mk = (TR.m == m_).to_numpy()
        tid = tg_ids.reindex(TR.t_ein.to_numpy()[mk], method="ffill").to_numpy()
        spitze[mk] |= (pd.Series(tid).map(hit).fillna(False).to_numpy().astype(bool) & (nym[mk] >= t0 + 5) & (nym[mk] < 1080))
print(f"Trades gesamt {len(TR)} | Feiertag {feiertag.mean():.1%} | NFP {nfp.mean():.1%} | News-Spitze {spitze.mean():.1%}")
def kz(mask):
    R = TR.R.to_numpy()[mask]; return f"n {mask.sum():5d} | PF {scalp.pf(R):.2f} | Ø R {R.mean():+.3f}"
print("Trades AN Feiertagen      :", kz(feiertag.to_numpy())); print("Trades AN NFP-Freitagen    :", kz(nfp.to_numpy()))
print("Trades NACH News-Spitze   :", kz(spitze)); print("alle anderen              :", kz(~(feiertag.to_numpy() | nfp.to_numpy() | spitze)))
V = {"22 Bots ohne Filter": np.ones(len(TR), bool), "+ Feiertags-Filter": ~feiertag.to_numpy(), "+ NFP-Filter": ~nfp.to_numpy(), "+ News-Spitzen-Filter": ~spitze,
     "+ alle drei": ~(feiertag.to_numpy() | nfp.to_numpy() | spitze)}
for vn, keep in V.items():
    x = TR[keep]; prop(vn, {m_: [x[x.m == m_][["t_ein", "t_aus", "R", "stop"]]] for m_ in x.m.unique()})
