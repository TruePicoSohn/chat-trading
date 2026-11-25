# r565: ECHTER AUSSERTEST auf E-mini-NQ-Minuten (Databento) 2010-06 .. 2019-04 (vor Beginn der MNQ-Daten, von keiner Regel gesehen).
# VORAB FESTGELEGT (25.11.2026, vor Sichtung der NQ-Daten) - genau die Kandidaten aus r563b/r564b (echter MNQ 2019-26):
#   K1 Breaker-Retest (LuxAlgo-OB gebrochen), 5m, NY 09:30-12, Stop am Swing, Ziel 1R/2R/3R           (MNQ: PF 1,15/1,21/1,24)
#   K2 ORB 30 Min, Ausbruch per Schluss bis 11:30, Markt, Stop Gegenseite, Ziel 1R/2R/3R/15:55       (MNQ: PF 1,14-1,17)
#   K3 Malaysian SnR Tag: erste Beruehrung eines fresh Tages-Levels in 09:30-15:00 -> in DURCHBRUCH-Richtung, Stop 0,15/0,3 ATR, Ziel 1-3R (MNQ: PF 1,13-1,49)
# Bestanden, wenn der Median der vorab festgelegten Varianten 2010-2019 PF >= 1,10 hat. Kosten wie MNQ (1,74 Pkt je Trade, Preise NQ = MNQ).
import sys, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
os.environ["DATEN"] = "daten/nq_1m_db.parquet"
exec(open("nacht/r563b_luxalgo_ict_v2.py").read().split('if __name__ == "__main__":')[0])
print("NQ-Daten:", pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(TAG.min())), "..", pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(TAG.max())), len(O), "Minuten")
zeilen = []
def werte(name, out, fi, v=0):
    ok = fi >= 0; x = out[ok, v]; jj = JAHR[fi[ok]]; m = ~np.isnan(x); x, jj = x[m], jj[m]
    a = jj <= 2018; b = jj >= 2019
    zeilen.append({"Kandidat": name, "N 10-18": int(a.sum()), "PF 2010-18 (AUSSERTEST)": round(pf(x[a]), 2), "Pkt/Trade 10-18": round(x[a].mean(), 2),
                   "Jahre+ 10-18": f"{sum(x[jj == y].sum() > 0 for y in range(2010, 2019))}/9", "PF 2019-26 (NQ)": round(pf(x[b]), 2)})
for rr in (1.0, 2.0, 3.0):
    out, fi = run(setups("F", 5, "NY 09:30-12", "swing", rr, None)); werte(f"K1 Breaker 5m NY swing {rr:g}R", out, fi)
for rr in (1.0, 2.0, 3.0, 0.0):
    out, fi = run(setups("D", 1, None, "gegen", rr, 30)); werte(f"K2 ORB30 Stop Gegenseite {rr:g}R" if rr else "K2 ORB30 Stop Gegenseite 15:55", out, fi)
o, h, l, c, i0h, endh, atr = I.htf_kerzen(D, 1440); ev_i, ev_lv, ev_ro, ev_art, ev_atr = I.msnr(o, h, l, c, endh, atr, H, L, C, 120)[:5]
mi = MI[ev_i]; k = np.flatnonzero((ev_art == 0) & (WT[ev_i] < 5) & np.isfinite(ev_atr) & (mi >= 570) & (mi < 900))
for sf, rr in itertools.product((0.15, 0.3), (1.0, 2.0, 3.0)):
    d = ev_ro[k].astype(np.int64); e = ev_lv[k]; R = np.clip(sf * ev_atr[k], 5, 140)
    out, fi, ex = I.sim(ev_i[k].astype(np.int64), d, np.zeros(len(k), np.int64), e, e - d * R, np.full(len(k), rr), ev_i[k].astype(np.int64) + 1, O, H, L, C, MI, TAG, KOST)
    werte(f"K3 MSNR-Tag Durchbruch Stop {sf} ATR {rr:g}R", out, fi, v=1)
R = pd.DataFrame(zeilen); pd.set_option("display.width", 250); print(R.to_string(index=False))
for kk in ("K1", "K2", "K3"):
    x = R[R.Kandidat.str.startswith(kk)]["PF 2010-18 (AUSSERTEST)"]
    print(f"{kk}: Median-PF Aussertest {x.median():.2f} -> {'BESTANDEN' if x.median() >= 1.10 else 'NICHT bestanden'}")
R.to_csv("nacht/r565_nq_aussertest.csv", index=False)
