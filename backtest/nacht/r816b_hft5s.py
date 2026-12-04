#!/usr/bin/env python3
# r816b: wie r816 (gleiche ~3.600 Varianten), aber Ausstiege auf 5-s-Kerzen (Nachtrag Methodik in r816_vorab.json). Aufruf: cd backtest/nacht && python3 r816b_hft5s.py
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from multiprocessing import Pool
from r801_lauf import pf
from r816_hft import kontext, fluss, signale, AUS, KOST, TEST0
S5 = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mnq5s.npz"

@numba.njit
def sim(sT, sD, sDay, t5, o5, h5, l5, c5, day5, last5, sl, tp):
    """Eine Position; Einstieg Schluss der letzten 5-s-Kerze vor sT; Stop/Ziel auf 5-s-Kerzen; beide in einer Kerze -> naeheres Extrem zur Eroeffnung zuerst."""
    n = len(sT); EI = np.empty(n, np.int64); PN = np.empty(n); AM = np.empty(n, np.bool_); k = 0; frei = 0
    for s in range(n):
        if sT[s] < frei: continue
        j = np.searchsorted(t5, sT[s])
        if j == 0 or j >= len(t5) or day5[j - 1] != sDay[s] or last5[j - 1]: continue
        e = c5[j - 1]; d = sD[s]; st = e - d * sl; zl = e + d * tp; m = j; amb = False; px = np.nan
        while True:
            hs = (l5[m] <= st) if d > 0 else (h5[m] >= st); hz = (h5[m] >= zl) if d > 0 else (l5[m] <= zl)
            if hs and hz:
                amb = True; stop_zuerst = (o5[m] - l5[m] < h5[m] - o5[m]) if d > 0 else (h5[m] - o5[m] < o5[m] - l5[m])
                px = st if stop_zuerst else zl
                if stop_zuerst and ((d > 0 and o5[m] < st) or (d < 0 and o5[m] > st)): px = o5[m]
            elif hs: px = min(o5[m], st) if d > 0 else max(o5[m], st)
            elif hz: px = max(o5[m], zl) if d > 0 else min(o5[m], zl)
            if px == px: break
            if last5[m]: px = c5[m]; break
            m += 1
        EI[k] = s; PN[k] = d * (px - e); AM[k] = amb; k += 1; frei = t5[m] + 5
    return EI[:k], PN[:k], AM[:k]

