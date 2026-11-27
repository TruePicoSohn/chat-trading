# r673: Nutzer: "aber vielleicht funktioniert es bei BTC und bei anderen Maerkten nicht?" - Auswahl-bereinigter Test (Diagnose, kein neuer Fund):
# Die ganze r671-Landschaft (1.980 Varianten, BTC 2018-2026) 200x mit ZUFALLSRICHTUNG je Trade wiederholen. Vorab festgelegt (hier im Kopf):
#  (1) Anzahl Varianten mit PF >= 1,15, >= 4/5 Bloecken, N >= 100: echt vs. Zufalls-Landschaften -> Anteil Zufall >= echt
#  (2) bester kleinster Block-PF ueber alle Varianten (N >= 100): echt vs. Zufall -> Anteil Zufall >= echt
#  (3) Teilfamilie US-Vormittag (Signal 08:30/09:30 -> 11:00, Handel 11:00 -> 13:30/16:00/17:00, k 1,0/1,5, Stop 0/0,5, mit = 24): Median-PF echt vs. Zufall
#      (nachtraeglich gewaehlt -> nur Info).  Liegen (1) und (2) unter 5 %, ist die BTC-Struktur kaum reines Auswahl-Glueck.
import sys, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r671_btc_zeitstruktur.py").read().rsplit('if __name__ == "__main__":', 1)[0])

if __name__ == "__main__":
    zeiten = sorted({s for s in TB if s is not None and s != 61200}, key=lambda s: (s - 64800) % 86400) + [61200]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T["jahr"] = JAHR_TAG[T.d.values]; T["wt"] = WT_TAG[T.d.values]
    T = T[T.jahr >= 2018].reset_index(drop=True)
    a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values; werk = T.wt.values < 5; nT = len(T)
    bid = np.select([jahr <= 2019, jahr <= 2021, jahr == 2022, jahr <= 2024], [0, 1, 2, 3], 4)
    kcol = lambda s: a if s is None else T[f"k{s}"].values
    LS = {}
    def ls(e_s, x_s, st):
        key = (e_s, x_s, st)
        if key not in LS:
            e = kcol(e_s).astype(np.int64); x = kcol(x_s).astype(np.int64); ok = (e > a) & (x > e) & np.isfinite(atrv) & werk; i = np.flatnonzero(ok)
            sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
            L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
            S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - KOST
            LS[key] = (L, S, ok)
        return LS[key]
    V = []                                        # je Variante: (Ergebnis Long, Ergebnis Short, Block-Index, echte Richtung, Teilfamilie?)
    for i_, j_, l_ in itertools.combinations(range(len(TB)), 3):
        s0, s1, x = TB[i_], TB[j_], TB[l_]; lang = (tsr(s1) - tsr(s0)) / 82800.0; k0, k1 = kcol(s0), kcol(s1)
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            L, S, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                if sel.sum() < 20: continue
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    tf = rich == "mit" and s0 in (30600, 34200) and s1 == 39600 and x in (48600, 57600, 61200) and k in (1.0, 1.5)
                    V.append((L[sel], S[sel], bid[sel], sg * np.sign(r[sel]) > 0, tf))
    print(f"Varianten {len(V)}, davon Teilfamilie {sum(v[4] for v in V)}", flush=True)
    def kennz(net, b):
        gp = np.bincount(b, weights=np.where(net > 0, net, 0), minlength=5); gl = -np.bincount(b, weights=np.where(net < 0, net, 0), minlength=5)
        pf = gp.sum() / max(gl.sum(), 1e-12); bl = gp - gl; mbp = np.min(np.where(gl > 0, gp / np.maximum(gl, 1e-12), np.inf))
        return pf, int((bl > 0).sum()), mbp
    def landschaft(richt):
        n_rob = 0; best = 0.0; tf_pf = []
        for (L, S, b, echt, tf), rr in zip(V, richt):
            net = np.where(rr, L, S); pf, bp, mbp = kennz(net, b)
            if len(net) >= 100:
                best = max(best, mbp if np.isfinite(mbp) else 0.0)
                if pf >= 1.15 and bp >= 4: n_rob += 1
            if tf: tf_pf.append(pf)
        return n_rob, best, float(np.median(tf_pf))
    echt = landschaft([v[3] for v in V]); print(f"ECHT: robust (ohne Placebo-Kriterium) {echt[0]}, bester kleinster Block-PF {echt[1]:.3f}, Teilfamilie Median-PF {echt[2]:.3f}", flush=True)
    rng = np.random.default_rng(673); Z = []
    for n_ in range(200):
        Z.append(landschaft([rng.random(len(v[0])) < 0.5 for v in V]))
        if (n_ + 1) % 50 == 0: print(f"  {n_ + 1} Zufalls-Landschaften fertig", flush=True)
    Z = np.array(Z)
    for i, nm in enumerate(("(1) Anzahl robuster Varianten", "(2) bester kleinster Block-PF", "(3) Teilfamilie Median-PF (nur Info)")):
        print(f"{nm}: echt {echt[i]:.3f} | Zufall Median {np.median(Z[:, i]):.3f}, 95 % {np.quantile(Z[:, i], 0.95):.3f}, Maximum {Z[:, i].max():.3f} | Anteil Zufall >= echt {np.mean(Z[:, i] >= echt[i]):.3f}")
    ok = np.mean(Z[:, 0] >= echt[0]) < 0.05 and np.mean(Z[:, 1] >= echt[1]) < 0.05
    print("URTEIL:", "BTC-Struktur kaum reines Auswahl-Glueck (beide < 5 %)" if ok else "mit Auswahl-Glueck vereinbar")
