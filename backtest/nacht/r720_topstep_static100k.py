# r720: Topstep Labs 100K Static (199 $ einmalig): Ziel 8.000 $, statische Verlustgrenze 4.000 $, Tagesverlust 2.000 $, Konsistenz 55 %
# (bester Tag <= 55 % des Gewinns), 90 Tage (~63 Handelstage). Danach XFA: 4.000 $ statisch bis zur 1. Auszahlung.
# Tagesergebnisse 2021-2026 aus r707 (Kern V2 auf MNQ-Minuten mit Tagessperre, Gold ALT+NEU GNF), Block-Bootstrap 20 Tage. Beschreibend.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r707_portfolio.py").read().split('\nif __name__ == "__main__":')[0], m)
K = m["mnq_v2"](); G = m["gold"](); G = G[G.datum >= "2021-01-01"]
tage = pd.bdate_range("2021-01-04", min(K.datum.max(), G.datum.max()))
k3 = K.groupby("datum").usd.sum().reindex(tage, fill_value=0.0).values          # 3 MNQ
g1 = G.groupby("datum").usd.sum().reindex(tage, fill_value=0.0).values          # ALT 1 MGC + NEU 1 MGC
rng = np.random.default_rng(720); N = 20000
def bahn(L):
    st = rng.integers(0, len(tage) - 20, size=L // 20 + 2); return (st[:, None] + np.arange(20)[None, :]).ravel()[:L]
print("Kombination                 | Combine bestanden | Tage bis Ziel (Median) | geplatzt | abgelaufen | XFA: +4.000 vor -4.000 (6 Mon.)")
for nmnq in (3, 5, 7, 10):
    for gm in (0, 1, 2):
        d = k3 * nmnq / 3.0 + g1 * gm
        ok = 0; tg = []; platz = 0; ab = 0; xfa = 0
        for _ in range(N):
            x = np.maximum(d[bahn(63)], -2000.0); kum = np.cumsum(x); erg = "ab"
            for t in range(63):
                if kum[t] <= -4000: erg = "platz"; break
                if kum[t] >= 8000 and x[:t + 1].max() <= 0.55 * kum[t]: erg = "ok"; tg.append(t + 1); break
            if erg == "ok":
                ok += 1; y = np.cumsum(np.maximum(d[bahn(126)], -2000.0))
                hi = np.flatnonzero(y >= 4000); lo = np.flatnonzero(y <= -4000)
                xfa += int(len(hi) and (not len(lo) or hi[0] < lo[0]))
            elif erg == "platz": platz += 1
            else: ab += 1
        print(f"{nmnq:2d} MNQ + {gm} x (ALT+NEU MGC) | {100 * ok / N:5.1f} %           | {np.median(tg) if tg else np.nan:5.0f}                  | {100 * platz / N:5.1f} %  | {100 * ab / N:5.1f} %    | {100 * xfa / max(ok, 1):5.1f} %")
