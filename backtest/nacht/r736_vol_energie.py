# r736 (Vorab nacht/r736_vorab.json): Vol-gesteuerte Groesse (r734 O4) fuer Trend 60 + Carry auf Heizoel, Benzin, Erdgas, Propan + Energie-Portfolio.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; exec(open("nacht/r713b_rollregeln.py").read().split('\nif __name__ == "__main__":')[0], g)
kurve = g["kurve"]
G1 = kurve("PET_PRI_FUT_S1_D.xls", "Data 2"); G2 = kurve("PET_PRI_FUT_S1_D.xls", "Data 3"); G1 = G1[G1.datum < "2006-01-01"].reset_index(drop=True); G2 = G2[G2.datum >= "2006-01-01"].reset_index(drop=True)
MK = {"Heizoel": (kurve("PET_PRI_FUT_S1_D.xls", "Data 4"), "monatsanfang", 0.0005), "Erdgas": (kurve("NG_PRI_FUT_S1_D.xls", "Data 2"), "erdgas", 0.001),
      "Propan": (kurve("PET_PRI_FUT_S1_D.xls", "Data 5"), "monatsanfang", 0.0005), "Benzin NYH": (G1, "monatsanfang", 0.0005), "Benzin RBOB": (G2, "monatsanfang", 0.0005)}
roll_regel, pnl_aus, ergebnis_rel, ergebnis, kennz, TEST, BL_TEST = g["roll_regel"], g["pnl_aus"], g["ergebnis_rel"], g["ergebnis"], g["kennz"], g["TEST"], g["BL_TEST"]
def tc(F, preis):
    t = np.nan_to_num(np.sign(preis - np.r_[np.full(60, np.nan), preis[:-60]])); c = np.sign(np.nan_to_num(F.c1.values - F.c2.values)); return np.where(t == c, t, 0.0)
def vs(pnl): s60 = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); s20 = pd.Series(pnl).rolling(20, min_periods=15).std().to_numpy(); return np.nan_to_num(np.clip(s60 / s20, 0.5, 2.0), nan=1.0)
serien = {}
Cr = g["lade_futures"](); pC, rC = g["tagesergebnis"](Cr); serien["Rohoel"] = (Cr, pC, rC.astype(float), None)
for nm in ("Heizoel", "Erdgas", "Propan"):
    F, art, rate = MK[nm]; r = roll_regel(F.datum, art); serien[nm] = (F, pnl_aus(F, r), r.astype(float), rate)
F1, F2 = MK["Benzin NYH"][0], MK["Benzin RBOB"][0]; r1, r2 = roll_regel(F1.datum, "monatsanfang"), roll_regel(F2.datum, "monatsanfang")
p1, p2 = pnl_aus(F1, r1), pnl_aus(F2, r2); p2[0] = np.nan
serien["Benzin"] = (pd.concat([F1, F2]).reset_index(drop=True), np.r_[p1, p2], np.r_[r1, r2].astype(float), 0.0005)
OHNE, MIT = {}, {}; besser = 0
for nm, (F, pnl, roll, rate) in serien.items():
    preis = np.nancumsum(np.nan_to_num(pnl)); sig = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); ds = pd.DatetimeIndex(F.datum); b = tc(F, preis)
    f = (lambda pos: ergebnis(pos, pnl, roll, sig)) if rate is None else (lambda pos: ergebnis_rel(pos, pnl, roll, sig, F.c1.values, rate))
    r0, r1_ = f(b), f(b * vs(pnl)); OHNE[nm] = pd.Series(r0, index=ds); MIT[nm] = pd.Series(r1_, index=ds)
    k0, k1 = kennz(r0, ds, *TEST, BL_TEST), kennz(r1_, ds, *TEST, BL_TEST)
    if nm != "Rohoel": besser += k1["Sharpe"] > k0["Sharpe"]
    print(f"{nm:8s}: Sharpe 2006-2024 ohne {k0['Sharpe']:.2f} / mit Vol-Steuerung {k1['Sharpe']:.2f} | Bloecke {k0['Bloecke_plus']} / {k1['Bloecke_plus']}")
sh = lambda x: x.mean() / x.std() * np.sqrt(252)
po = pd.concat({m: OHNE[m] for m in ("Rohoel", "Heizoel", "Benzin", "Erdgas")}, axis=1).mean(axis=1, skipna=True)["2006-01-01":"2024-04-05"].dropna()
pm = pd.concat({m: MIT[m] for m in ("Rohoel", "Heizoel", "Benzin", "Erdgas")}, axis=1).mean(axis=1, skipna=True)["2006-01-01":"2024-04-05"].dropna()
print(f"Energie-Portfolio 2006-2024: ohne {sh(po):.2f} / mit {sh(pm):.2f}")
print(f"URTEIL: besser in {besser}/4 anderen Maerkten, Portfolio {'besser' if sh(pm) > sh(po) else 'nicht besser'} -> {'BESTANDEN' if besser >= 3 and sh(pm) > sh(po) else 'nicht bestanden'}")
