# Runde 447: ANPASSENDE SCHLUSS-STRATEGIE. r446: Richtung des Schlusseffekts kippt mit dem Regime (2016-21 "mit" = Gamma-Momentum, 2023-26 "gegen" = Umkehr).
#   Walk-Forward waehlt JEDEN MONAT aus ALLEN 120 Varianten (mit UND gegen, Bezug, Einstieg, Mindestbewegung) die beste der letzten 3 bzw. 6 Monate.
#   Daten 2016-2021 (NAS100-Ersatz) + 2021-2026 (MNQ echt) jeweils getrennt. WF-Permutation (1-Min-Renditen je Tag gemischt) p < 0,05.
import sys; _s = open("nacht/r446_schluss_umkehr.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def wf2(D, R, n_mon):
    mon = np.array([d[:7] for d in D]); um = sorted(set(mon)); vs = []; wahl = []
    for i in range(n_mon, len(um)):
        tr = np.isin(mon, um[i - n_mon:i]); te = mon == um[i]; b = None
        for k, v in R.items():
            x = v[tr]; x = x[np.isfinite(x)]
            if len(x) < 5 * n_mon: continue
            p = pf(x)
            if b is None or p > b[0]: b = (p, k)
        if b: x = R[b[1]][te]; vs.append(x[np.isfinite(x)]); wahl.append(b[1][3])
    return np.concatenate(vs), wahl
def perm2(s):
    rng = np.random.default_rng(7000 + s); O2, C2 = mischen(G["O"], G["C"], rng); R = raster(G["D"], O2, C2); return [pf(wf2(G["D"], R, n)[0]) for n in (3, 6)]
if __name__ == "__main__":
    for name, f in (("NAS100-Ersatz 2016..2021", "daten/hist/m1_MNQD.parquet"), ("MNQ echt 2021..2026", "daten/hist/m1_MNQ.parquet")):
        D, O, C = lade(f); R = raster(D, O, C); G.update(D=D, O=O, C=C); jahr = np.array([d[:4] for d in D]); echt = []
        print(f"\n##### {name} #####", flush=True)
        for n in (3, 6):
            v, wahl = wf2(D, R, n); echt.append(pf(v))
            print(f"  WF {n} Monate Training: {len(v)} Trades, PF {pf(v):.3f}, WR {(v > 0).mean():.0%}, {v.mean():+.1f} $/Trade, {v.sum():+.0f} $ | Monate 'gegen' {sum(w == 'gegen' for w in wahl)}/{len(wahl)}", flush=True)
        ordner = f"nacht/r446_perm_adapt_{'nas' if 'NAS' in name else 'mnq'}"; os.makedirs(ordner, exist_ok=True); offen = [k for k in range(100) if not os.path.exists(f"{ordner}/{k}.npy")]
        with mp.Pool(3) as pool:
            for k, r in zip(offen, pool.imap(perm2, offen)): np.save(f"{ordner}/{k}.npy", np.array(r))
        PP = np.array([np.load(f"{ordner}/{k}.npy") for k in range(100)])
        for i, n in enumerate((3, 6)): print(f"  WF-Permutation {n} Monate: echt {echt[i]:.3f} vs Zufall Median {np.median(PP[:, i]):.3f} / 95 % {np.quantile(PP[:, i], 0.95):.3f} -> p = {(np.sum(PP[:, i] >= echt[i]) + 1) / 101:.3f}", flush=True)
