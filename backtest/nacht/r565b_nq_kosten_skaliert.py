# r565b (ERGAENZUNG, nach r565 - nicht vorab festgelegt): gleiche Kandidaten auf NQ 2010-2018, aber Kosten und R-Grenzen im Verhaeltnis zum Kursniveau
# (1,74 Pkt / 4-150 Pkt gelten bei ~20.000; Faktor = Jahres-Median-Kurs / 20.000) sowie brutto (ohne Kosten). Grund: feste Punktkosten benachteiligen Jahre mit niedrigem Kurs.
import sys, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
os.environ["DATEN"] = "daten/nq_1m_db.parquet"
exec(open("nacht/r563b_luxalgo_ict_v2.py").read().split('if __name__ == "__main__":')[0])
D_raw = pd.read_parquet("daten/nq_1m_db.parquet"); kurs_j = pd.Series(D_raw.c.to_numpy(), index=pd.to_datetime(D_raw.t, unit="s").dt.year.to_numpy()).groupby(level=0).median()
def lauf_skaliert(su, v=0, brutto=False):
    P, Dd, T, E, S, RR_, A = su; jj_p = JAHR[np.minimum(P, len(O) - 1)]; res = []
    for y in range(2010, 2019):
        m = jj_p == y
        if m.sum() == 0: continue
        f = kurs_j[y] / 20000.0
        out, fi, ex = I.sim(P[m], Dd[m], T[m], E[m], S[m], RR_[m], A[m], O, H, L, C, MI, TAG, 0.0 if brutto else 1.74 * f, 955, 4.0 * f, 150.0 * f)
        x = out[fi >= 0, v]; x = x[~np.isnan(x)]; res.append((y, x / f))           # in "heutigen Punkten" (durch f) fuer Vergleichbarkeit
    return res
zeilen = []
def eintrag(name, su, v=0):
    for brutto in (True, False):
        r = lauf_skaliert(su, v, brutto); x = np.concatenate([a for _, a in r])
        zeilen.append({"Kandidat": name, "Kosten": "brutto (0)" if brutto else "skaliert", "N": len(x), "PF 2010-18": round(pf(x), 2),
                       "Jahre+": f"{sum(a.sum() > 0 for _, a in r)}/{len(r)}", "PF je Jahr": " ".join(f"{y % 100}:{pf(a):.2f}" for y, a in r)})
for rr in (2.0, 3.0): eintrag(f"K1 Breaker 5m NY swing {rr:g}R", setups("F", 5, "NY 09:30-12", "swing", rr, None))
for rr in (2.0, 0.0): eintrag(f"K2 ORB30 Gegenseite {rr:g}R" if rr else "K2 ORB30 Gegenseite 15:55", setups("D", 1, None, "gegen", rr, 30))
o, h, l, c, i0h, endh, atr = I.htf_kerzen(D, 1440); ev_i, ev_lv, ev_ro, ev_art, ev_atr = I.msnr(o, h, l, c, endh, atr, H, L, C, 120)[:5]
mi = MI[ev_i]; k = np.flatnonzero((ev_art == 0) & (WT[ev_i] < 5) & np.isfinite(ev_atr) & (mi >= 570) & (mi < 900))
for sf, rr in ((0.15, 2.0), (0.3, 2.0)):
    d = ev_ro[k].astype(np.int64); e = ev_lv[k]; R = np.clip(sf * ev_atr[k], 0.5, 1e6)
    su = (ev_i[k].astype(np.int64), d, np.zeros(len(k), np.int64), e, e - d * R, np.full(len(k), rr), ev_i[k].astype(np.int64) + 1)
    eintrag(f"K3 MSNR-Tag Durchbruch {sf} ATR {rr:g}R", su, v=1)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120); print(pd.DataFrame(zeilen).to_string(index=False))
print("Kurs-Median je Jahr:", kurs_j.loc[2010:2018].round(0).to_dict())
