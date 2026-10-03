# Runde 329: Verallgemeinert sich der NFP-Fade? Erste Reaktion 08:30-08:45 faden bei anderen 08:30-Daten: PPI (BLS-Termine 02-12/2021-2026; Januar-Termine weggelassen,
# da in der Quelle unsicher), Erstantraege (jeder Donnerstag ausser NFP/CPI/PPI-Tage), CPI (kalender), NFP (Referenz). MNQ und MES, bis 16:00 / 60 Min.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import kalender
PPI = set("""2026-09-10 2026-08-13 2026-07-15 2026-06-11 2026-05-13 2026-04-14 2026-03-18 2026-02-27 2025-11-25 2025-09-10 2025-08-14 2025-07-16 2025-06-12 2025-05-15 2025-04-11
2025-03-13 2025-02-13 2024-12-12 2024-11-14 2024-10-11 2024-09-12 2024-08-13 2024-07-12 2024-06-13 2024-05-14 2024-04-11 2024-03-14 2024-02-16 2023-12-13 2023-11-15 2023-10-11
2023-09-14 2023-08-11 2023-07-13 2023-06-14 2023-05-11 2023-04-13 2023-03-15 2023-02-16 2022-12-09 2022-11-15 2022-10-12 2022-09-14 2022-08-11 2022-07-14 2022-06-14 2022-05-12
2022-04-13 2022-03-15 2022-02-15 2021-12-14 2021-11-09 2021-10-14""".split())
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440
for mk in ("MNQ", "ES"):
    X = matrizen(mk); O, C = X["O"], X["C"]; S = len(C); e = X["end"]; tag = X["datum"].strftime("%Y-%m-%d").to_numpy(); wd = X["datum"].dayofweek.to_numpy()
    groesse = set(kalender.NFP) | set(kalender.CPI) | PPI
    EV = {"NFP": np.isin(tag, sorted(kalender.NFP)), "CPI": np.isin(tag, sorted(kalender.CPI)), "PPI": np.isin(tag, sorted(PPI)),
          "Erstantraege (Do, ohne andere Daten)": (wd == 3) & ~np.isin(tag, sorted(groesse))}
    print(f"\n#### {mk}")
    for en_, m_ in EV.items():
        for k in (5, 15):
            mv = C[:, tny(8, 30) + k - 1] - O[:, tny(8, 30)]; ent = np.where(m_ & (mv != 0), tny(8, 30) + k - 1, -1).astype(np.int64); dr = np.where(m_, -np.sign(mv), 0).astype(np.int64)
            for hold, hn in ((0, "bis 16:00"), (60, "60 Min")):
                r = sim(X["PH"], X["PL"], X["P"], ent, dr, e, hold, np.zeros(S), np.zeros(S), X["kost"]); ok = ~np.isnan(r)
                q = [pf(r[ok & (X["per"] == p)]) for p in range(3)]
                print(f"  {en_:38s} {k:2d}-Min-Reaktion faden, {hn:9s} N {ok.sum():3d} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} Summe {np.nansum(r) * X['usd']:+8,.0f} $", flush=True)
