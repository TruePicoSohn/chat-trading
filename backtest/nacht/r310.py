# Runde 310 (Nacht-Zyklus 7): TERMINE & KALENDER 2.0 (~100 Setups): NFP/CPI 08:30-Reaktion, FOMC (Pre-FOMC-Drift nach Lucca/Moench, 14:00-Reaktion, Folgetag),
# Tag vor/nach Termin, Feiertage (vor/nach/Halbtag, aus den Daten erkannt), Monatsende/-anfang, Quartalsende-Umschichtung (Pensionsfonds), Verfall (Monat, Hexensabbat, VIX-Mittwoch),
# Wochentag x Uhrzeit, Santa/Halloween/"Sell in May". BTC: Deribit-Wochenverfall Fr 08:00 UTC, Monats-/Quartalsverfall, CME-BTC-Verfall, US-Daten 08:30 NY, FOMC.
# Beide Maerkte im NY-Raster (Termine in NY-Zeit), flat 16:00. Kreuz und quer wie immer.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import kalender, warnings; warnings.filterwarnings("ignore")
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    tag = X["datum"].strftime("%Y-%m-%d").to_numpy(); dt = X["datum"]; wd = dt.dayofweek.to_numpy(); dom = dt.day.to_numpy(); mon = dt.month.to_numpy()
    a = D.atr.to_numpy(); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    ist = lambda menge: np.isin(tag, sorted(menge))
    vor = lambda m_: np.r_[m_[1:], False]; nach = lambda m_: np.r_[False, m_[:-1]]
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    mv = lambda i0, i1: C[:, i1 - 1] - O[:, i0]
    def regel(nm, m_, ein, richt):
        T[nm] = (np.where(m_ & (richt != 0), ein, -1), np.where(m_, richt, 0))
    # ---------------- NFP / CPI (08:30)
    for ev, menge in (("NFP", kalender.NFP), ("CPI", kalender.CPI)):
        m_ = ist(menge); r15 = mv(tny(8, 30), tny(8, 45)); r60 = mv(tny(8, 30), r0)
        regel(f"{ev} 08:30-08:45 mitgehen", m_, tny(8, 45), sgn(r15)); regel(f"{ev} 08:30-08:45 faden", m_, tny(8, 45), -sgn(r15))
        regel(f"{ev} 08:30-09:30 mitgehen ab 09:30", m_, r0, sgn(r60)); regel(f"{ev} 08:30-09:30 faden ab 09:30", m_, r0, -sgn(r60))
        bh, bl = H[:, r0:r0 + 30].max(1), L[:, r0:r0 + 30].min(1); en, dr = erst2(erste(C > bh[:, None], r0 + 30, e - 30), erste(C < bl[:, None], r0 + 30, e - 30))
        T[f"{ev}-Tag ORB 30"] = (np.where(m_, en, -1), np.where(m_, dr, 0))
        regel(f"Tag nach {ev}: Richtung des {ev}-Tages mitgehen", nach(m_), r0, sgn(pd.Series(mv(r0, e)).shift(1).to_numpy()))
        regel(f"Tag nach {ev}: faden", nach(m_), r0, -sgn(pd.Series(mv(r0, e)).shift(1).to_numpy()))
        regel(f"Tag vor {ev} long", vor(m_), r0, np.ones(S, int))
    # ---------------- FOMC (14:00)
    f_ = ist(kalender.FOMC)
    regel("Pre-FOMC-Drift long 09:30", f_, r0, np.ones(S, int)); regel("Pre-FOMC-Drift long 13:00 (1 Std)", f_, tny(13), np.ones(S, int))
    regel("Pre-FOMC Vortag long ab 13:00", vor(f_), tny(13), np.ones(S, int))
    r30 = mv(tny(14), tny(14, 30)); regel("FOMC 14:00-14:30 mitgehen", f_, tny(14, 30), sgn(r30)); regel("FOMC 14:00-14:30 faden", f_, tny(14, 30), -sgn(r30))
    r5 = mv(tny(14), tny(14, 5)); regel("FOMC erster 5-Min-Ausschlag faden", f_, tny(14, 5), -sgn(r5)); regel("FOMC erster 5-Min-Ausschlag mitgehen", f_, tny(14, 5), sgn(r5))
    regel("Tag nach FOMC: FOMC-Nachmittag mitgehen", nach(f_), r0, sgn(pd.Series(mv(tny(14), e)).shift(1).to_numpy()))
    regel("Tag nach FOMC: faden", nach(f_), r0, -sgn(pd.Series(mv(tny(14), e)).shift(1).to_numpy()))
    alle = ist(kalender.NEWS)
    bh, bl = H[:, r0:r0 + 30].max(1), L[:, r0:r0 + 30].min(1); en, dr = erst2(erste(C > bh[:, None], r0 + 30, e - 30), erste(C < bl[:, None], r0 + 30, e - 30))
    T["ORB 30 nur an Nicht-News-Tagen"] = (np.where(~alle, en, -1), np.where(~alle, dr, 0)); T["ORB 30 nur an News-Tagen"] = (np.where(alle, en, -1), np.where(alle, dr, 0))
    # ---------------- Feiertage (aus den Daten: Werktag ohne/mit kurzer Sitzung)
    rth_n = (np.abs(np.diff(C[:, r0:e], axis=1)) > 0).sum(1)
    halb = rth_n < 0.55 * np.median(rth_n)
    alle_tage = pd.bdate_range(dt.min(), dt.max()); fehlt = set(alle_tage.strftime("%Y-%m-%d")) - set(tag)
    vor_ft = np.array([(pd.Timestamp(t_) + pd.offsets.BDay(1)).strftime("%Y-%m-%d") in fehlt for t_ in tag]) | vor(halb)
    nach_ft = np.array([(pd.Timestamp(t_) - pd.offsets.BDay(1)).strftime("%Y-%m-%d") in fehlt for t_ in tag]) | nach(halb)
    regel("Vor Feiertag long", vor_ft, r0, np.ones(S, int)); regel("Vor Feiertag long ab 13:00", vor_ft, tny(13), np.ones(S, int))
    regel("Nach Feiertag long", nach_ft, r0, np.ones(S, int)); regel("Nach Feiertag short", nach_ft, r0, -np.ones(S, int))
    regel("Halbtag long", halb, r0, np.ones(S, int))
    # ---------------- Monats-/Quartalsende, Monatsanfang
    ym = dt.strftime("%Y-%m").to_numpy(); letzter = np.r_[ym[1:] != ym[:-1], True]; erster = np.r_[True, ym[1:] != ym[:-1]]
    l3 = np.zeros(S, bool)
    for k in range(3): l3 |= np.r_[letzter[k:], np.zeros(k, bool)].astype(bool)
    regel("Letzter Handelstag Monat long", letzter, r0, np.ones(S, int)); regel("Letzter Handelstag Monat 15:00 long", letzter, tny(15), np.ones(S, int))
    regel("Letzter Handelstag Monat 15:00 short", letzter, tny(15), -np.ones(S, int)); regel("Erster Handelstag Monat long", erster, r0, np.ones(S, int))
    regel("Letzte 3 Tage Monat long", l3, r0, np.ones(S, int))
    q_end = letzter & np.isin(mon, [3, 6, 9, 12]); q3 = l3 & np.isin(mon, [3, 6, 9, 12])
    qret = pd.Series(D.c.to_numpy(), index=dt).groupby(pd.PeriodIndex(dt, freq="Q")).transform(lambda s: s.iloc[-1] / s.iloc[0] - 1).to_numpy()
    qlauf = np.array([D.c.iloc[k] / D.c.iloc[max(0, k - 60)] - 1 for k in range(S)])            # Quartalsrendite bis gestern (Naeherung 60 Tage)
    regel("Quartalsende-Umschichtung: gegen Quartalstrend (letzte 3 Tage)", q3, r0, -sgn(np.r_[0, qlauf[:-1]]))
    regel("Quartalsende-Umschichtung: mit Quartalstrend", q3, r0, sgn(np.r_[0, qlauf[:-1]]))
    # ---------------- Verfall
    opex = (wd == 4) & (dom >= 15) & (dom <= 21); hexe = opex & np.isin(mon, [3, 6, 9, 12])
    for nm, m_ in (("Monatsverfall-Freitag", opex), ("Hexensabbat", hexe)):
        f30 = mv(r0, r0 + 30); regel(f"{nm}: erste 30 Min faden", m_, r0 + 30, -sgn(f30)); regel(f"{nm}: erste 30 Min mitgehen", m_, r0 + 30, sgn(f30))
        regel(f"{nm} long", m_, r0, np.ones(S, int))
    regel("Verfallswoche Montag long", (wd == 0) & (dom >= 11) & (dom <= 17), r0, np.ones(S, int))
    regel("Woche nach Verfall short", (wd == 0) & (dom >= 18) & (dom <= 24), r0, -np.ones(S, int))
    vixw = np.zeros(S, bool)
    for k, t_ in enumerate(dt):
        nxt = (t_ + pd.offsets.MonthBegin(1)); fr3 = pd.date_range(nxt, nxt + pd.offsets.MonthEnd(0), freq="W-FRI")[2]; vixw[k] = (fr3 - pd.Timedelta(days=30)).date() == t_.date()
    regel("VIX-Verfall-Mittwoch long", vixw, r0, np.ones(S, int)); regel("VIX-Verfall-Mittwoch short", vixw, r0, -np.ones(S, int))
    # ---------------- Wochentag x Uhrzeit, Saison
    for w, wn in enumerate(["Mo", "Di", "Mi", "Do", "Fr"]):
        regel(f"{wn} Vormittag long", wd == w, r0, np.ones(S, int)); regel(f"{wn} 14:00 long", wd == w, tny(14), np.ones(S, int))
    regel("Santa (24.12.-3.1.) long", ((mon == 12) & (dom >= 24)) | ((mon == 1) & (dom <= 3)), r0, np.ones(S, int))
    regel("Halloween-Saison (Nov-Apr) long", np.isin(mon, [11, 12, 1, 2, 3, 4]), r0, np.ones(S, int)); regel("Sell in May (Mai-Okt) short", np.isin(mon, [5, 6, 7, 8, 9, 10]), r0, -np.ones(S, int))
    # ---------------- Krypto-Termine
    if X["mk"] == "BTC":
        utc_h = lambda h: tny(h - 4) if True else None                         # Naeherung: 08:00 UTC = 04:00 NY (Sommerzeit)
        fr = wd == 4; letzter_fr = fr & (dom > (dt + pd.offsets.MonthEnd(0)).day.to_numpy() - 7); q_fr = letzter_fr & np.isin(mon, [3, 6, 9, 12])
        for nm, m_ in (("Deribit-Wochenverfall", fr), ("Deribit-Monatsverfall", letzter_fr), ("Deribit-Quartalsverfall", q_fr)):
            r_vor = mv(tny(0), tny(4)); regel(f"{nm}: Lauf 00-04 NY faden ab 04:00", m_, tny(4), -sgn(r_vor)); regel(f"{nm}: Lauf 00-04 mitgehen ab 04:00", m_, tny(4), sgn(r_vor))
            regel(f"{nm} long ab 04:00", m_, tny(4), np.ones(S, int))
        regel("CME-BTC-Verfall (letzter Fr) 11:00 NY faden", letzter_fr, tny(11), -sgn(mv(r0, tny(11))))
    return T

if __name__ == "__main__":
    import rahmen304
    alt = rahmen304.matrizen
    rahmen304.matrizen = lambda mk, raster=None: alt(mk, raster or "ny")
    lauf("r310", ("MNQ", "BTC"), setups, seed=310)
