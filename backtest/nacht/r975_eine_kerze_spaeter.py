# r975: Eine-Kerze-spaeter-Test (Kern A, Kern B, ORB 5 Min alle Tage / nur EFF-Tage). Vorab nacht/r975_vorab.json (Commit a517247).
# Aufruf: cd backtest && python3 nacht/r975_eine_kerze_spaeter.py
import numpy as np, pandas as pd, numba
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
s70 = open("nacht/r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
# kand() mit Verzoegerung DL (Kerzen): A-Einstieg j+1+DL, B-Einstieg Ausbruchskerze+DL zur Eroeffnung; Stop/Ziel-Niveaus unveraendert
src = open("nacht/r803_ict_kern.py").read(); src = src[src.index("def kand(D, P, skal):"):src.index("# ------------------------------------------------------------------ Regeln")]
a0 = "res = None; k0 = j + 1; e = O[j + 1]; pe = None; tp = C[j] + d * 2 * R"; b0 = "sl = lv - d * RB; tp = lv + d * 2 * RB; k0 = k"
assert src.count(a0) == 1 and src.count(b0) == 1
src = src.replace("def kand(D, P, skal):", "def kand_dl(D, P, skal, DL):").replace(a0, "res = None; k0 = j + 1 + DL; e = O[min(j + 1 + DL, b - 1)]; pe = None; tp = C[j] + d * 2 * R")
src = src.replace(b0, b0 + "\n                if DL: k0 = k + DL; e = O[min(k0, b - 1)]; pe = None")
exec(src)
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
EP = pd.Timestamp("2000-01-01")
def orb(D, datei, skal, DL):
    O_, H_, L_, C_, MI, TAG, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "JAHR"))
    kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    P = pd.read_parquet(datei, columns=["t", "v", "o", "c"]); ny = pd.to_datetime(P.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mm = ny.hour * 60 + ny.minute; s5 = (mm >= 570) & (mm < 575); g5 = P[s5].groupby(ny[s5].normalize()).agg(v=("v", "sum"), o=("o", "first"), c=("c", "last"), n_=("v", "size")); g5 = g5[g5.n_ >= 4]
    eff = (g5.c - g5.o).abs() / g5.v; effr = eff / eff.rolling(20, min_periods=15).mean().shift(1)
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; Z = []
    for tg, a, b in zip(u, st, en):                                     # wie r972; DL > 0: Einstieg zur Eroeffnung von 09:35+DL, Niveaus vom Signal
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(r) < 300: continue
        w = r[MI[r] < 575]; e5 = r[MI[r] == 575 + DL]; e0 = r[MI[r] == 575]; ex = r[MI[r] == 955]
        if len(w) >= 4 and len(e5) and len(e0) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
            A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]
            if abs(body) > 0.05 * A:
                d = 1 if body > 0 else -1; s = O_[e0[0]]; R = 0.1 * A; sl, tp = s - d * R, s + d * 10 * R; e = O_[e5[0]]
                if d * (e - sl) <= 0 or d * (tp - e) <= 0: x = e                  # schon jenseits Stop/Ziel -> sofort raus
                else: x, _, _, _ = walk(O_, H_, L_, C_, e5[0], 1, d, e, sl, tp, ex[0])
                f = kurs[JAHR[a]] / 20000.0 if skal else 1.0
                Z.append(dict(tag=int(tg), jahr=int(JAHR[a]), bot="ORB", usd1=(d * (x - e) - 1.75 * f) / f * 2.0, eff=effr.get(EP + pd.Timedelta(days=int(tg)), np.nan)))
        sp.append(H_[r].max() - L_[r].min())
    return pd.DataFrame(Z)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
ERG = {}
for zeit, datei, j0, j1, skal in (("NQ 2010-18", "daten/nq_1m_db.parquet", 2010, 2018, True), ("MNQ 2019-26", "daten/mnq_1m_db.parquet", 2019, 2026, False)):
    D = lade(datei); m_ = (D["JAHR"] >= j0) & (D["JAHR"] <= j1); D = vorbereiten({k: v[m_] for k, v in D.items()})
    T0 = kand(D, BASIS, skal); X0 = kand_dl(D, BASIS, skal, 0)
    assert len(T0) == len(X0) and np.allclose(T0.pkt.to_numpy(), X0.pkt.to_numpy()), "Selbsttest kand_dl(0) != kand"
    q(f"\n{zeit}: Selbsttest Verzoegerung 0 = kand() ok ({len(T0)} Kern-Trades)")
    X1 = kand_dl(D, BASIS, skal, 1); O0 = orb(D, datei, skal, 0); O1 = orb(D, datei, skal, 1)
    for nm, a, b in (("Kern A", X0[X0.bot == "A"].usd1, X1[X1.bot == "A"].usd1), ("Kern B", X0[X0.bot == "B"].usd1, X1[X1.bot == "B"].usd1),
                     ("ORB alle Tage", O0.usd1, O1.usd1), ("ORB nur EFF-Tage", O0[O0.eff > 1].usd1, O1[O1.eff > 1].usd1)):
        ERG[(zeit, nm)] = (pf(b.to_numpy()), b.sum() / max(a.sum(), 1e-9))
        q(f"  {nm:17s} | ohne: n {len(a):4d}, PF {pf(a.to_numpy()):.2f}, Summe {a.sum():+9,.0f} $ ({a.mean():+6.1f} $/Trade) | 1 Kerze spaeter: n {len(b):4d}, PF {pf(b.to_numpy()):.2f}, "
          f"Summe {b.sum():+9,.0f} $ ({b.mean():+6.1f} $/Trade) = {b.sum() / a.sum():.0%}")
q("\nErgebnis (vorab: PF > 1,10 UND >= 50 % der Summe in beiden Zeitraeumen; Kollaps = PF < 1,0):")
for nm in ("Kern A", "Kern B", "ORB alle Tage", "ORB nur EFF-Tage"):
    w = [ERG[(z, nm)] for z in ("NQ 2010-18", "MNQ 2019-26")]
    q(f"  {nm:17s} -> {'BESTANDEN' if all(p > 1.10 and r >= 0.5 for p, r in w) else ('KOLLAPS' if any(p < 1.0 for p, r in w) else 'nicht bestanden')}")
open("nacht/r975_log.txt", "w").write("\n".join(LOG) + "\n")
