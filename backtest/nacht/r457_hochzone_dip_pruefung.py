# Runde 457: NUTZER-STANDARD fuer den r455/r456-Kandidaten "HOCHZONEN-DIP": LONG (NY-Sitzung), wenn Kurs nahe Nachthoch (nacht_hoch_ab < Q) UND nahe Vortageshoch
#   (vortag_hoch_ab < Q) UND ruhige Volatilitaet (vol_verh < Q) UND 5-Min-Ruecksetzer (r5 < Q); Markt naechste Kerze +1 Tick, Stop 4 ATR, Ziel 8 ATR, max 240 Min, 0,5 Pkt.
#   Familie = 81 Nachbarn (Quantile +-5). Lernen 2/3 / Test 1/3 der Tage (Quantil-Schwellen nur aus dem Lernteil); IS-Permutation (Kerzen je Tag gemischt) p < 0,01
#   (bestes der 81 im Lernteil); Walk-Forward (3 Monate Training, monatlich, bestes der 81) + WF-Permutation p < 0,05. N = 100, Zwischenspeicher.
import sys, itertools; _s = open("nacht/r448_genetik_5jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
import multiprocessing as mp
KERN = (10, 28, 73, 13); FAM = [tuple(min(98, max(0, a + b)) for a, b in zip(KERN, dq)) for dq in itertools.product((-5, 0, 5), repeat=4)]
def merk4(B):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag)); a = np.where(atr > 0, atr, np.nan)
    r5 = C - np.r_[np.full(5, np.nan), C[:-5]]; r5[np.r_[np.ones(5, bool), tag[5:] != tag[:-5]]] = np.nan
    vv = atr / rolling_tag(tr_, 60, "mean", tag); nacht = tod < 570
    nh = pd.Series(np.where(nacht, H, np.nan)).groupby(tag).transform("max").to_numpy(); dh = pd.Series(H).groupby(tag).max(); vh = dh.shift(1).reindex(tag).to_numpy()
    X = np.column_stack([np.where(nacht, np.nan, (nh - C) / a), (vh - C) / a, vv, r5 / a]); return X, atr
def fam_erg(B, X, atr, lern_bis):
    O, H, L, C = B["O"], B["H"], B["L"], B["C"]; tag = B["tag"].astype(np.int64); Q = np.nanquantile(X[tag < lern_bis], np.arange(1, 100) / 100, axis=0).T; out = []
    for q in FAM:
        m = np.ones(len(C), bool)
        for f in range(4): m &= X[:, f] < Q[f, q[f]]
        r, t = sim2(O, H, L, C, tag, np.where(m, 1, 0).astype(np.int64), atr * 4.0, atr * 8.0, 240, TK, 0.5); out.append((r * 2.0, t))
    return out
def auswertung(B, E, lern_bis, monat_tag):
    bestL = max(pf(r[t < lern_bis]) for r, t in E); um = sorted(set(monat_tag)); vs = []
    for i in range(3, len(um)):
        trn = np.flatnonzero(np.isin(monat_tag, um[i - 3:i])); te = np.flatnonzero(monat_tag == um[i]); b = None
        for k, (r, t) in enumerate(E):
            x = r[np.isin(t, trn)]
            if len(x) < 10: continue
            p = pf(x)
            if b is None or p > b[0]: b = (p, k)
        if b: r, t = E[b[1]]; vs.append(r[np.isin(t, te)])
    return bestL, (np.concatenate(vs) if vs else np.zeros(0))
P_ = {}
def perm_job(s):
    B2 = mischen(P_["B"], np.random.default_rng(4570 + s)); X, atr = merk4(B2); E = fam_erg(B2, X, atr, P_["gL"]); bL, v = auswertung(B2, E, P_["gL"], P_["mt"]); return [bL, pf(v)]
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5(); tag = B["tag"]; tage = np.unique(tag); gL = tage[int(len(tage) * 2 / 3)]
    mt = np.array([d[2:9] for d in DATEN]); X, atr = merk4(B); E = fam_erg(B, X, atr, gL)
    print(f"Lernen bis {DATEN[gL][2:12]} | Familie {len(FAM)} Varianten", flush=True)
    kern = E[FAM.index(KERN)]; r, tt = kern; print(f"Kern (Schwellen aus Lernteil): Lernen PF {pf(r[tt < gL]):.3f} ({np.sum(tt < gL)} Trades) | Test PF {pf(r[tt >= gL]):.3f} ({np.sum(tt >= gL)} Trades, {r[tt >= gL].mean():+.1f} $/Trade)", flush=True)
    print(f"Familie im Test: Median PF {np.median([pf(r[t_ >= gL]) for r, t_ in E]):.3f}, Anteil > 1: {np.mean([pf(r[t_ >= gL]) > 1 for r, t_ in E]):.0%}", flush=True)
    bL, vw = auswertung(B, E, gL, mt[tag] if False else np.array([d[2:9] for d in DATEN]))
    print(f"Bestes der Familie im Lernteil: PF {bL:.3f} | Walk-Forward: {len(vw)} Trades, PF {pf(vw):.3f}, WR {(vw > 0).mean():.0%}, {vw.sum():+.0f} $", flush=True)
    P_.update(B=B, gL=gL, mt=np.array([d[2:9] for d in DATEN])); ordner = "nacht/r457_perm"; os.makedirs(ordner, exist_ok=True)
    offen = [k for k in range(100) if not os.path.exists(f"{ordner}/{k}.npy")]
    with mp.Pool(3) as pool:
        for k, rr in zip(offen, pool.imap(perm_job, offen)): np.save(f"{ordner}/{k}.npy", np.array(rr))
    PP = np.array([np.load(f"{ordner}/{k}.npy") for k in range(100)])
    p1 = (np.sum(PP[:, 0] >= bL) + 1) / 101; p2 = (np.sum(PP[:, 1] >= pf(vw)) + 1) / 101
    print(f"IS-Permutation: echt {bL:.3f} vs Zufall Median {np.median(PP[:, 0]):.3f} / 95 % {np.quantile(PP[:, 0], 0.95):.3f} / max {PP[:, 0].max():.3f} -> p = {p1:.3f} ({'< 0,01 BESTANDEN' if p1 < 0.01 else 'nicht bestanden'})", flush=True)
    print(f"WF-Permutation: echt {pf(vw):.3f} vs Zufall Median {np.median(PP[:, 1]):.3f} / 95 % {np.quantile(PP[:, 1], 0.95):.3f} -> p = {p2:.3f} ({'< 0,05 BESTANDEN' if p2 < 0.05 else 'nicht bestanden'})", flush=True)
