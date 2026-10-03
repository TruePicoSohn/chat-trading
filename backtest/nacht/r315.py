# Runde 315 (Nacht-Zyklus 12): "ESOTERIK & ZAHLEN" - im Netz viel verkauft, hier ehrlich getestet:
# Mondphasen (Dichev/Janes 2003: Renditen um Neumond hoeher), Merkur rueckläufig, Sonnenwende/Tagundnachtgleiche, Freitag der 13.,
# Gann Square of 9 (Level vom Tages-Eroeffnungskurs), Gann-Zeitzyklen (90/144/180/233 Min nach Eroeffnung), Fibonacci-Extension der ersten Stunde (127,2/161,8 %),
# Fibonacci-Retracement des Vortages (38,2/50/61,8 %: Abprallen / Durchbruch), "Regel der drei Schuebe".
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
MERKUR = [("2021-01-30", "2021-02-21"), ("2021-05-29", "2021-06-22"), ("2021-09-27", "2021-10-18"), ("2022-01-14", "2022-02-04"), ("2022-05-10", "2022-06-03"), ("2022-09-09", "2022-10-02"),
          ("2022-12-29", "2023-01-18"), ("2023-04-21", "2023-05-15"), ("2023-08-23", "2023-09-15"), ("2023-12-13", "2024-01-01"), ("2024-04-01", "2024-04-25"), ("2024-08-05", "2024-08-28"),
          ("2024-11-25", "2024-12-15"), ("2025-03-15", "2025-04-07"), ("2025-07-18", "2025-08-11"), ("2025-11-09", "2025-11-29"), ("2026-02-26", "2026-03-20"), ("2026-06-29", "2026-07-23"),
          ("2026-10-24", "2026-11-13")]

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    dt = X["datum"]; tag = dt.strftime("%Y-%m-%d").to_numpy(); a = D.atr.to_numpy(); ro = D.ro.to_numpy(); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    eins = np.ones(S, int)
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    def zurueck(lt, lh, lo, hi):
        u1 = erste(L <= lt[:, None], lo, hi); d1 = erste(H >= lh[:, None], lo, hi)
        u2 = erste((C > lt[:, None]) & (j > np.where(u1 < 0, M, u1)[:, None]), lo, hi); d2 = erste((C < lh[:, None]) & (j > np.where(d1 < 0, M, d1)[:, None]), lo, hi)
        return erst2(u2, d2)
    # ---------------- Kalender-Esoterik
    mond = (((dt - pd.Timestamp("2000-01-06 18:14")) / pd.Timedelta(days=1)).to_numpy() % 29.530588) / 29.530588       # 0 = Neumond, 0,5 = Vollmond
    for nm, m_ in (("Neumond +-3 Tage", (mond < 0.1) | (mond > 0.9)), ("Vollmond +-3 Tage", abs(mond - 0.5) < 0.1), ("zunehmend", (mond >= 0.1) & (mond < 0.4)), ("abnehmend", (mond > 0.6) & (mond <= 0.9))):
        T[f"Mond {nm} long"] = (np.where(m_, r0, -1), np.where(m_, 1, 0)); T[f"Mond {nm} short"] = (np.where(m_, r0, -1), np.where(m_, -1, 0))
    mer = np.zeros(S, bool)
    for a_, b_ in MERKUR: mer |= (tag >= a_) & (tag <= b_)
    T["Merkur ruecklaeufig short"] = (np.where(mer, r0, -1), np.where(mer, -1, 0)); T["Merkur ruecklaeufig long"] = (np.where(mer, r0, -1), np.where(mer, 1, 0))
    md = dt.strftime("%m-%d").to_numpy(); sw = np.isin(md, [f"{m}-{d:02d}" for m in ("03", "06", "09", "12") for d in range(18, 25)])
    T["Sonnenwende/Tagundnachtgleiche +-3 Tage long"] = (np.where(sw, r0, -1), np.where(sw, 1, 0)); T["Sonnenwende/Tagundnachtgleiche short"] = (np.where(sw, r0, -1), np.where(sw, -1, 0))
    f13 = (dt.day.to_numpy() == 13) & (dt.dayofweek.to_numpy() == 4); T["Freitag der 13. short"] = (np.where(f13, r0, -1), np.where(f13, -1, 0))
    # ---------------- Gann Square of 9 (Level (sqrt(Eroeffnung) +- n*0,25)^2 = 90-Grad-Schritte; 0,125 = 45 Grad)
    sq = np.sqrt(ro)
    for st_, lab in ((0.125, "45 Grad"), (0.25, "90 Grad")):
        up_, dn_ = (sq + st_) ** 2, (sq - st_) ** 2
        T[f"Gann Square of 9 {lab}: erster Test faden"] = zurueck(dn_, up_, r0, e - 30)
        T[f"Gann Square of 9 {lab}: Ausbruch mitgehen"] = erst2(erste(C > up_[:, None], r0, e - 30), erste(C < dn_[:, None], r0, e - 30))
    # ---------------- Gann-Zeitzyklen: Wende nach X Minuten -> gegen die bisherige Tagesbewegung / mit
    for mins in (90, 144, 180, 233):
        if r0 + mins >= e - 30: continue
        mv = C[:, r0 + mins - 1] - ro
        T[f"Gann-Zeit {mins} Min: Wende (gegen Tagesbewegung)"] = (np.full(S, r0 + mins - 1), -sgn(mv)); T[f"Gann-Zeit {mins} Min: mit Tagesbewegung"] = (np.full(S, r0 + mins - 1), sgn(mv))
    # ---------------- Fibonacci
    hh, ll = H[:, r0:r0 + 60].max(1), L[:, r0:r0 + 60].min(1); rg = hh - ll
    for x in (1.272, 1.618):
        T[f"Fib-Extension {x} der ersten Stunde faden"] = zurueck(hh - x * rg, ll + x * rg, r0 + 60, e - 30)
        T[f"Fib-Extension {x} der ersten Stunde Ausbruch"] = erst2(erste(C > (ll + x * rg)[:, None], r0 + 60, e - 30), erste(C < (hh - x * rg)[:, None], r0 + 60, e - 30))
    ph, pl, pc = (D[k].shift(1).to_numpy() for k in "hlc"); up_tag = pc > (ph + pl) / 2
    for x in (0.382, 0.5, 0.618):
        lv = np.where(up_tag, ph - x * (ph - pl), pl + x * (ph - pl))         # Ruecklauf-Level in Richtung des Vortags
        t_ = erste(np.where(up_tag[:, None], L <= lv[:, None], H >= lv[:, None]), r0, e - 30)
        T[f"Fib-Retracement {x} des Vortags: Abprallen"] = (t_, np.where(t_ >= 0, np.where(up_tag, 1, -1), 0))
        T[f"Fib-Retracement {x} des Vortags: Durchbruch"] = (t_, np.where(t_ >= 0, np.where(up_tag, -1, 1), 0))
    # ---------------- Regel der drei Schuebe: drittes neues Tageshoch (je >= 10 Min Abstand) -> faden
    runH = np.maximum.accumulate(np.where(j >= r0, H, -np.inf), 1); runL = np.minimum.accumulate(np.where(j >= r0, L, np.inf), 1)
    neuH = (H >= runH) & (np.roll(runH, 10, 1) < runH); neuL = (L <= runL) & (np.roll(runL, 10, 1) > runL)
    cu = np.cumsum(np.where(j >= r0 + 10, neuH & ~np.roll(neuH, 1, 1), False), 1); cd = np.cumsum(np.where(j >= r0 + 10, neuL & ~np.roll(neuL, 1, 1), False), 1)
    T["Drei Schuebe faden"] = erst2(erste(cd >= 3, r0 + 30, e - 30), erste(cu >= 3, r0 + 30, e - 30))
    return T

if __name__ == "__main__":
    lauf("r315", ("MNQ", "BTC"), setups, seed=315)
