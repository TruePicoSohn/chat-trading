# r628b: nur Information zu H4 (Kapitulations-Kauf, Regel unveraendert): (a) Notfall-Stop 1,5/2/3/5 % unter Einstieg (Tests, ob ein Stop fuer MT5/Prop die Kante zerstoert),
# (b) Korrelation der Tagesergebnisse mit MNQ Kern-Bot F5 (r606, eine Position) 2021-26, (c) gemeinsame Kurve.
import io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r628_kapitulation_pruefung.py").read().split("pd.set_option")[0], g)
t, O, z, im, lauf, kennz, aus = g["t"], g["O"], g["z"], g["im"], g["lauf"], g["kennz"], g["g"]["ausstieg"]
H4 = lauf(im & (z <= -4), 1, 60); pfo = lambda v: v[v > 0].sum() / -v[v < 0].sum()
print("(a) Notfall-Stop (2 Bp Kosten): PF 2021-23 / 2024-26, schlechtester Trade")
for sp in (None, 1.5, 2.0, 3.0, 5.0):
    X = H4.copy()
    if sp:
        X["brutto"] = [aus(int(r.j_ein), r.e, 1, r.e * (1 - sp / 100), np.nan, int(r.j_aus))[0] / r.e * 1e4 for r in X.itertuples()]
    a, b = kennz(X, 2.0, 2021, 2023), kennz(X, 2.0, 2024, 2026)
    print(f"  {'ohne Stop' if sp is None else f'Stop {sp} %':<10}: PF {a['PF']:.2f} / {b['PF']:.2f}, Sharpe {a['Sharpe']:.2f} / {b['Sharpe']:.2f}, schlechtester Trade {X.brutto.min() - 2:.0f} Bp")
m = g["g"]["m"]; PE = dict(m["BASIS"], eine=True); X = m["g2"]["regeln"](m["kandidaten"](PE, 2021, 2026), PE); mq = X.groupby("tag").usd.sum()
b4 = (pd.Series((H4.brutto - 2.0).values / 1e4 * H4.e.values * 0.1).groupby(H4.tag.values).sum())
tg0 = (pd.Timestamp("2021-01-01") - pd.Timestamp("2000-01-01")).days; tg1 = (pd.Timestamp("2026-10-31") - pd.Timestamp("2000-01-01")).days; werk = pd.Index(np.arange(tg0, tg1 + 1))   # ALLE Kalendertage (BTC auch am Wochenende)
A = pd.DataFrame({"MNQ": mq.reindex(werk, fill_value=0), "BTC": b4.reindex(werk, fill_value=0)})
print(f"\n(b) Korrelation Tagesergebnis MNQ F5 (3 MNQ) vs. H4 (0,1 BTC), alle Kalendertage 2021-01..2026-10: {A.corr().iloc[0, 1]:.3f}; Tage mit beiden Trades: {((A.MNQ != 0) & (A.BTC != 0)).sum()}")
for nm, y in (("MNQ F5 allein", A.MNQ), ("H4 0,1 BTC allein", A.BTC), ("MNQ + H4 0,1 BTC", A.MNQ + A.BTC), ("MNQ + H4 0,3 BTC", A.MNQ + 3 * A.BTC)):
    print(f"  {nm:<18}: Sharpe {y.mean() / y.std() * np.sqrt(365):.2f}, $/Monat {y.sum() / (len(y) / 30.44):,.0f}, max. Rueckgang {(y.cumsum() - y.cumsum().cummax()).min():,.0f} $")
