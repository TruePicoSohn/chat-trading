# r724 MNQ (Vorab nacht/r724_vorab.json, Commit bf97ba8): V2 gegen M1 (Gewinner ueber Nacht bis 09:25, Stop auf Einstieg), M2 (bis naechster Tag 15:55),
# M3 (Feiertage/Halbtage auslassen). R-Rechnung, eine Position, Tagessperre -1R (geschlossen), Kosten 1,74 Pkt + 0,02 % je Nacht.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
D = m67["lade"]("daten/mnq_1m_db.parquet")
T, _ = m67["trades"](D, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
g = m67["g"]; O, MI, TAG, WT = D["O"], D["MI"], D["TAG"], D["WT"]; ausstieg = g["ausstieg"]
TAG0 = pd.Timestamp("2000-01-01"); KOSTEN = 1.74
# Index je Tag: Ausstiegskerze 15:55 (wie kandidaten) und 09:25
u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; ENDE = {}; FRUEH = {}
for tag, a, b in zip(u, st, en):
    ii = np.arange(a, b); ex = ii[(MI[ii] < 955) & (MI[ii] + 1 >= 955)]; r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
    if len(r): ENDE[int(tag)] = int(ex[0]) + 1 if len(ex) and ex[0] + 1 < b else int(r[-1])
    f = ii[(MI[ii] >= 565) & (MI[ii] < 570)]
    if len(f): FRUEH[int(tag)] = int(f[0])
FT = ("2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-11-26 2021-12-24 2022-01-17 2022-02-21 2022-04-15 2022-05-30 "
      "2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-11-25 2022-12-26 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-03 2023-07-04 "
      "2023-09-04 2023-11-23 2023-11-24 2023-12-25 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-03 2024-07-04 2024-09-02 2024-11-28 "
      "2024-11-29 2024-12-24 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-03 2025-07-04 2025-09-01 2025-11-27 2025-11-28 2025-12-24 "
      "2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-11-27 2026-12-24").split()
FEIER = {(pd.Timestamp(x) - TAG0).days for x in FT}

def variante(art):
    rows = []
    for r in T.itertuples():
        tag = int(r.tag); ja = int(r.j_aus); p = r.pkt; nacht = 0
        if art == "M3" and tag in FEIER: continue
        if art in ("M1", "M2") and ja == ENDE.get(tag) and WT[r.j_ein] <= 3 and (tag + 1) in ENDE:
            roh = p + KOSTEN; e = O[ja] - r.d * roh
            if roh > 0:
                ziel = FRUEH.get(tag + 1) if art == "M1" else ENDE[tag + 1]
                if ziel is not None and ziel > ja:
                    tp = e + r.d * 2.0 * r.R
                    p2, k2 = ausstieg(ja, e, r.d, e, tp, ziel)            # Stop auf Einstieg ab 15:55
                    if np.isfinite(p2): p = p2 - KOSTEN - 0.0002 * O[ja]; ja = int(k2); nacht = 1
        rows.append(dict(tag=tag, j_ein=int(r.j_ein), j_aus=ja, r=p / r.R, nacht=nacht, aus_tag=int(TAG[ja])))
    X = pd.DataFrame(rows).sort_values("j_ein")
    out = []; offen_bis = -1; geschl = {}                                  # geschl[tag] = [(j_aus, r)]
    for x in X.itertuples():
        if x.j_ein < offen_bis: continue
        zu = sum(v for j, v in geschl.get(x.tag, []) if j <= x.j_ein)
        if zu <= -1.0: continue
        out.append(x); offen_bis = x.j_aus; geschl.setdefault(x.aus_tag, []).append((x.j_aus, x.r))
    return pd.DataFrame(out)

def kennz(X):
    v = X.r.values; eq = np.cumsum(v); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    return dict(n=len(v), summe=v.sum(), pf=v[v > 0].sum() / -v[v < 0].sum(), dd=dd, nacht=int(X.nacht.sum()))

J24 = (pd.Timestamp("2024-01-01") - TAG0).days
res = {}
for art in ("V2", "M1", "M2", "M3"):
    X = variante(art); res[art] = {nm: kennz(X[m(X.tag)]) for nm, m in (("Entw", lambda t: t < J24), ("Test", lambda t: t >= J24))}
print(f"Daten bis {(TAG0 + pd.Timedelta(days=int(T.tag.max()))).date()}")
for art, z in res.items():
    s = " | ".join(f"{nm}: Trades {k['n']:3d}, Summe {k['summe']:+6.1f} R, PF {k['pf']:.2f}, Rueckgang {k['dd']:4.1f} R, ueber Nacht {k['nacht']:2d}" for nm, k in z.items())
    if art == "V2": print(f"  {art}: {s}")
    else:
        b = res["V2"]; ok = all(z[p]["summe"] > b[p]["summe"] and z[p]["dd"] <= 1.10 * b[p]["dd"] for p in ("Entw", "Test"))
        print(f"  {art}: {s}  -> {'BESTANDEN' if ok else 'nicht bestanden'}")