def lade5():
    z = np.load(S5); t = z["t"]; lt = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
    s = (lt.hour * 3600 + lt.minute * 60 + lt.second).values; m = (s >= 34200) & (s < 57600) & (lt.weekday < 5)
    day = ((lt.tz_localize(None).normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).values[m].astype(np.int64)
    return t[m].astype(np.int64), z["O"][m], z["H"][m], z["L"][m], z["C"][m], day, np.r_[day[1:] != day[:-1], True]

def lauf(k):
    X = kontext(k); SG = signale(X); SG.pop("Globexhoch/-tief", None); SG.update(fluss(X)); t5, o5, h5, l5, c5, day5, last5 = lade5()
    tag = ((X.datum - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).values.astype(np.int64)
    auf = (X.datum + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York")
    tEnd = ((auf - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta("1s")).values.astype(np.int64) + (X.te * 60).astype(np.int64)
    dev = (X.datum < TEST0); tage_t = len(np.unique(X.day[~dev])); rows = []; rng = np.random.default_rng(816 + k)
    print(f"{k}s: {X.n} Kerzen, 5-s-Kerzen RTH {len(t5)}, {len(SG)} Signale", flush=True)
    for nm, (Lb, Sb) in SG.items():
        for modus in ("MIT", "GEGEN"):
            Le, Se = (Lb, Sb) if modus == "MIT" else (Sb, Lb)
            for fn, fm in (("RTH", np.ones(X.n, bool)), ("AUF90", X.te <= 90)):
                idx = np.nonzero((Le | Se) & fm & ~X.last)[0]; dd = np.where(Le[idx], 1.0, -1.0)
                for ex, (sl, tp) in AUS.items():
                    r = dict(id=f"{k}s|{nm}|{modus}|{fn}|{ex}", tf=k, signal=nm, modus=modus, fenster=fn, aus=ex)
                    EI, br, am = sim(tEnd[idx], dd, tag[idx], t5, o5, h5, l5, c5, day5, last5, sl, tp)
                    if len(EI) == 0: rows.append(r | dict(n_E=0, n_T=0)); continue
                    t_ = ~dev[idx[EI]]; nt = br - KOST
                    r.update(n_E=int((~t_).sum()), n_T=int(t_.sum()), proTag_T=t_.sum() / tage_t, pf_E=pf(nt[~t_]), pf_T=pf(nt[t_]), pf_T_brutto=pf(br[t_]),
                             pf_T_05=pf(br[t_] - 0.5), pkt_T=float(nt[t_].mean()) if t_.any() else np.nan, mehrdeutig=float(am.mean()))
                    if r["proTag_T"] >= 10 and r["pf_E"] >= 1.10 and r["pf_T"] >= 1.10:
                        g = br[t_]; ist = nt[t_].mean(); cnt = 0
                        for _ in range(100):
                            s_ = np.where(rng.random((1000, len(g))) < 0.5, 1.0, -1.0); cnt += np.sum((s_ * g - KOST).mean(1) >= ist)
                        r["p"] = (cnt + 1) / 100001
                    rows.append(r)
    print(f"{k}s fertig: {len(rows)} Varianten", flush=True)
    return rows

if __name__ == "__main__":
    with Pool(3) as P: R = P.map(lauf, [10, 30, 60])
    E = pd.DataFrame([r for rr in R for r in rr]); LOG = []
    def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
    E["p"] = E.get("p", pd.Series(np.nan, index=E.index)).fillna(1.0)
    pv = np.sort(E.p.values); grenze = 0.0
    for i, v in enumerate(pv, 1):
        if v <= 0.10 * i / len(pv): grenze = v
    E["bh"] = (E.p <= grenze) & (grenze > 0); E["bestanden"] = E.bh & (E.proTag_T >= 10) & (E.pf_E >= 1.10) & (E.pf_T >= 1.10)
    E.to_csv("r816b_ergebnisse.csv.gz", index=False); g = (E.n_E >= 30) & (E.n_T >= 30)
    p(f"r816b - MNQ Hochfrequenz, Ausstiege auf 5-s-Kerzen | {len(E)} Varianten | Kosten {KOST} Pkt | BH-Grenze p <= {grenze:.6f}")
    p(f"Vorab nacht/r816_vorab.json (Commit faffd00 + Nachtrag 50fdf1f). Entwicklung bis 2025-11-24, Test ab 2025-11-25. Mehrdeutige 5-s-Kerzen (Stop+Ziel): Median {E.mehrdeutig.median():.1%}")
    p(f">= 10 Trades/Tag im Test: {int((g & (E.proTag_T >= 10)).sum())} | davon PF >= 1,10 beide: {int((g & (E.proTag_T >= 10) & (E.pf_E >= 1.1) & (E.pf_T >= 1.1)).sum())} | BH: {int(E.bh.sum())}")
    p("\nGrenzkurve Test: Trades/Tag -> n | bester PF netto | Median netto | Median BRUTTO | Median bei 0,5 Pkt | nach Entwicklung gewaehlt -> Test")
    for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 50), (50, 1e9)):
        e = E[g & (E.proTag_T >= lo) & (E.proTag_T < hi)]
        if len(e): s = e.loc[e.pf_E.idxmax()]; p(f"  {lo:>3}-{hi if hi < 1e9 else 'mehr':<4}: n {len(e):4d} | bester {e.pf_T.max():.2f} | Median {e.pf_T.median():.2f} | brutto {e.pf_T_brutto.median():.3f} | 0,5 Pkt {e.pf_T_05.median():.2f} | {s.id} {s.pf_E:.2f} -> {s.pf_T:.2f}")
    p("\nje Zeitrahmen (>= 10/Tag): Median PF brutto / netto / bester netto / bester brutto")
    for tf in (10, 30, 60):
        e = E[g & (E.tf == tf) & (E.proTag_T >= 10)]
        if len(e): p(f"  {tf}s: n {len(e)} | brutto {e.pf_T_brutto.median():.3f} | netto {e.pf_T.median():.3f} | bester netto {e.pf_T.max():.2f} | bester brutto {e.pf_T_brutto.max():.2f}")
    p("\nAuftragsfluss-Signale (>= 10/Tag, Test): bester PF netto / brutto-Median")
    for nm, e in E[g & E.signal.str.startswith("F-") & (E.proTag_T >= 10)].groupby("signal"): p(f"  {nm:20s} bester {e.pf_T.max():.2f} | brutto-Median {e.pf_T_brutto.median():.3f}")
    p("\nTop 15 nach PF Test (>= 10/Tag):")
    for _, r in E[g & (E.proTag_T >= 10)].sort_values("pf_T", ascending=False).head(15).iterrows():
        p(f"  {r.id:45s} {r.proTag_T:5.1f}/Tag | PF Entw. {r.pf_E:.2f} Test {r.pf_T:.2f} (brutto {r.pf_T_brutto:.2f}, 0,5 Pkt {r.pf_T_05:.2f}) | {r.pkt_T:+.2f} Pkt/Trade | p {r.p:.5f}")
    B_ = E[E.bestanden]
    p(f"\n=============== ERGEBNIS r816b: {len(B_)} von {len(E)} bestanden" + (": " + ", ".join(B_.id) if len(B_) else ""))
    open("r816b_log.txt", "w").write("\n".join(LOG) + "\n")
