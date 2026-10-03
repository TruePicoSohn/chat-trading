# Runde 310b: Nachbar-Pruefung der Kalender-Treffer aus r310 (MNQ): NFP-Spitze faden, CPI-Spitze faden, Monatsverfall-Freitag Eroeffnung mitgehen, Montag long.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import kalender
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440
X = matrizen("MNQ"); O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; r0, e = X["r0"], X["end"]
tag = X["datum"].strftime("%Y-%m-%d").to_numpy(); wd = X["datum"].dayofweek.to_numpy(); dom = X["datum"].day.to_numpy(); aU = np.nan_to_num(X["atrU"])
def zeig(nm, m_, ein, dr, hold=0, stop=0.0):
    en = np.where(m_ & (dr != 0), ein, -1).astype(np.int64); dr = np.where(m_, dr, 0).astype(np.int64)
    r = sim(X["PH"], X["PL"], X["P"], en, dr, e, hold, stop * aU, np.zeros(S), 1.74); ok = ~np.isnan(r)
    q = [pf(r[ok & (X["per"] == k)]) for k in range(3)]; jahre = " ".join(f"{y % 100}:{np.nansum(r[ok & (X['jahr'] == y)]) * 2:+6.0f}" for y in range(2021, 2027))
    print(f"  {nm:58s} N {ok.sum():4d} PF {q[0]:5.2f}/{q[1]:5.2f}/{q[2]:5.2f} Summe {np.nansum(r) * 2:+8,.0f} $ | {jahre}", flush=True)
for ev, menge in (("NFP", kalender.NFP), ("CPI", kalender.CPI)):
    m_ = np.isin(tag, sorted(menge)); print(f"== {ev}: Spitze nach 08:30 faden")
    for bis in (2, 5, 10, 15, 20, 30):
        mv = C[:, tny(8, 30) + bis - 1] - O[:, tny(8, 30)]
        for hold, hn in ((0, "bis 16:00"), (60, "60 Min"), (r0 - tny(8, 30) - bis, "bis 09:30")):
            zeig(f"{ev} 08:30-08:{30 + bis:02d} faden, {hn}", m_, tny(8, 30) + bis - 1, -np.sign(mv).astype(int), hold)
        zeig(f"{ev} 08:30-08:{30 + bis:02d} faden, bis 16:00, Stop 0,3 ATR", m_, tny(8, 30) + bis - 1, -np.sign(mv).astype(int), 0, 0.3)
    mv = C[:, tny(8, 44)] - O[:, tny(8, 30)]
    zeig(f"{ev} nur grosse Spitze (> 0,1 ATR) faden", m_ & (abs(mv) > 0.1 * np.nan_to_num(X['D'].atr.to_numpy())), tny(8, 44), -np.sign(mv).astype(int))
    zeig(f"{ev} nur kleine Spitze (< 0,1 ATR) faden", m_ & (abs(mv) <= 0.1 * np.nan_to_num(X['D'].atr.to_numpy())), tny(8, 44), -np.sign(mv).astype(int))
print("== Monatsverfall-Freitag: Eroeffnung mitgehen")
opex = (wd == 4) & (dom >= 15) & (dom <= 21)
for mins in (5, 15, 30, 45, 60, 90):
    mv = C[:, r0 + mins - 1] - O[:, r0]
    zeig(f"Verfall-Fr erste {mins} Min mitgehen", opex, r0 + mins - 1, np.sign(mv).astype(int))
    zeig(f"  Gegenprobe: alle anderen Freitage erste {mins} Min mitgehen", (wd == 4) & ~opex, r0 + mins - 1, np.sign(mv).astype(int))
print("== Wochentag long 09:30 bis 16:00")
for w, wn in enumerate("Mo Di Mi Do Fr".split()): zeig(f"{wn} long", wd == w, r0, np.ones(S, int))
zeig("alle Tage long", np.ones(S, bool), r0, np.ones(S, int))
