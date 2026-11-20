# r558: Schwachstelle Seitwaerts-/Abwaertsjahre (2022, 2025-26). Trend-Ensemble auch SHORT?
#  T+-  : jede der 8 Regeln +1 (long-Bedingung) / -1 (Spiegel-Bedingung: unter SMA, Donchian-Tief, unter Wolke+Tenkan<Kijun) / 0 -> Mittel in [-1, 1]
#  Tlang: nur die langsamen Regeln (SMA100, Donchian 55/20, Ichimoku) long/short   (Hinweis: Auswahl nach Sichtung r554 -> nur als Vergleich)
#  T200 : Ensemble long; short nur wenn Kurs < SMA200
import sys; sys.path.insert(0, "nacht")
exec(open("nacht/r556_btc_bot.py").read().split("# ---- 500-EUR-Konto")[0].replace("print(pd.DataFrame(zeilen).to_string(index=False))", "").replace('print(f"Korrelation', 'pass #'))
cv = c.to_numpy(); sl = []; namen = []
for n in (20, 50, 100):
    sl.append(np.sign(c - c.rolling(n).mean()).fillna(0)); namen.append(f"SMA{n}")
for ne, na in [(10, 5), (20, 10), (20, 20), (55, 20)]:
    hi, lo, lo_e, hi_a = c.rolling(ne).max(), c.rolling(na).min(), c.rolling(ne).min(), c.rolling(na).max(); pl = np.zeros(len(c)); ps = np.zeros(len(c))
    for i in range(1, len(c)):
        pl[i] = 1 if cv[i] >= hi.iloc[i] else (0 if cv[i] <= lo.iloc[i] else pl[i - 1])
        ps[i] = -1 if cv[i] <= lo_e.iloc[i] else (0 if cv[i] >= hi_a.iloc[i] else ps[i - 1])
    sl.append(pd.Series(pl + ps, index=c.index)); namen.append(f"D{ne}/{na}")
sl.append(pd.Series(np.where((c > np.maximum(sa, sb)) & (ten > kij), 1, np.where((c < np.minimum(sa, sb)) & (ten < kij), -1, 0)), index=c.index)); namen.append("Ichi")
S = pd.concat(sl, axis=1); S.columns = namen
ens_ls = S.mean(axis=1); ens_lang = S[["SMA100", "D55/20", "Ichi"]].mean(axis=1)
unter200 = c < c.rolling(200).mean()
ens_200 = ens.where(~unter200, -S.clip(upper=0).abs().mean(axis=1))   # unter SMA200: Short-Anteil der Regeln, sonst Long-Ensemble
zeilen = []
for k in ("V3", "BT12"):
    rW = erg[("W Wochenend-Mitgehen 2R", k)]; rU = erg[("U 21-23 UTC long", k)]
    for name, e in [("T long (r556)", ens), ("T+- Ensemble L/S", ens_ls), ("Tlang L/S (Auswahl!)", ens_lang), ("T200 long / short unter SMA200", ens_200)]:
        rT = tagesreihe(backtest(tp((e * w).fillna(0)), K, KOSTEN[k]))
        zeilen.append(kz_tag(rT, f"{name} [{k}]"))
        zeilen.append(kz_tag(rT + rW + (rU if k == "V3" else 0), f"   BOT mit {name.split(' ')[0]} [{k}]"))
print(pd.DataFrame(zeilen).to_string(index=False))
