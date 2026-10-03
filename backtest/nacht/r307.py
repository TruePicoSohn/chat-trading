# Runde 307 (Nacht-Zyklus 4): KLASSISCHE CHARTFORMATIONEN (Bulkowski, Edwards/Magee, Sperandeo) auf 1/5/15/60-Min-Kerzen innerhalb der Sitzung.
# 15 Formationen ueber ZigZag-Wendepunkte (Staerke 2 Kerzen, erst NACH Bestaetigung bekannt -> kein Blick voraus) x 4 Zeitebenen x (mit Signal / gegen Signal).
# Doppel-/Dreifach-Top/-Boden, Kopf-Schulter, steigendes/fallendes Dreieck, symmetrisches Dreieck, Megafon, Keil, Flagge, Strukturbruch (BOS), Charakterwechsel (CHoCH),
# ABC-Ruecksetzer, 2B (Sperandeo), Rechteck, V-Umkehr, Drei Antriebe. Toleranz = 0,25 x mittlere Kerzenspanne bis jetzt (kausal).
# Kreuz und quer: allein, x Tagesfilter (hoehere Zeitebene), x Regime, Paare. MNQ 09:30-16:00, BTC ganzer UTC-Tag. Muenze als Kontrolle.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
NAMEN = ["Doppel-Top/-Boden", "Dreifach-Top/-Boden", "Kopf-Schulter", "Steigendes/fallendes Dreieck", "Symmetrisches Dreieck", "Megafon (faden)", "Keil",
         "Flagge", "Strukturbruch BOS", "Charakterwechsel CHoCH", "ABC-Ruecksetzer kaufen/verkaufen", "2B Fehlausbruch", "Rechteck-Ausbruch", "V-Umkehr", "Drei Antriebe"]
NP = len(NAMEN)

