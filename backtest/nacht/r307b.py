# Runde 307b: Robustheit BTC "Charakterwechsel CHoCH 60m -> mit, 1 Tag halten" (einziger auffaelliger Einzelkandidat aus r307).
# Nachbarn: Kerzen 30/45/60/90/120 Min, Haltedauer 12/24/48 Std, Kosten 8/20 Bp, je Jahr, 500 Muenz-Ziehungen auf denselben Einstiegen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
exec(open("nacht/r307.py").read().split("def setups(X):")[0].split("from rahmen304 import *")[1])
X = matrizen("BTC"); O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; Pf, PHf, PLf = X["P"].ravel(), X["PH"].ravel(), X["PL"].ravel()
rng = np.random.default_rng(7); pi_ = NAMEN.index("Charakterwechsel CHoCH")
def sig(k):
    nb = (M - 30) // k; idx = np.arange(nb) * k
    bO = O[:, idx]; bC = C[:, idx + k - 1]; bH = np.maximum.reduceat(H[:, :nb * k], np.arange(0, nb * k, k), axis=1); bL = np.minimum.reduceat(L[:, :nb * k], np.arange(0, nb * k, k), axis=1)
    fb = np.full(S, -1); fd = np.zeros(S, int)
    for s in range(S):
        a_, b_ = muster(bO[s], bH[s], bL[s], bC[s]); fb[s], fd[s] = a_[pi_], b_[pi_]
    ent = np.where(fb >= 0, (fb + 1) * k - 1, -1); return np.where(ent >= 0, np.arange(S) * M + ent, -1), fd
for k in (30, 45, 60, 90, 120):
    ef, dr = sig(k)
    for hold in (720, 1440, 2880):
        for kost in (8.0, 20.0):
            r = sim_flach(PHf, PLf, Pf, ef, dr, hold, np.zeros(S), kost); ok = ~np.isnan(r)
            q = [pf(r[ok & (X["per"] == p)]) for p in range(3)]
            if hold == 1440 and kost == 8.0:
                mz = []
                for _ in range(500):
                    d2 = np.where(dr != 0, rng.choice(np.array([-1, 1]), S), 0); r2 = sim_flach(PHf, PLf, Pf, ef, d2, hold, np.zeros(S), kost); mz.append(pf(r2[~np.isnan(r2)]))
                gesamt = pf(r[ok]); extra = f" | gesamt {gesamt:.2f}, Muenze 95 %-Quantil {np.quantile(mz, 0.95):.2f}, p = {np.mean(np.array(mz) >= gesamt):.3f}"
                jahre = " ".join(f"{y}:{pf(r[ok & (X['jahr'] == y)]):.2f}" for y in range(2021, 2027))
            else: extra = ""; jahre = ""
            print(f"{k:4d}m halten {hold // 60:3d}h Kosten {kost:4.0f} Bp | N {ok.sum():4d} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} long-Anteil {np.mean(dr[ok] > 0):.0%}{extra} {jahre}", flush=True)
