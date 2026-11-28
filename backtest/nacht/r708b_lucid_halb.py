# r708b: LucidFlex 150K mit halber Groesse (3,5 MNQ + 1+1 MGC), 1 Konto, Monte-Carlo 24 Monate (Ergaenzung zu r708).
import sys, pickle; sys.argv = [sys.argv[0]]
src = open("nacht/r708_rentabilitaet.py").read().split('\nif __name__ == "__main__":')[0]; exec(src)
import numpy as np
if __name__ == "__main__":
    tA, kA, _, _ = basis_A(); (tB, kB), (tC, kC) = basis_BC(); out = {}
    for b, t in (("A", tA), ("B", tB), ("C", tC)):
        th = [[(u * 0.5, rk * 0.5) for u, rk in tg] for tg in t]
        key, R = mc_job((b, th, Lucid, "eins", 504, 1000, 7083)); x = np.array([r["netto"] for r in R]); g = np.array([r["geplatzt"] for r in R]); out[b] = x
        print(b, "Lucid halbe Groesse, 24 Monate: Median/Monat", round(np.median(x) / 24), "5 %", round(np.quantile(x, .05) / 24), "95 %", round(np.quantile(x, .95) / 24),
              "P(Verlust)", round(100 * np.mean(x < 0)), "% geplatzt Median", np.median(g))
    pickle.dump(out, open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r708_lucid_halb.pkl", "wb"))
