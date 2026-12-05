# r823 (beschreibend): Lot-Gitter je Baustein des FTMO_Nasdaq_Alles_EA (Kern, V3, FVG, 9 Rueckkauf-Regeln) im FTMO 200K Swing. Vorab r823_vorab.json (Commit 07045e3).
# Werte in 100K-Einheiten, Ausgabe x2. Aufruf: cd backtest/nacht && python3 r823_lots.py
import itertools, numpy as np, pandas as pd
src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
LOG.clear()
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
F = 17.5 / 2.0
B = {"Kern": 0.45 * tb["Nasdaq"].reindex(alle_idx).fillna(0), "V3": 0.45 * (T.V3 * F).reindex(alle_idx).fillna(0),
     "FVG": 0.45 * (T.FVG * F).reindex(alle_idx).fillna(0), "R9": r9a}                          # aktuelle EA-Groessen (Faktor 1)
rest = plan - tb["Nasdaq"].reindex(alle_idx).fillna(0)
dt = alle_idx; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
ENDE = [int(dt.searchsorted(dt[i] + pd.DateOffset(months=24))) for i in STARTS]; H1 = np.array([dt[i].year <= 2022 for i in STARTS])
def ftmo(x):
    n, v = [], []
    for i0, i1 in zip(STARTS, ENDE):
        r = flotte(x, dt, i0, i1, 2000, 1, puffer=5000); n.append(2 * (r["netto"] + r["offen"])); v.append(r["verl"])
    return np.array(n), np.array(v)
def kenn(y):                                                                                     # y in 100K-Einheiten
    y = 2 * y; mon = y.groupby(y.index.to_period("M")).sum(); cs = y.cumsum()
    return dict(mon=mon.mean(), dd=float((cs.cummax() - cs).max()), tag=y.min(), sh=y.mean() / y.std() * np.sqrt(252) if y.std() > 0 else 0)
def zeile(nm, y):
    k = kenn(y); n, v = ftmo(y.values)
    return dict(nm=nm, **k, med=np.median(n), schl=n.min(), verl=v.mean(), ohne=(v == 0).mean(), med1=np.median(n[H1]), med2=np.median(n[~H1]), verl1=v[H1].mean(), verl2=v[~H1].mean())
def druck(z): q(f"  {z['nm']:34s} {z['mon']:+8,.0f} $/Mon | Rueckg. {z['dd']:7,.0f} | schl. Tag {z['tag']:+7,.0f} | Sharpe {z['sh']:.2f} || FTMO 24 M Median {z['med']:+8,.0f}"
                f" | schl. Start {z['schl']:+8,.0f} | verloren {z['verl']:.2f}x | ohne Verlust {z['ohne']:.0%} | Haelften {z['med1']:+,.0f} / {z['med2']:+,.0f}")
q("r823 - Lot-Gitter FTMO 200K Swing (Puffer 10.000, 47 Starts je 24 M). Faktor 1 = aktuelle EA-Einstellung (Kern 0,56 %, V3/FVG 7,9 $/Pkt je 100K, Rueckkauf 10 %)")
q("\n1) Jeder Baustein ALLEIN (ohne andere Bots):")
for b in B:
    for f in (0.5, 1, 1.5, 2, 3): druck(zeile(f"{b} x{f}", f * B[b]))
G = (0, 0.5, 1, 1.5, 2); ERG = {}
for mit in (True, False):
    Z = []
    for g in itertools.product(G, repeat=4):
        if sum(g) == 0: continue
        y = sum(f * B[b] for f, b in zip(g, B)) + (rest if mit else 0)
        z = zeile("Kern %.1f V3 %.1f FVG %.1f R9 %.1f" % g, y); z["g"] = g; Z.append(z)
    D = pd.DataFrame(Z); ERG[mit] = D
    akt = D[D.g == (1, 1, 1, 1)].iloc[0]
    ok = D[(D.verl <= 0.10) & (D.schl > 0)]; best = ok.med.max(); emp = ok[ok.med >= 0.95 * best].sort_values("dd").iloc[0]
    q(f"\n2) {'Bot + Gold/BTC/USDJPY' if mit else 'NUR Bot'} - 624 Kombinationen, zulaessig (verloren <= 0,10x, schlechtester Start > 0): {len(ok)}")
    q("   aktuell:"); druck(akt)
    q("   beste Mediane (zulaessig):")
    for _, z in ok.sort_values("med", ascending=False).head(8).iterrows(): druck(z)
    q("   kleinster Rueckgang bei verloren <= 0,10x:")
    for _, z in ok.sort_values("dd").head(4).iterrows(): druck(z)
    q("   hoechster Median ohne Rueckgang-Grenze (auch mit Kontoverlusten):")
    for _, z in D.sort_values("med", ascending=False).head(4).iterrows(): druck(z)
    q("   EMPFEHLUNG (Median >= 95 % des Besten, kleinster Rueckgang):"); druck(emp)
    stabil = emp.med1 >= akt.med1 and emp.med2 >= akt.med2 and emp.verl1 <= akt.verl1 and emp.verl2 <= akt.verl2
    q(f"   Haelften (Starts 2021-22 / 2023-24): aktuell Median {akt.med1:+,.0f} / {akt.med2:+,.0f}, verloren {akt.verl1:.2f} / {akt.verl2:.2f}"
      f" | Empfehlung {emp.med1:+,.0f} / {emp.med2:+,.0f}, verloren {emp.verl1:.2f} / {emp.verl2:.2f} -> {'STABIL' if stabil else 'NICHT stabil'}")
    ERG[(mit, "emp")] = (emp.nm, stabil)
D = ERG[True]; D.drop(columns="g").to_csv("r823_gitter_mit.csv", index=False); ERG[False].drop(columns="g").to_csv("r823_gitter_bot.csv", index=False)
q(f"\n=============== ERGEBNIS r823: Empfehlung Bot+Rest {ERG[(True, 'emp')][0]} ({'stabil' if ERG[(True, 'emp')][1] else 'nicht stabil'}) | nur Bot {ERG[(False, 'emp')][0]} ({'stabil' if ERG[(False, 'emp')][1] else 'nicht stabil'})")
open("r823_log.txt", "w").write("\n".join(LOG) + "\n")
