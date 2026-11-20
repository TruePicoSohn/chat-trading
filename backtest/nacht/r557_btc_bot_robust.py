# r557: Robustheit des BTC-Bots aus r556 + Baustein C (Funding-Carry, wenn der Trend flach ist)
#  - Gewichte T/W/U je 0,5/1/1,5 (27 Kombinationen) -> Spannweite statt Auswahl
#  - Haelften 2019-22 | 2023-26, doppelte Kosten, letzte 12 Monate
#  - C: wenn Trend-Ensemble = 0 (alles flach): Spot long + Perp short (delta-neutral), verdient Funding; Kosten 30 Bp je Wechsel (Spot 0,1 % + Perp 0,05 % je Seite)
import sys; sys.path.insert(0, "nacht")
exec(open("nacht/r556_btc_bot.py").read().split("# ---- 500-EUR-Konto")[0].replace("print(pd.DataFrame(zeilen).to_string(index=False))", "").replace('print(f"Korrelation', 'pass #'))
# C: Carry
f = funding_stunde(K.index); flach = (ens == 0).astype(float)
pc = tp(flach)                                                     # 1 = Carry-Position (Stundenraster, wie Trend um 1 Tag verzoegert)
pcv = pc.to_numpy(); prev = np.r_[0, pcv[:-1]]
rC_h = pd.Series(prev * f.to_numpy() - 0.0030 / 2 * np.abs(pcv - prev), index=K.index)
rC = tagesreihe(rC_h)
print("C Funding-Carry (nur wenn Trend flach):", kz_tag(rC, "C"))
print("  Anteil Zeit in Carry: %.0f %%" % (100 * pc.mean()))
zeilen = []
for k in ("V3", "BT12"):
    rT = erg[("T Trend-Ensemble long, Vola-Ziel", k)]; rU = erg[("U 21-23 UTC long", k)]; rW = erg[("W Wochenend-Mitgehen 2R", k)]
    for name, r in [("BOT T+W+U", rT + rW + rU), ("BOT T+W+U+C", rT + rW + rU + rC), ("BOT T+W", rT + rW), ("BOT T+W+C", rT + rW + rC)]:
        for teil, m in [("2019-22", r.index.year <= 2022), ("2023-26", r.index.year >= 2023), ("letzte 12 M", r.index >= r.index[-1] - pd.Timedelta(days=365))]:
            zeilen.append(kz_tag(r[m], f"{name} [{k}] {teil}"))
print(pd.DataFrame(zeilen).drop(columns=["Jahre%"]).to_string(index=False))
# doppelte Kosten (V6 / BT24)
print("\nDoppelte Kosten:")
for k2, kost in [("V6", 6e-4), ("BT24", 24e-4)]:
    rT = tagesreihe(backtest(pT, K, kost)); rU = tagesreihe(backtest(pU, K, kost)); rW = wochenende(kost).reindex(tage).fillna(0)
    for name, r in [("T", rT), ("U", rU), ("W", rW), ("T+W+U", rT + rW + rU), ("T+W", rT + rW)]:
        print("  ", kz_tag(r, f"{name} [{k2}]"))
# Gewichts-Gitter (V3)
print("\nGewichte T/W/U (V3, mit C): CAGR / MaxDD / Sharpe / Jahre")
rT = erg[("T Trend-Ensemble long, Vola-Ziel", "V3")]; rU = erg[("U 21-23 UTC long", "V3")]; rW = erg[("W Wochenend-Mitgehen 2R", "V3")]
g = []
for a in (0.5, 1, 1.5):
    for b in (0.5, 1, 1.5):
        for cU in (0, 0.5, 1, 1.5):
            k_ = kz_tag(a * rT + b * rW + cU * rU + rC, ""); g.append((a, b, cU, k_["CAGR%"], k_["MaxDD%"], k_["Sharpe"], k_["Jahre%"]))
G = pd.DataFrame(g, columns=["T", "W", "U", "CAGR%", "MaxDD%", "Sharpe", "Jahre%"])
print(G.to_string(index=False))
print("Sharpe Spannweite %.2f - %.2f, Median %.2f; alle CAGR > 0: %s" % (G.Sharpe.min(), G.Sharpe.max(), G.Sharpe.median(), (G["CAGR%"] > 0).all()))
