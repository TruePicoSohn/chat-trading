# Runde 314 (Nacht-Zyklus 11): AL-BROOKS-PRICE-ACTION (Trading Price Action Trends/Ranges/Reversals) - erstmals getestet.
# Kerzen 5/15 Min (MNQ 09:30-16:00) bzw. 15/60 Min (BTC UTC-Tag). EMA20 der Kerzen (je Sitzung). Einstieg wie bei Brooks per Stop 1 Tick ueber/unter der Signalkerze:
# hier = erste MINUTE der Folgekerze, die das Signalkerzen-Hoch/-Tief durchbricht (Einstieg Schluss dieser Minute, leicht konservativ).
# Setups: H1/L1, H2/L2, H3+/L3+ (Keil-Flagge), H2 nur nach EMA-Beruehrung, Ausbruch-Ruecklauf (Eroeffnungsspanne 6 Kerzen), Trend from the Open, Spike (3 starke Trendkerzen),
# Major Trend Reversal, zweiter Versuch am Sitzungsextrem faden, ii-Ausbruch (zwei Innenstaebe), erste EMA-Luecken-Kerze (20 Kerzen ohne EMA-Kontakt), Final-Flag-Fehlausbruch.
# Jedes Setup "mit" und "gegen". Kreuz und quer wie immer.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
NAMEN = ["H1/L1", "H2/L2", "H3+/L3+ (Keil-Flagge)", "H2/L2 nach EMA-Beruehrung", "Ausbruch-Ruecklauf (6-Kerzen-Spanne)", "Trend from the Open", "Spike (3 starke Trendkerzen)",
         "Major Trend Reversal", "Zweiter Versuch am Sitzungsextrem faden", "ii-Ausbruch", "Erste EMA-Luecken-Kerze", "Final-Flag-Fehlausbruch"]
NP = len(NAMEN)

