# r990: Umkehr nach gescheitertem NY-ORB (ORB bis 10:30 ausgestoppt -> Gegenrichtung). Vorab nacht/r990_vorab.json (Commit c391381).
# Aufruf: cd backtest && python3 nacht/r990_orb_umkehr.py
import numpy as np, pandas as pd
from scipy.stats import ttest_1samp
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)

def punkte(O, H, L, k):
    nah, fern = (H[k], L[k]) if H[k] - O[k] < O[k] - L[k] else (L[k], H[k]); return (O[k], nah, fern)

def gehe(O, H, L, C, k0, s0, d, sl, tp, kend):
    """Pfad ab Kerze k0, Stufe s0 (0 = Eroeffnung, 1 = naeheres, 2 = anderes Extrem). Rueckgabe (Ausstiegskurs, Kerze, Stufe, Art)."""
    for k in range(k0, kend):
        P = punkte(O, H, L, k)
        for s in range(s0 if k == k0 else 0, 3):
            p = P[s]
            if d * (p - sl) <= 0: return (p if s == 0 else sl), k, s, "stop"
            if d * (p - tp) >= 0: return (p if s == 0 else tp), k, s, "ziel"
    return O[kend], kend, 0, "zeit"

R_ = {"U1": [], "U2": [], "U3": []}; ZS = []
for zeit, datei, j0, j1, skal in (("NQ 2010-18", "daten/nq_1m_db.parquet", 2010, 2018, True), ("MNQ 2019-26", "daten/mnq_1m_db.parquet", 2019, 2026, False)):
    D = lade(datei); m_ = (D["JAHR"] >= j0) & (D["JAHR"] <= j1); D = vorbereiten({k: v[m_] for k, v in D.items()})
    O_, H_, L_, C_, MI, TAG, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "JAHR")); kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; n_orb = 0
    for tg, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(r) < 300: continue
        w = r[MI[r] < 575]; e5 = r[MI[r] == 575]; ex = r[MI[r] == 955]
        if len(w) >= 4 and len(e5) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
            A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]
            if abs(body) > 0.05 * A:
                n_orb += 1; d = 1 if body > 0 else -1; k0 = int(e5[0]); e = O_[k0]; ke = int(ex[0]); sl0 = e - d * 0.1 * A
                x, ks, ss, art = gehe(O_, H_, L_, C_, k0, 1, d, sl0, e + d * 1.0 * A, ke)
                if art == "stop" and MI[ks] < 630:
                    f = kurs[JAHR[a]] / 20000.0 if skal else 1.0; ein = x                       # Umkehr-Einstieg am Stop-Kurs (bei Luecke Eroeffnung)
                    k1, s1 = (ks, ss + 1) if ss < 2 else (ks + 1, 0)
                    ext = max(H_[r[0]:ks + 1].max(), ein) if d == 1 else min(L_[r[0]:ks + 1].min(), ein)
                    for v, (stp, R) in (("U1", (e, abs(e - ein))), ("U2", (e, abs(e - ein))), ("U3", (ext + d * 0.25, abs(ext + d * 0.25 - ein)))):
                        if R <= 0: continue
                        ziel = ein - d * (0.5 * A if v == "U1" else (1.0 * A if v == "U2" else 2 * R))
                        x2, _, _, _ = gehe(O_, H_, L_, C_, k1, s1, -d, stp, ziel, ke)
                        R_[v].append(dict(zeit=zeit, r=(-d * (x2 - ein) - 1.75 * f) / R))
        sp.append(H_[r].max() - L_[r].min())
    q(f"{zeit}: ORB-Trades {n_orb}, davon bis 10:30 ausgestoppt {sum(1 for x in R_['U1'] if x['zeit'] == zeit)}")
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
q("\nUmkehr nach gescheitertem ORB (Ergebnis je Trade in R nach Kosten):")
ok_all = []
for v, rows in R_.items():
    X = pd.DataFrame(rows); teile = []
    for zeit in ("NQ 2010-18", "MNQ 2019-26"):
        y = X[X.zeit == zeit].r.to_numpy(); teile.append((len(y), pf(y), y.mean(), ttest_1samp(y, 0, alternative="greater").pvalue))
    ok = all(t[1] > 1.15 and t[0] >= 150 for t in teile) and teile[1][2] > 0 and teile[1][3] < 0.05 / 3
    ok_all.append(ok)
    q(f"  {v}: NQ 2010-18 n {teile[0][0]}, PF {teile[0][1]:.2f}, {teile[0][2]:+.3f} R | MNQ 2019-26 n {teile[1][0]}, PF {teile[1][1]:.2f}, {teile[1][2]:+.3f} R, p {teile[1][3]:.4f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
open("nacht/r990_log.txt", "w").write("\n".join(LOG) + "\n")
