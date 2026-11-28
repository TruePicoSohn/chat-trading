# r723: Nutzer: "mit 1 % anfangen, Risiko waechst mit der Kontogroesse und umgekehrt". Varianten VOR dem Lauf festgelegt (keine Suche):
#  F1  fest 1 % vom Konto            F2  fest 2 % vom Konto
#  S   Stufen (Nutzer-Idee): 1 % am Start, +0,25 % je +25 % ueber Start (max 2 %); unter 90 % vom Start 0,75 %, unter 80 % 0,5 %
#  W   gleitend: Risiko % = 1 % x Konto/Start, begrenzt 0,5-2 %
#  D   Rueckgang-Bremse: 2 %, ab 10 % unter Hoechststand 1 %, ab 20 % darunter 0,5 %
#  SD  Stufen S, aber halbiert solange das Konto mehr als 15 % unter dem Hoechststand ist
# Trades: V2 (r667) auf MNQ-Minuten 2021-2026 in R (Punkte/Stop). Tagessperre wie EA: geschlossener Tagesverlust >= 1 Trade-Risiko.
# Ohne Lot-Rundung (grosses Konto). Auswertung: echte Reihenfolge 2021-26 und 2024-26 + Block-Bootstrap (20 Handelstage) 12 und 36 Monate.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
D = m67["lade"]("daten/mnq_1m_db.parquet")
V2, _ = m67["trades"](D, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
V2 = V2.sort_values(["tag", "j_ein"]).reset_index(drop=True); V2["datum"] = pd.Timestamp("2000-01-01") + pd.to_timedelta(V2.tag.astype(int), unit="D")
V2["r"] = V2.pkt / V2.R
tage = pd.bdate_range(V2.datum.min(), V2.datum.max()); idx = {d: i for i, d in enumerate(tage)}
TL = [[] for _ in tage]
for r in V2.itertuples(): TL[idx[r.datum]].append((r.j_ein, r.j_aus, r.r))

def prozent(art, eq, start, spitze):
    x = eq / start; dd = 1 - eq / spitze
    if art == "F1": return 1.0
    if art == "F2": return 2.0
    if art in ("S", "SD"):
        p = min(2.0, 1.0 + 0.25 * np.floor((x - 1) / 0.25)) if x >= 1 else (0.5 if x < 0.8 else 0.75 if x < 0.9 else 1.0)
        return p / 2 if art == "SD" and dd > 0.15 else p
    if art == "W": return float(np.clip(1.0 * x, 0.5, 2.0))
    if art == "D": return 2.0 if dd < 0.10 else (1.0 if dd < 0.20 else 0.5)

def pfad(tag_idx, art, start=1.0):
    eq = start; spitze = start; maxdd = 0.0
    for t in tag_idx:
        tag0 = eq; geschl = []; offen_bis = -1
        for je, ja, r in TL[t]:
            zu = sum(u for a, u in geschl if a <= je)
            p = prozent(art, eq, start, spitze)
            if zu <= -p / 100 * tag0 or je < offen_bis: continue
            u = eq * p / 100 * r; eq += u; geschl.append((ja, u)); offen_bis = ja
            spitze = max(spitze, eq); maxdd = max(maxdd, 1 - eq / spitze)
    return eq, maxdd

ARTEN = ["F1", "F2", "S", "W", "D", "SD"]
print(f"Trades 2021-{V2.datum.max().date()}: {len(V2)} Signale, R je Trade Mittel {V2.r.mean():+.3f}")
for nm, ab in (("2021-2026 echte Reihenfolge", "2021-01-01"), ("2024-2026 echte Reihenfolge", "2024-01-01")):
    ti = [i for i, d in enumerate(tage) if d >= pd.Timestamp(ab)]
    print(f"\n{nm}:")
    for a in ARTEN:
        e, dd = pfad(ti, a); print(f"  {a:3s}: Konto x{e:6.2f} ({100*(e-1):+7.0f} %) | groesster Rueckgang {100*dd:4.1f} %")
rng = np.random.default_rng(723); N = 4000
for monate, L in ((12, 252), (36, 756)):
    starts = [rng.integers(0, len(tage) - 20, size=L // 20 + 1) for _ in range(N)]
    ti_all = [((s[:, None] + np.arange(20)[None, :]).ravel()[:L]) for s in starts]
    print(f"\nBOOTSTRAP {monate} Monate ({N} Pfade, gleiche Pfade fuer alle Varianten):")
    for a in ARTEN:
        R = np.array([pfad(ti, a) for ti in ti_all]); E, DD = R[:, 0], R[:, 1]
        print(f"  {a:3s}: Median x{np.median(E):5.2f} | schlechteste 5 % x{np.quantile(E, .05):5.2f} | beste 5 % x{np.quantile(E, .95):6.2f} | "
              f"Verlust {100*(E<1).mean():4.1f} % | Rueckgang Median {100*np.median(DD):4.1f} % | Rueckgang >30 %: {100*(DD>0.30).mean():4.1f} % | "
              f"Median-Gewinn / Median-Rueckgang {(np.median(E)-1)/np.median(DD):5.1f}")
