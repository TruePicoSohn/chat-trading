# Runde 378: BTC wie beim Nutzer – Chart CME-BTC in ATAS (Tick 5 Pkt), Renko 2/4/6 = Steine 10/20/30 $; Ausfuehrung Vantage BTCUSD-CFD (Kosten = Spread, keine Kommission).
# Kursdaten: Binance-Spot BTCUSDT aggTrades (luekenlos, folgt dem CFD-Mittelkurs); nur Preisaenderungen behalten (Pfad identisch).
# Strategie-Familie wie r370/r376 (Renko-Limit-Ruecksetzer im Zickzack-Trend, Stop unter Swing, Ziel z Steine) + Vergleich 60/120/240 $.
# Kosten je Trade (1 BTC): Spread 12/20/30/50 $ (Bereich laut Tests Vantage); zusaetzlich 1 $ Schlupf auf Stop/Markt (Maschine), Limit "1 $ durch".
# Sitzungen NY-Zeit (Mo-Fr): Nacht 0:00-9:30, US 9:30-16:00, Abend 16:00-24:00. Lernen erste 2/3 der Tage, Test letztes 1/3; Kandidaten -> Permutationstest (r376-Methode).
import sys, glob, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0].replace("TK = 0.25", "TK = 1.0"))
s370 = open("nacht/r370.py").read().split("\nif __name__ == ")[0]; exec(s370[s370.index("NF = 13"):s370.index("def rollkorrektur")])
SITZ = {"Nacht 0:00-9:30": (0, 570), "US 9:30-16:00": (570, 960), "Abend 16:00-24:00": (960, 1440)}
BOXES = (10, 20, 30, 60, 120, 240); SPREADS = (12, 20, 30, 50)
CFG = list(itertools.product(BOXES, (5, 6), ((0, 0.0), (2, 3.0)), (2, 3, 4)))
def ny_tage():
    fs = {os.path.basename(f)[:10]: f for f in glob.glob("daten/ticks_BTCUSDT/*.parquet")}
    for tg in sorted(fs):
        if pd.Timestamp(tg).weekday() >= 5: continue
        nxt = str((pd.Timestamp(tg) + pd.Timedelta(days=1)).date())
        if nxt not in fs: continue
        x = pd.concat([pd.read_parquet(fs[tg], columns=["price", "t"]), pd.read_parquet(fs[nxt], columns=["price", "t"])])
        d0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
        for sn, (m0, m1) in SITZ.items():
            y = x[(x.t >= d0 + m0 * 60000) & (x.t < d0 + m1 * 60000)]
            p = np.round(y.price.to_numpy(float)); t = y.t.to_numpy(np.int64)       # auf 1 $ gerundet (CFD-Kurse ~ ganze Dollar)
            k = np.r_[True, p[1:] != p[:-1]]; p, t = p[k], t[k]
            if len(p) > 1000: yield sn, tg, p, t, d0 + m1 * 60000 - 60000
if __name__ == "__main__":
    R = {}
    for sn, tg, px, ts, te in ny_tage():
        for ci, (b, zz, (em, rr), z) in enumerate(CFG): R.setdefault((sn, ci), []).append((tg, maschine(px, ts, b, zz, em, rr, z, 0, 1, 1, te)[:, 0]))
    rows = []
    for (sn, ci), l in R.items():
        b, zz, (em, rr), z = CFG[ci]; tage = [t for t, _ in l]; nL = int(len(tage) * 2 / 3); grenze = tage[nL]
        g = np.concatenate([a for _, a in l]); Lm = np.concatenate([np.full(len(a), t < grenze) for t, a in l])
        for sp in SPREADS:
            v = g - sp; pf = lambda m: round(v[m & (v > 0)].sum() / max(-v[m & (v <= 0)].sum(), 1e-9), 2)
            rows.append(dict(Sitzung=sn, Renko_USD=b, Renko_ATAS=f"{b // 5}REN", Swing=zz, Einstieg="1 $" if em == 0 else "3 Steine", Ziel=z, Spread=sp, Brutto_je_Trade=round(g.mean(), 1),
                             TpT_L=round(Lm.sum() / nL, 1), WR_L=round((v[Lm] > 0).mean() * 100, 1), PF_L=pf(Lm), PnL_L=round(v[Lm].sum() / nL), TpT_T=round((~Lm).sum() / (len(tage) - nL), 1),
                             WR_T=round((v[~Lm] > 0).mean() * 100, 1), PF_T=pf(~Lm), PnL_T=round(v[~Lm].sum() / (len(tage) - nL)), Zeitraum=f"{tage[0]}..{tage[-1]}", Test_ab=grenze))
    D = pd.DataFrame(rows); D.to_csv("nacht/r378_btc_vantage.csv", index=False); pd.set_option("display.width", 320); pd.set_option("display.max_rows", 300)
    print("Zeitraum", D.Zeitraum.iloc[0], "| Test ab", D.Test_ab.iloc[0])
    print("\nMedian je Stein x Spread (alle Varianten/Sitzungen): Brutto $/Trade (1 BTC), PF Lernen, PF Test, Trades/Tag")
    print(D.groupby(["Renko_ATAS", "Renko_USD", "Spread"]).agg(Brutto=("Brutto_je_Trade", "median"), PF_L=("PF_L", "median"), PF_T=("PF_T", "median"), TpT=("TpT_L", "median"),
                                                               PF_L_ueber_1=("PF_L", lambda s: f"{(s > 1).mean():.0%}")).to_string())
    for sp in (12, 30):
        print(f"\nBeste LERN-Variante je Sitzung x Stein (Spread {sp} $) -> Test:")
        W = D[D.Spread == sp].sort_values("PF_L", ascending=False).groupby(["Sitzung", "Renko_USD"]).head(1).sort_values(["Sitzung", "Renko_USD"])
        print(W.drop(columns=["Zeitraum", "Test_ab"]).to_string(index=False))
