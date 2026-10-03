# Runde 311 (Nacht-Zyklus 8): WIRTSCHAFTSDATEN 2.0 + SCHOCK-REAKTIONEN auf MNQ, Gold (MGC), Oel (MCL).
# Termine nach Regel: Erstantraege (Do 08:30), ISM Industrie (1. Werktag 10:00), ISM Dienste (3. Werktag 10:00), Conference Board (letzter Di 10:00),
# UMich vorlaeufig (2. Fr 10:00), EIA-Oellager (Mi 10:30), dazu NFP/CPI/FOMC aus kalender.py. Reaktion 5/15 Min -> faden/mitgehen.
# Schock: erste 5-Min-Kerze mit |Rendite| > 3/5 x Median-5-Min-Spanne in 5 Zeitbloecken -> faden/mitgehen. Gap-Groessen-Klassen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import kalender, warnings; warnings.filterwarnings("ignore")
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    dt = X["datum"]; tag = dt.strftime("%Y-%m-%d").to_numpy(); wd = dt.dayofweek.to_numpy(); a = D.atr.to_numpy(); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    ym = dt.strftime("%Y-%m").to_numpy(); nr = pd.Series(1, index=range(S)).groupby(ym).cumsum().to_numpy()           # n-ter Handelstag im Monat (aus den Daten)
    rueck = pd.Series(1, index=range(S)).groupby(ym).cumcount(ascending=False).to_numpy()
    fr_n = pd.Series((wd == 4).astype(int)).groupby(ym).cumsum().to_numpy()
    TERM = {"Erstantraege Do 08:30": (wd == 3, tny(8, 30)), "ISM Industrie 10:00": (nr == 1, tny(10)), "ISM Dienste 10:00": (nr == 3, tny(10)),
            "Conference Board 10:00": ((wd == 1) & (dt.day.to_numpy() + 7 > dt.days_in_month.to_numpy()), tny(10)), "UMich 10:00": ((wd == 4) & (fr_n == 2), tny(10)),
            "EIA Oel Mi 10:30": (wd == 2, tny(10, 30)), "NFP 08:30": (np.isin(tag, sorted(kalender.NFP)), tny(8, 30)), "CPI 08:30": (np.isin(tag, sorted(kalender.CPI)), tny(8, 30)),
            "FOMC 14:00": (np.isin(tag, sorted(kalender.FOMC)), tny(14))}
    for nm, (m_, t0) in TERM.items():
        for k in (5, 15):
            mv = C[:, t0 + k - 1] - O[:, t0]
            T[f"{nm}: {k}-Min-Reaktion faden"] = (np.where(m_ & (mv != 0), t0 + k - 1, -1), np.where(m_, -sgn(mv), 0))
            T[f"{nm}: {k}-Min-Reaktion mitgehen"] = (np.where(m_ & (mv != 0), t0 + k - 1, -1), np.where(m_, sgn(mv), 0))
    # ---------------- Schock-Kerzen (5 Min) je Zeitblock
    nb = M // 5; st = np.arange(0, nb * 5, 5); r5 = C[:, st + 4] - O[:, st]; rg5 = np.maximum.reduceat(H[:, :nb * 5], st, axis=1) - np.minimum.reduceat(L[:, :nb * 5], st, axis=1)
    med = pd.DataFrame(np.median(rg5, 1)).rolling(20, min_periods=5).mean().shift(1).to_numpy().ravel()
    bloecke = {"Nacht 18:00-09:30": (0, r0), "09:30-10:30": (r0, r0 + 60), "10:30-12:00": (r0 + 60, r0 + 150), "12:00-14:00": (r0 + 150, r0 + 270), "14:00-15:30": (r0 + 270, e - 30)}
    for bn, (lo, hi) in bloecke.items():
        for k in (3, 5):
            sch = (np.abs(r5) > k * med[:, None]) & (st[None, :] >= lo) & (st[None, :] + 4 < hi)
            has = sch.any(1); f = np.argmax(sch, 1); ein = np.where(has, st[f] + 4, -1); d0 = np.where(has, sgn(r5[np.arange(S), f]), 0)
            T[f"Schock {k}x im Block {bn} faden"] = (ein, -d0); T[f"Schock {k}x im Block {bn} mitgehen"] = (ein, d0)
    # ---------------- Gap-Klassen (09:30 gegen Vortagesschluss 16:00)
    pc = np.r_[np.nan, C[:-1, e - 1]]; g = (O[:, r0] - pc) / a
    for lo_, hi_ in ((0.1, 0.3), (0.3, 0.6), (0.6, 9)):
        m_ = (abs(g) >= lo_) & (abs(g) < hi_)
        T[f"Gap {lo_}-{hi_} ATR mitgehen"] = (np.where(m_, r0, -1), np.where(m_, sgn(g), 0)); T[f"Gap {lo_}-{hi_} ATR faden"] = (np.where(m_, r0, -1), np.where(m_, -sgn(g), 0))
    return T

if __name__ == "__main__":
    lauf("r311", ("MNQ", "MGC", "MCL"), setups, seed=311)