@numba.njit
def brooks(bO, bH, bL, bC):
    nb = len(bC); sig = np.full(NP, -1); sd = np.zeros(NP, np.int64)       # Signalkerze (Einstieg per Stop in Kerze sig+1) und Richtung
    ema = np.zeros(nb); a = 2.0 / 21.0
    for t in range(nb): ema[t] = bC[t] if t == 0 else ema[t - 1] + a * (bC[t] - ema[t - 1])
    hc = 0; lc = 0; th = bH[0]; tl = bL[0]; in_pb_u = False; in_pb_d = False; touched_u = False; touched_d = False
    above = 0; below = 0; ext_h_n = 0; ext_l_n = 0; sess_h = bH[0]; sess_l = bL[0]; was_up = 0; was_dn = 0; mtr_h = 0.0; mtr_l = 0.0; mtr_u = False; mtr_d = False
    for t in range(1, nb - 1):
        rg = max(bH[t] - bL[t], 1e-9); body = bC[t] - bO[t]
        bull = bC[t] > ema[t] and ema[t] > ema[max(t - 3, 0)]; bear = bC[t] < ema[t] and ema[t] < ema[max(t - 3, 0)]
        # --- H-/L-Zaehler
        if bH[t] > th: th = bH[t]; hc = 0; in_pb_u = False; touched_u = False
        elif bH[t] < bH[t - 1]: in_pb_u = True
        if in_pb_u and bL[t] <= ema[t]: touched_u = True
        if bL[t] < tl: tl = bL[t]; lc = 0; in_pb_d = False; touched_d = False
        elif bL[t] > bL[t - 1]: in_pb_d = True
        if in_pb_d and bH[t] >= ema[t]: touched_d = True
        # Signalkerze = aktuelle Kerze t, wenn sie Teil eines Ruecklaufs ist (Einstieg ueber ihrem Hoch in t+1)
        if bull and in_pb_u and bH[t] < bH[t - 1]:
            n_ = hc + 1
            if n_ == 1 and sig[0] < 0: sig[0] = t; sd[0] = 1
            if n_ == 2 and sig[1] < 0: sig[1] = t; sd[1] = 1
            if n_ >= 3 and sig[2] < 0: sig[2] = t; sd[2] = 1
            if n_ == 2 and touched_u and sig[3] < 0: sig[3] = t; sd[3] = 1
        if bear and in_pb_d and bL[t] > bL[t - 1]:
            n_ = lc + 1
            if n_ == 1 and sig[0] < 0: sig[0] = t; sd[0] = -1
            if n_ == 2 and sig[1] < 0: sig[1] = t; sd[1] = -1
            if n_ >= 3 and sig[2] < 0: sig[2] = t; sd[2] = -1
            if n_ == 2 and touched_d and sig[3] < 0: sig[3] = t; sd[3] = -1
        if in_pb_u and bH[t] > bH[t - 1]: hc += 1                          # ein Ausbruchsversuch (H-Kerze) ist passiert
        if in_pb_d and bL[t] < bL[t - 1]: lc += 1
        # --- Ausbruch-Ruecklauf ueber die 6-Kerzen-Eroeffnungsspanne
        if t >= 7 and sig[4] < 0:
            oh = bH[:6].max(); ol = bL[:6].min()
            brk_u = False; brk_d = False
            for q in range(6, t):
                if bC[q] > oh: brk_u = True
                if bC[q] < ol: brk_d = True
            if brk_u and not brk_d and bL[t] > oh and bL[t] < bL[t - 1] and bH[t] < bH[t - 1]: sig[4] = t; sd[4] = 1
            elif brk_d and not brk_u and bH[t] < ol and bH[t] > bH[t - 1] and bL[t] > bL[t - 1]: sig[4] = t; sd[4] = -1
        # --- Trend from the Open: die ersten 5 Kerzen ohne Ruecklauf, Schluss am Extrem
        if t == 4 and sig[5] < 0:
            up = True; dn = True
            for q in range(1, 5):
                if not (bL[q] >= bL[q - 1] and bC[q] > bO[q]): up = False
                if not (bH[q] <= bH[q - 1] and bC[q] < bO[q]): dn = False
            if up: sig[5] = t; sd[5] = 1
            elif dn: sig[5] = t; sd[5] = -1
        # --- Spike: 3 starke Trendkerzen in Folge (Koerper > 60 % der Spanne, Schluss im aeusseren Viertel)
        if t >= 2 and sig[6] < 0:
            s_u = True; s_d = True
            for q in range(t - 2, t + 1):
                r_ = max(bH[q] - bL[q], 1e-9); b_ = bC[q] - bO[q]
                if not (b_ > 0.6 * r_ and bC[q] > bH[q] - 0.25 * r_): s_u = False
                if not (-b_ > 0.6 * r_ and bC[q] < bL[q] + 0.25 * r_): s_d = False
            if s_u: sig[6] = t; sd[6] = 1
            elif s_d: sig[6] = t; sd[6] = -1
        # --- Major Trend Reversal: >= 20 Kerzen ueber EMA, Bruch unter EMA, dann tieferes Hoch -> short (spiegelbildlich)
        if bC[t] > ema[t]: above += 1; below = 0
        else: below += 1; above = 0
        if above >= 20: was_up = 1; mtr_h = max(mtr_h, bH[t])
        if below >= 20: was_dn = 1; mtr_l = bL[t] if mtr_l == 0 else min(mtr_l, bL[t])
        if was_up == 1 and bC[t] < ema[t]: mtr_u = True
        if was_dn == 1 and bC[t] > ema[t]: mtr_d = True
        if sig[7] < 0:
            if mtr_u and bH[t] < mtr_h and bH[t] < bH[t - 1] and bC[t] < bO[t] and bH[t - 1] >= ema[t - 1]: sig[7] = t; sd[7] = -1
            elif mtr_d and bL[t] > mtr_l and bL[t] > bL[t - 1] and bC[t] > bO[t] and bL[t - 1] <= ema[t - 1]: sig[7] = t; sd[7] = 1
        # --- Zweiter Versuch am Sitzungsextrem: zweites neues Sitzungshoch, Kerze schliesst in der unteren Haelfte -> short
        if bH[t] > sess_h:
            ext_h_n += 1; sess_h = bH[t]
            if ext_h_n >= 2 and t >= 6 and bC[t] < bL[t] + 0.5 * rg and sig[8] < 0: sig[8] = t; sd[8] = -1
        if bL[t] < sess_l:
            ext_l_n += 1; sess_l = bL[t]
            if ext_l_n >= 2 and t >= 6 and bC[t] > bH[t] - 0.5 * rg and sig[8] < 0: sig[8] = t; sd[8] = 1
        # --- ii: zwei Innenstaebe in Folge -> Ausbruch in Trendrichtung (EMA)
        if t >= 2 and sig[9] < 0 and bH[t] <= bH[t - 1] and bL[t] >= bL[t - 1] and bH[t - 1] <= bH[t - 2] and bL[t - 1] >= bL[t - 2]:
            sig[9] = t; sd[9] = 1 if bC[t] >= ema[t] else -1
        # --- erste EMA-Luecken-Kerze: >= 20 Kerzen ohne EMA-Kontakt, dann Beruehrung -> mit dem Trend
        if t >= 21 and sig[10] < 0:
            ok_u = True; ok_d = True
            for q in range(t - 20, t):
                if bL[q] <= ema[q]: ok_u = False
                if bH[q] >= ema[q]: ok_d = False
            if ok_u and bL[t] <= ema[t]: sig[10] = t; sd[10] = 1
            elif ok_d and bH[t] >= ema[t]: sig[10] = t; sd[10] = -1
        # --- Final Flag: nach >= 30 Kerzen Trend eine 3-6-Kerzen-Seitwaertsflagge, Ausbruch scheitert -> gegen
        if t >= 36 and sig[11] < 0:
            for w in range(3, 7):
                fh = bH[t - w:t].max(); fl = bL[t - w:t].min()
                if (fh - fl) < 1.5 * (bH[t - 30:t - w].max() - bL[t - 30:t - w].min()) / 6:
                    if above >= 30 and bH[t] > fh and bC[t] < fh: sig[11] = t; sd[11] = -1; break
                    if below >= 30 and bL[t] < fl and bC[t] > fl: sig[11] = t; sd[11] = 1; break
    return sig, sd

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; T = {}
    lo, e = (X["r0"], X["end"]) if X["raster"] == "ny" else (0, X["end"])
    kk = (5, 15) if X["mk"] == "MNQ" else (15, 60)
    j = np.arange(M)[None, :]
    for k in kk:
        nb = (e - 30 - lo) // k; idx = lo + np.arange(nb) * k; st = np.arange(0, nb * k, k)
        bO = O[:, idx]; bC = C[:, idx + k - 1]; bH = np.maximum.reduceat(H[:, lo:lo + nb * k], st, axis=1); bL = np.minimum.reduceat(L[:, lo:lo + nb * k], st, axis=1)
        SG = np.full((S, NP), -1); SD = np.zeros((S, NP), int)
        for s in range(S): SG[s], SD[s] = brooks(bO[s], bH[s], bL[s], bC[s])
        for p_, nm in enumerate(NAMEN):
            sg = SG[:, p_]; d = SD[:, p_]; has = sg >= 0
            nxt0 = lo + (np.maximum(sg, 0) + 1) * k; nxt1 = nxt0 + k                      # Minuten der Folgekerze
            sh = bH[np.arange(S), np.maximum(sg, 0)]; sl = bL[np.arange(S), np.maximum(sg, 0)]
            trig = np.where((d > 0)[:, None], H > sh[:, None], L < sl[:, None]) & (j >= nxt0[:, None]) & (j < nxt1[:, None])
            ein = np.where(has & trig.any(1), trig.argmax(1), -1)
            T[f"Brooks {nm} {k}m -> mit"] = (ein, np.where(ein >= 0, d, 0)); T[f"Brooks {nm} {k}m -> gegen"] = (ein, np.where(ein >= 0, -d, 0))
    return T

if __name__ == "__main__":
    lauf("r314", ("MNQ", "BTC"), setups, seed=314)
