# Runde 377: BTC (CME Micro Bitcoin MBT, echte Ticks 2025-01..2026-09) auf Renko 2-6 Ticks (Nutzer-Auswahl ATAS) + 10/20/40 zum Vergleich.
# MBT: Tick 5 Pkt = 0,50 $ (0,10 $/Pkt). Kosten: Gebuehr 2 $ je Seite (bisherige Annahme) bzw. 1 $ je Seite; Schlupf 1 Tick auf Stop/Markt (in Maschine), Limit ohne Schlupf.
# Strategie-Familie wie r370/r376 (Renko-Limit-Ruecksetzer im Zickzack-Trend, Stop unter Swing, Ziel z Steine). Lernen 2025, Test 2026.
# Sitzungen (NY-Zeit): US 09:30-16:00, Nacht 00:00-09:30. Rollsprung > 300 Pkt innerhalb des Tages -> rueckwaerts angepasst.
import sys, glob, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
s360 = open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0].replace("TK = 0.25", "TK = 5.0"); exec(s360)
s370 = open("nacht/r370.py").read().split("\nif __name__ == ")[0]
exec(s370[s370.index("NF = 13"):s370.index("def rollkorrektur")])
SITZ = {"US 9:30-16:00": (570, 960), "Nacht 0:00-9:30": (0, 570)}
BOXES = (2, 3, 4, 5, 6, 10, 20, 40)
CFG = list(itertools.product(BOXES, (5, 6), ((0, 0.0), (2, 3.0)), (2, 3, 4)))
def lade():
    for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
        tg = os.path.basename(f)[:10]; x = pd.read_parquet(f, columns=["price", "t"]); d0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
        for sn, (m0, m1) in SITZ.items():
            y = x[(x.t >= d0 + m0 * 60000) & (x.t < d0 + m1 * 60000)]
            if len(y) < 300: continue
            px = y.price.to_numpy(float).copy(); d = np.diff(px)
            for k in np.where(np.abs(d) > 300)[0]: px[:k + 1] += d[k]
            yield sn, tg, px, y.t.to_numpy(np.int64), d0 + m1 * 60000 - 60000
rows = []; R = {}
for sn, tg, px, ts, te in lade():
    for ci, (b, zz, (em, rr), z) in enumerate(CFG):
        o = maschine(px, ts, b, zz, em, rr, z, 0, 1, 1, te)
        R.setdefault((sn, ci), []).append((tg, o[:, 0]))
for (sn, ci), l in R.items():
    b, zz, (em, rr), z = CFG[ci]; tage = [t for t, _ in l]; nL = sum(t < "2026" for t in tage); nT = len(tage) - nL
    g = np.concatenate([a for _, a in l]); Lm = np.concatenate([np.full(len(a), t < "2026") for t, a in l])
    for fee in (2.0, 1.0):
        v = g * 0.10 - 2 * fee
        pf = lambda m: round(v[m & (v > 0)].sum() / max(-v[m & (v <= 0)].sum(), 1e-9), 2)
        rows.append(dict(Sitzung=sn, Renko=b, Swing=zz, Einstieg="1 Tick" if em == 0 else "3 Steine", Ziel=z, Gebuehr_Seite=fee, Brutto_USD_Trade=round(g.mean() * 0.1, 2),
                         TpT_L=round(Lm.sum() / max(nL, 1), 1), WR_L=round((v[Lm] > 0).mean() * 100, 1), PF_L=pf(Lm), PnL_L=round(v[Lm].sum() / max(nL, 1), 1),
                         TpT_T=round((~Lm).sum() / max(nT, 1), 1), WR_T=round((v[~Lm] > 0).mean() * 100, 1), PF_T=pf(~Lm), PnL_T=round(v[~Lm].sum() / max(nT, 1), 1)))
D = pd.DataFrame(rows); D.to_csv("nacht/r377_btc_renko.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
print("Median je Renko x Gebuehr (alle Varianten, beide Sitzungen): Brutto $/Trade, PF Lernen, PF Test, Trades/Tag")
print(D.groupby(["Renko", "Gebuehr_Seite"]).agg(Brutto=("Brutto_USD_Trade", "median"), PF_L=("PF_L", "median"), PF_T=("PF_T", "median"), TpT=("TpT_L", "median"), Anteil_PF_L_ueber_1=("PF_L", lambda s: f"{(s > 1).mean():.0%}")).to_string())
print("\nBeste LERN-Variante je Sitzung x Renko (Gebuehr 2 $) -> Test:")
W = D[D.Gebuehr_Seite == 2.0].sort_values("PF_L", ascending=False).groupby(["Sitzung", "Renko"]).head(1).sort_values(["Sitzung", "Renko"]); print(W.to_string(index=False))
print("\nBeste LERN-Variante je Sitzung x Renko (Gebuehr 1 $) -> Test:")
W = D[D.Gebuehr_Seite == 1.0].sort_values("PF_L", ascending=False).groupby(["Sitzung", "Renko"]).head(1).sort_values(["Sitzung", "Renko"]); print(W.to_string(index=False))