@numba.njit
def muster(bO, bH, bL, bC):
    nb = len(bC); fb = np.full(NP, -1); fd = np.zeros(NP, np.int64)
    pt = np.zeros(200, np.int64); pv = np.zeros(200); pi = np.zeros(200, np.int64); n = 0      # Wendepunkte: Typ (+1 Hoch, -1 Tief), Wert, Kerze
    rsum = 0.0
    for t in range(nb):
        rsum += bH[t] - bL[t]; mr = rsum / (t + 1); tol = 0.25 * mr; c = bC[t]
        # Wendepunkt bei t-2 bestaetigt?
        if t >= 4:
            k = t - 2; typ = 0
            if bH[k] >= bH[k - 1] and bH[k] >= bH[k - 2] and bH[k] > bH[k + 1] and bH[k] > bH[k + 2]: typ = 1
            elif bL[k] <= bL[k - 1] and bL[k] <= bL[k - 2] and bL[k] < bL[k + 1] and bL[k] < bL[k + 2]: typ = -1
            if typ != 0 and n < 199:
                val = bH[k] if typ == 1 else bL[k]
                if n > 0 and pt[n - 1] == typ:                      # gleicher Typ -> extremeren behalten
                    if (typ == 1 and val > pv[n - 1]) or (typ == -1 and val < pv[n - 1]): pv[n - 1] = val; pi[n - 1] = k
                else:
                    pt[n] = typ; pv[n] = val; pi[n] = k; n += 1
                neu = True
            else: neu = False
        else: neu = False
        if n < 4: continue
        # letzte Hochs/Tiefs
        h2 = -1; h1 = -1; h0 = -1; l2 = -1; l1 = -1; l0 = -1
        for q in range(n - 1, -1, -1):
            if pt[q] == 1:
                if h2 < 0: h2 = q
                elif h1 < 0: h1 = q
                elif h0 < 0: h0 = q
            else:
                if l2 < 0: l2 = q
                elif l1 < 0: l1 = q
                elif l0 < 0: l0 = q
            if h0 >= 0 and l0 >= 0: break
        if h1 < 0 or l1 < 0: continue
        H1 = pv[h1]; H2 = pv[h2]; L1 = pv[l1]; L2 = pv[l2]
        def_ = 0
        # 0 Doppel-Top/-Boden: zwei Hochs gleich, Bruch des Tiefs dazwischen
        if fb[0] < 0:
            if abs(H1 - H2) < tol and l2 > h1 and c < L2: fb[0] = t; fd[0] = -1
            elif abs(L1 - L2) < tol and h2 > l1 and c > H2: fb[0] = t; fd[0] = 1
        # 1 Dreifach
        if fb[1] < 0 and h0 >= 0 and l0 >= 0:
            H0 = pv[h0]; L0 = pv[l0]
            if max(H0, H1, H2) - min(H0, H1, H2) < tol and c < min(L1, L2): fb[1] = t; fd[1] = -1
            elif max(L0, L1, L2) - min(L0, L1, L2) < tol and c > max(H1, H2): fb[1] = t; fd[1] = 1
        # 2 Kopf-Schulter
        if fb[2] < 0 and h0 >= 0 and l0 >= 0:
            H0 = pv[h0]; L0 = pv[l0]
            if H1 > max(H0, H2) + tol and abs(H0 - H2) < 2 * tol and c < min(L1, L2): fb[2] = t; fd[2] = -1
            elif L1 < min(L0, L2) - tol and abs(L0 - L2) < 2 * tol and c > max(H1, H2): fb[2] = t; fd[2] = 1
        # 3 steigendes / fallendes Dreieck
        if fb[3] < 0:
            if abs(H1 - H2) < tol and L2 > L1 + tol and c > max(H1, H2) + 0.1 * tol: fb[3] = t; fd[3] = 1
            elif abs(L1 - L2) < tol and H2 < H1 - tol and c < min(L1, L2) - 0.1 * tol: fb[3] = t; fd[3] = -1
        # 4 symmetrisch
        if fb[4] < 0 and H2 < H1 - tol and L2 > L1 + tol:
            if c > H2: fb[4] = t; fd[4] = 1
            elif c < L2: fb[4] = t; fd[4] = -1
        # 5 Megafon faden (bei Bestaetigung des neuesten Wendepunkts)
        if fb[5] < 0 and neu and H2 > H1 + tol and L2 < L1 - tol:
            fb[5] = t; fd[5] = -pt[n - 1]
        # 6 Keil: steigend (beide hoeher, Tiefs steigen schneller) -> short bei Bruch L2; fallend spiegelbildlich
        if fb[6] < 0:
            if H2 > H1 and L2 > L1 and (L2 - L1) > (H2 - H1) + tol and c < L2: fb[6] = t; fd[6] = -1
            elif H2 < H1 and L2 < L1 and (H1 - H2) > (L1 - L2) + tol and c > H2: fb[6] = t; fd[6] = 1
        # 7 Flagge: Impuls > 4 x mittlere Spanne, Ruecksetzer < 50 %, Ausbruch ueber Impulshoch
        if fb[7] < 0:
            if pi[h2] > pi[l2] and H2 - L2 > 4 * mr:
                lo = bL[pi[h2]:t + 1].min()
                if lo > H2 - 0.5 * (H2 - L2) and c > H2 and t - pi[h2] <= 3 * (pi[h2] - pi[l2]) and t > pi[h2] + 1: fb[7] = t; fd[7] = 1
            if fb[7] < 0 and pi[l2] > pi[h2] and H2 - L2 > 4 * mr:
                hi = bH[pi[l2]:t + 1].max()
                if hi < L2 + 0.5 * (H2 - L2) and c < L2 and t - pi[l2] <= 3 * (pi[l2] - pi[h2]) and t > pi[l2] + 1: fb[7] = t; fd[7] = -1
        # 8 BOS: Aufwaertsstruktur (HH, HL) und Schluss ueber H2 -> long; spiegelbildlich
        if fb[8] < 0:
            if H2 > H1 and L2 > L1 and c > H2 + 0.1 * tol: fb[8] = t; fd[8] = 1
            elif H2 < H1 and L2 < L1 and c < L2 - 0.1 * tol: fb[8] = t; fd[8] = -1
        # 9 CHoCH: Aufwaertsstruktur und Schluss unter L2 -> short; spiegelbildlich
        if fb[9] < 0:
            if H2 > H1 and L2 > L1 and c < L2 - 0.1 * tol: fb[9] = t; fd[9] = -1
            elif H2 < H1 and L2 < L1 and c > H2 + 0.1 * tol: fb[9] = t; fd[9] = 1
        # 10 ABC: neuester Wendepunkt ist Tief L2 nach Impuls L1->H2, Ruecksetzer 38-62 % -> long bei Bestaetigung
        if fb[10] < 0 and neu:
            if pt[n - 1] == -1 and pi[h2] > pi[l1] and H2 - L1 > 3 * mr:
                rt = (H2 - L2) / (H2 - L1)
                if 0.38 <= rt <= 0.62: fb[10] = t; fd[10] = 1
            elif pt[n - 1] == 1 and pi[l2] > pi[h1] and H1 - L2 > 3 * mr:
                rt = (H2 - L2) / (H1 - L2)
                if 0.38 <= rt <= 0.62: fb[10] = t; fd[10] = -1
        # 11 2B: neues Hoch knapp ueber altem, Schluss wieder darunter -> short
        if fb[11] < 0:
            if H2 > H1 and H2 - H1 < 2 * tol and pi[h2] > pi[l2] and c < H1: fb[11] = t; fd[11] = -1
            elif L2 < L1 and L1 - L2 < 2 * tol and pi[l2] > pi[h2] and c > L1: fb[11] = t; fd[11] = 1
        # 12 Rechteck: Hochs und Tiefs je gleich, Ausbruch
        if fb[12] < 0 and abs(H1 - H2) < tol and abs(L1 - L2) < tol and (max(H1, H2) - min(L1, L2)) > 2 * mr:
            if c > max(H1, H2) + 0.1 * tol: fb[12] = t; fd[12] = 1
            elif c < min(L1, L2) - 0.1 * tol: fb[12] = t; fd[12] = -1
        # 13 V-Umkehr: in den letzten 12 Kerzen Fall > 5 x Spanne und schon 60 % zurueck
        if fb[13] < 0 and t >= 12:
            hh = bH[t - 12:t + 1].max(); ll = bL[t - 12:t + 1].min()
            ih = t - 12 + np.argmax(bH[t - 12:t + 1]); il = t - 12 + np.argmin(bL[t - 12:t + 1])
            if hh - ll > 5 * mr:
                if il > ih and c > ll + 0.6 * (hh - ll): fb[13] = t; fd[13] = 1
                elif ih > il and c < hh - 0.6 * (hh - ll): fb[13] = t; fd[13] = -1
        # 14 Drei Antriebe: drei steigende Hochs (bei Bestaetigung des dritten) -> short; spiegelbildlich
        if fb[14] < 0 and neu and h0 >= 0 and l0 >= 0:
            if pt[n - 1] == 1 and pv[h0] < H1 < H2: fb[14] = t; fd[14] = -1
            elif pt[n - 1] == -1 and pv[l0] > L1 > L2: fb[14] = t; fd[14] = 1
    return fb, fd

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; T = {}
    lo, e = (X["r0"], X["end"]) if X["raster"] == "ny" else (0, X["end"])
    for k in (1, 5, 15, 60):
        nb = (e - 30 - lo) // k
        idx = lo + np.arange(nb) * k
        bO = O[:, idx]; bC = C[:, idx + k - 1]
        bH = np.maximum.reduceat(H[:, lo:lo + nb * k], np.arange(0, nb * k, k), axis=1); bL = np.minimum.reduceat(L[:, lo:lo + nb * k], np.arange(0, nb * k, k), axis=1)
        FB = np.full((S, NP), -1); FD = np.zeros((S, NP), int)
        for s in range(S): FB[s], FD[s] = muster(bO[s], bH[s], bL[s], bC[s])
        for p_, nm in enumerate(NAMEN):
            ent = np.where(FB[:, p_] >= 0, lo + (FB[:, p_] + 1) * k - 1, -1)
            T[f"{nm} {k}m -> mit"] = (ent, FD[:, p_]); T[f"{nm} {k}m -> gegen"] = (ent, -FD[:, p_])
    return T

if __name__ == "__main__":
    lauf("r307", ("MNQ", "BTC"), setups, seed=307)
