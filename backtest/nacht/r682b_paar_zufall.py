# r682b (nachtraegliche Pruefung, nicht im Vorab): Schwester-Maerkte sind stark korreliert -> "robust auf beiden" entsteht auch ohne Kante, weil dieselben Tage
# beide Maerkte treiben. Faire Gegenprobe: 100x Zufallsrichtung je Tag und Variante, DIESELBE Muenze fuer beide Maerkte (Korrelation bleibt erhalten).
# Wie viele Varianten sind dann auf beiden robust? Echt (r682): Silber/Gold 40, WTI/Brent 23, BTC/ETH 33.
# Aufruf: python3 nacht/r682b_paar_zufall.py MARKT  (speichert Trade-Arrays je Variante)  |  ... auswertung
import sys, pickle, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m82 = {"__name__": "modul"}; exec(open("nacht/r682_kreuz.py").read().rsplit('if __name__ == "__main__":', 1)[0], m82)
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"


def arrays(m):
    D = m82["daten"](m); MO, MH, ML, MC = D["MO"], D["MH"], D["ML"], D["MC"]; ende = 61200 if m in ("BTC", "ETH") else 60900; handel = m82["handel"]
    TBm = [ende if s == 61200 else s for s in m82["TB"]]; zeiten = sorted({s for s in TBm if s is not None and s != ende}, key=lambda s: (s - 64800) % 86400) + [ende]
    T = m82["tagestabelle"](D["ds"], D["de"], D["DAYR"], D["TSR"], MO, MH, ML, MC, zeiten); T["jahr"] = D["JAHR"][T.d.values]; T["wt"] = D["WT"][T.d.values]
    T = T[(T.wt < 5) & (T.jahr >= m82["START"][m])].reset_index(drop=True); a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values; nT = len(T); tag = T.d.values + D["d0"]
    bid = np.zeros(nT, np.int64)
    for q, (_, a0, a1) in enumerate(m82["BL"][m]): bid[(jahr >= a0) & (jahr <= a1)] = q
    kc = lambda s: a if s is None else T[f"k{s}"].values; LS = {}; out = {}
    nm = lambda s: "18:00" if s is None else ("Ende" if s == ende else f"{s // 3600:02d}:{s % 3600 // 60:02d}")
    for i_, j_, l_ in itertools.combinations(range(len(TBm)), 3):
        s0, s1, x = TBm[i_], TBm[j_], TBm[l_]; k0, k1 = kc(s0), kc(s1)
        lang = ((0 if s1 is None else (s1 - 64800) % 86400) - (0 if s0 is None else (s0 - 64800) % 86400)) / 82800.0
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            if (s1, x, st) not in LS:
                e = kc(s1).astype(np.int64); xx = kc(x).astype(np.int64); ok = (e > a) & (xx > e) & np.isfinite(atrv); i = np.flatnonzero(ok); one = np.ones(len(i), np.int64)
                sd = np.nan_to_num(atrv[i]) * st; kk = m82["KOST"][m] * MO[e[i]]; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
                L[i] = handel(e[i], xx[i], one, sd, MO, MH, ML) - kk; S[i] = handel(e[i], xx[i], -one, sd, MO, MH, ML) - kk; LS[(s1, x, st)] = (L, S, ok)
            L, S, ok = LS[(s1, x, st)]
            for k in (0.5, 1.0, 1.5):
                sel = np.flatnonzero(ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang)))
                out[(f"{nm(s0)}-{nm(s1)}", f"{nm(s1)}-{nm(x)}", k, st)] = (tag[sel], L[sel].astype(np.float32), S[sel].astype(np.float32), bid[sel].astype(np.int8), np.sign(r[sel]).astype(np.int8))
    pickle.dump(out, open(SP + f"r682b_{m}.pkl", "wb")); print(m, "Varianten-Arrays", len(out), flush=True)


def robust(net, b):
    if len(net) < 100: return False
    gp = np.bincount(b, weights=np.where(net > 0, net, 0), minlength=5); gl = -np.bincount(b, weights=np.where(net < 0, net, 0), minlength=5)
    return bool(gp.sum() / max(gl.sum(), 1e-12) >= 1.15 and ((gp - gl) > 0).sum() >= 4)


if __name__ == "__main__":
    if sys.argv[1] != "auswertung": arrays(sys.argv[1]); sys.exit()
    rows = []
    for A, B in (("SILBER", "GOLD"), ("ROHOEL", "BRENT"), ("BTC", "ETH")):
        VA = pickle.load(open(SP + f"r682b_{A}.pkl", "rb")); VB = pickle.load(open(SP + f"r682b_{B}.pkl", "rb")); keys = sorted(set(VA) & set(VB))
        def zaehle(rep):
            n = 0
            for vid, kk in enumerate(keys):
                for rich in (1, -1):
                    res = []
                    for V in (VA, VB):
                        tg, L, S, b, sg = V[kk]
                        if rep < 0: lg = (rich * sg) > 0                                                          # echte Richtung (mit/gegen)
                        else: lg = ((tg.astype(np.int64) * 1103515245 + vid * 12345 + rep * 2654435761 + (rich + 1) * 97) >> 9) % 2 == 1   # gleiche Muenze je Tag in A und B
                        res.append(robust(np.where(lg, L, S), b))
                    n += res[0] and res[1]
            return n
        echt = zaehle(-1); Z = np.array([zaehle(r) for r in range(100)])
        rows.append(dict(Paar=f"{A}/{B}", robust_beide_echt=echt, Zufall_Median=int(np.median(Z)), Zufall_95=int(np.quantile(Z, 0.95)), Zufall_Max=int(Z.max()),
                         p=float(np.mean(Z >= echt)), Urteil="ueber Zufall" if np.mean(Z >= echt) < 0.05 else "mit Zufall + Korrelation vereinbar"))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("nacht/r682b_paar_zufall.csv", index=False)
