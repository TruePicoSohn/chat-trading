# Runde 320 (Nacht-Zyklus 17): BTC-DERIVATE-DATEN 2.0 (Binance Futures: Funding, Open Interest, Top-Trader-L/S (Konten/Positionen), globales L/S, Taker-L/S) -
# Tageswerte, Einstieg 00:00 UTC des FOLGETAGS (nur Vergangenheit), Halten Tag / 1 / 3 Tage. Je Merkmal: z-Score 60 T (> 1 / > 2) gegen/mit der Masse,
# Extrem-Quantil (1 Jahr, 10 %), 3-Tage-Aenderung; OI/Preis-Quadranten; Funding negativ / sehr hoch; L/S-Divergenz zum Preis. Kosten 8 Bp (Vantage) - Binance Spot waere 20 Bp.
import sys, glob, zipfile; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

def lade_derivate():
    M_ = []
    for f in sorted(glob.glob("daten/binance_metrics/*.zip")):
        try:
            with zipfile.ZipFile(f) as z: M_.append(pd.read_csv(z.open(z.namelist()[0])))
        except Exception: pass
    m = pd.concat(M_); m["tag"] = pd.to_datetime(m.create_time).dt.normalize()
    m = m.groupby("tag").agg(oi=("sum_open_interest", "last"), oiv=("sum_open_interest_value", "last"), tt_konten=("count_toptrader_long_short_ratio", "mean"),
                             tt_pos=("sum_toptrader_long_short_ratio", "mean"), ls=("count_long_short_ratio", "mean"), taker=("sum_taker_long_short_vol_ratio", "mean"))
    F_ = []
    for f in sorted(glob.glob("daten/binance_funding/*.zip")):
        with zipfile.ZipFile(f) as z: F_.append(pd.read_csv(z.open(z.namelist()[0])))
    fu = pd.concat(F_); fu["tag"] = pd.to_datetime(fu.calc_time, unit="ms").dt.normalize(); fu = fu.groupby("tag").last_funding_rate.mean().rename("funding")
    return m.join(fu, how="outer")

def setups(X):
    S = len(X["C"]); T = {}; dv = lade_derivate()
    dt = pd.DatetimeIndex(X["datum"]).normalize(); V = dv.reindex(dt - pd.Timedelta(days=1))          # Werte des VORTAGS
    V.index = range(S); preis = pd.Series(X["D"].c.to_numpy()); pr1 = np.sign(preis.pct_change(3)).shift(1).to_numpy()
    sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    MERK = {"Funding": V.funding, "OI-Aenderung 1 T": V.oi.pct_change(), "OI-Aenderung 7 T": V.oi.pct_change(7), "Top-Trader L/S Konten": V.tt_konten,
            "Top-Trader L/S Positionen": V.tt_pos, "Globales L/S": V.ls, "Taker L/S": V.taker, "Funding 7-T-Mittel": V.funding.rolling(7).mean()}
    for nm, s in MERK.items():
        z = ((s - s.rolling(60, min_periods=20).mean()) / s.rolling(60, min_periods=20).std()).to_numpy()
        for th in (1.0, 2.0):
            m = np.abs(np.nan_to_num(z)) > th
            T[f"{nm} z>{th}: gegen die Masse"] = (np.where(m, 0, -1), np.where(m, -sgn(z), 0)); T[f"{nm} z>{th}: mit der Masse"] = (np.where(m, 0, -1), np.where(m, sgn(z), 0))
        q_hi = s.rolling(365, min_periods=120).quantile(0.9).to_numpy(); q_lo = s.rolling(365, min_periods=120).quantile(0.1).to_numpy(); v = s.to_numpy()
        ext = np.where(v > q_hi, 1, np.where(v < q_lo, -1, 0))
        T[f"{nm} Extrem 10 %: gegen"] = (np.where(ext != 0, 0, -1), -ext); T[f"{nm} Extrem 10 %: mit"] = (np.where(ext != 0, 0, -1), ext)
        ch = sgn(s.diff(3).to_numpy()); T[f"{nm} 3-T-Aenderung: mit"] = (np.where(ch != 0, 0, -1), ch); T[f"{nm} 3-T-Aenderung: gegen"] = (np.where(ch != 0, 0, -1), -ch)
    oi3 = sgn(V.oi.pct_change(3).to_numpy())
    for (o_, p_, lab) in ((1, 1, "OI hoch + Preis hoch"), (1, -1, "OI hoch + Preis runter"), (-1, 1, "OI runter + Preis hoch"), (-1, -1, "OI runter + Preis runter")):
        m = (oi3 == o_) & (pr1 == p_)
        T[f"Quadrant {lab}: Preisrichtung mit"] = (np.where(m, 0, -1), np.where(m, p_, 0)); T[f"Quadrant {lab}: Preisrichtung gegen"] = (np.where(m, 0, -1), np.where(m, -p_, 0))
    fz = V.funding.to_numpy()
    T["Funding negativ -> long"] = (np.where(fz < 0, 0, -1), np.where(fz < 0, 1, 0)); T["Funding > 0,03 % -> short"] = (np.where(fz > 0.0003, 0, -1), np.where(fz > 0.0003, -1, 0))
    T["Funding > 0,03 % -> long (Trend)"] = (np.where(fz > 0.0003, 0, -1), np.where(fz > 0.0003, 1, 0))
    for nm in ("Top-Trader L/S Positionen", "Globales L/S"):
        d3 = sgn(MERK[nm].diff(3).to_numpy()); dv_ = (d3 == -pr1) & (d3 != 0)
        T[f"{nm} gegen Preis (Divergenz): mit {nm}"] = (np.where(dv_, 0, -1), np.where(dv_, d3, 0)); T[f"{nm} gegen Preis (Divergenz): mit Preis"] = (np.where(dv_, 0, -1), np.where(dv_, pr1, 0).astype(int))
    return T

if __name__ == "__main__":
    lauf("r320", ("BTC",), setups, seed=320, paare=True)
