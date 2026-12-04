# r812: Kern-Bot V2 und Gold-Bot GNF an NFP-Tagen ausschalten? Vorab nacht/r812_vorab.json (Commit b44588d). Aufruf: cd backtest && python3 nacht/r812_nfp.py
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
import kalender
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"))
TAG0 = pd.Timestamp("2000-01-01"); LOG = []
def p(*a): s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

hol = set(USFederalHolidayCalendar().holidays("2009-01-01", "2027-12-31"))
def nfp_regel(y, m):                                                       # wie r786
    d12 = pd.Timestamp(y, m, 12); sun = d12 - pd.Timedelta(days=(d12.weekday() + 1) % 7); sat = sun + pd.Timedelta(days=6)
    fr = sat + pd.Timedelta(days=(4 - sat.weekday()) % 7 or 7); rel = fr + pd.Timedelta(days=14)
    if rel.month == 1 and rel.day <= 3: rel += pd.Timedelta(days=7)
    while rel in hol: rel -= pd.Timedelta(days=1)
    return rel
alt = [nfp_regel(y, m) for y in range(2009, 2022) for m in range(1, 13)]
alt = [pd.Timestamp("2013-10-22") if d == pd.Timestamp("2013-10-04") else pd.Timestamp("2013-11-08") if d == pd.Timestamp("2013-11-01") else d for d in alt]
NFP = {d for d in alt if d < pd.Timestamp("2021-02-01")} | {pd.Timestamp(x) for x in kalender.NFP}
assert pd.Timestamp("2021-01-08") in NFP and pd.Timestamp("2025-11-20") in NFP and pd.Timestamp("2019-01-04") in NFP

def reihen():
    out = {}
    for nm, pfad, skal, (j0, j1) in (("Kern 2010-18 (NQ)", "daten/nq_1m_db.parquet", True, (2010, 2018)), ("Kern 2019-26 (MNQ)", "daten/mnq_1m_db.parquet", False, (2019, 2026))):
        D = lade(pfad); m_ = D["JAHR"] <= j1; D = vorbereiten({k: v[m_] for k, v in D.items()})
        jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
        kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if j0 <= jt.get(t, 0) <= j1))
        T = kand(D, BASIS, skal); T = T[T.tag.isin(kal)].reset_index(drop=True); y, o = tagesreihe(T, kal)
        n = pd.Series((o != 0).astype(int)).groupby(T.tag.to_numpy()).sum().reindex(kal, fill_value=0)
        out[nm] = pd.DataFrame({"usd": y.values, "handel": n.values > 0}, index=TAG0 + pd.to_timedelta(kal, unit="D"))
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag"); mgc = (G.q > 0.5).astype(int) + (G.q > 0.75).astype(int)
    g = pd.DataFrame({"usd": (G.mit * 10 * mgc).values, "handel": (mgc > 0).values}, index=TAG0 + pd.to_timedelta(G.tag.astype(int), unit="D"))
    out["Gold 2009-17"] = g[g.index.year <= 2017]; out["Gold 2018-26"] = g[g.index.year >= 2018]
    return out

sh = lambda y: y.mean() / y.std() * np.sqrt(252) if y.std() > 0 else np.nan
def pf_(v): v = v[v != 0]; return v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
if __name__ == "__main__":
    R = reihen(); rng = np.random.default_rng(812); ERG = {}
    p("r812 - an NFP-Tagen ausschalten? | Vorab nacht/r812_vorab.json (Commit b44588d)")
    for nm, d in R.items():
        nf = d.index.isin(NFP); a, b = d[nf & d.handel].usd, d[~nf & d.handel].usd; ohne = d.usd.where(~nf, 0.0)
        p(f"\n{nm}: {len(d)} Tage, NFP-Tage im Kalender {int(nf.sum())}, davon mit Handel {len(a)}")
        p(f"  NFP-Tage:    Schnitt {a.mean():+7.1f} $ | PF {pf_(a.values):.2f} | Treffer {np.mean(a > 0):.0%} | schlechtester {a.min():+,.0f} $ | Summe {a.sum():+,.0f} $")
        p(f"  andere Tage: Schnitt {b.mean():+7.1f} $ | PF {pf_(b.values):.2f} | Treffer {np.mean(b > 0):.0%} | schlechtester {b.min():+,.0f} $")
        fr = d[(~nf) & d.handel & (d.index.weekday == 4)].usd; p(f"  Nicht-NFP-Freitage: Schnitt {fr.mean():+7.1f} $ (n {len(fr)})")
        p(f"  Sharpe mit NFP {sh(d.usd):.2f} -> ohne {sh(ohne):.2f} | $/Monat {d.usd.sum() / (len(d) / 21):+,.0f} -> {ohne.sum() / (len(d) / 21):+,.0f}")
        ERG[nm] = dict(a=a, fr=fr, s_mit=sh(d.usd), s_ohne=sh(ohne))
    for bot in ("Kern", "Gold"):
        ks = [k for k in ERG if k.startswith(bot)]; a = pd.concat([ERG[k]["a"] for k in ks]); fr = pd.concat([ERG[k]["fr"] for k in ks]).values
        sim = np.array([fr[rng.integers(0, len(fr), len(a))].mean() for _ in range(20000)]); pv = (np.sum(sim <= a.mean()) + 1) / 20001
        neg = all(ERG[k]["a"].mean() < 0 for k in ks); bess = all(ERG[k]["s_ohne"] > ERG[k]["s_mit"] for k in ks); aus = neg and pv <= 0.05 and bess
        p(f"\n=== {bot}: NFP-Schnitt {a.mean():+.1f} $ vs. Zufalls-Freitage {fr.mean():+.1f} $ | p (NFP schlechter) {pv:.3f} | NFP negativ in beiden {neg} | Sharpe ohne besser in beiden {bess}")
        p(f"    URTEIL {bot}: {'an NFP-Tagen AUSSCHALTEN' if aus else 'NICHT ausschalten, normal weiter handeln'}")
    open("nacht/r812_log.txt", "w").write("\n".join(LOG) + "\n")
