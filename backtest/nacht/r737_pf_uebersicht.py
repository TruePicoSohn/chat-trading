# r737: PF-Uebersicht der besten BTC/ETH- und Oel-Kandidaten (beschreibend, keine neue Regel): je Block und gesamt.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r730_btc_laenger.py").read(); g = {"__name__": "modul"}
exec(src[:src.index('print("FAMILIE A')], g)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12) if len(v) else np.nan
BL = [("2017-18", 2017, 2018), ("2019-20", 2019, 2020), ("2021-22", 2021, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
def zeile(nm, net, j):
    bl = " | ".join(f"{n} {pf(net[(j >= a) & (j <= e)]):.2f}" for n, a, e in BL if ((j >= a) & (j <= e)).any())
    print(f"{nm:44s} gesamt PF {pf(net):.2f} ({len(net)} Trades, {len(net) / ((j.max() - j.min() + 1)):.0f}/Jahr) | {bl}")
print("BTC/ETH:")
DB = {s: g["lade_B"](s) for s in ("BTC", "ETH")}
for s in ("BTC", "ETH"):
    for k in (4.0, 8.0): zeile(f"{s} Kapitulations-Kauf 60 Min ({k:.0f} Bp)", *g["familie_B"](*DB[s], 60, k, 0.0005))
MA = {s: g["m74"]["markt"](s) for s in ("BTC", "ETH")}
for s in ("BTC", "ETH"):
    for art, nm in (("Grundregel", "US-Vormittag 11:00-16:00 (8 Bp)"), ("A1", "US-Vormittag, Longs bis 20:00 (8 Bp)")):
        zeile(f"{s} {nm}", *g["familie_A"](MA[s], art, 0.0005))
# Oel: Trend 60 + Carry (r712) und Vol-gesteuert (r734), Ergebnis je Trade in $ fuer 1 MCL (100 bbl) bzw. 1 MCL x Vol-Faktor
print("\nOel (NYMEX-Crude gerollt, Kosten 0,035 $/bbl je Seite wie r712):")
m = {"__name__": "modul"}; exec(open("nacht/r712_oel_tag.py").read().split('\nif __name__ == "__main__":')[0], m)
with contextlib.redirect_stdout(io.StringIO()):
    F = m["lade_futures"](); pnl, roll = m["tagesergebnis"](F)
datum = pd.DatetimeIndex(F.datum); preis = np.nancumsum(np.nan_to_num(pnl))
s60 = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); s20 = pd.Series(pnl).rolling(20, min_periods=15).std().to_numpy()
tc = np.nan_to_num(np.sign(preis - np.r_[np.full(60, np.nan), preis[:-60]])); cc = np.sign(np.nan_to_num(F.c1.values - F.c2.values)); basis = np.where(tc == cc, tc, 0.0)
vol = basis * np.nan_to_num(np.clip(s60 / s20, 0.5, 2.0), nan=1.0)
def trades_oel(pos):
    p = np.r_[0.0, pos[:-1]]; tag = p * np.nan_to_num(pnl) * 100 - 0.5 * 0.035 * 100 * np.abs(np.diff(np.r_[0.0, pos])) - 0.035 * 100 * np.abs(p) * roll
    seg = np.cumsum(np.r_[True, np.sign(p[1:]) != np.sign(p[:-1])]); df = pd.DataFrame(dict(seg=seg, p=p, u=tag, j=datum.year))
    T = df[df.p != 0].groupby("seg").agg(u=("u", "sum"), j=("j", "first")); return T.u.values, T.j.values
for nm, pos in (("Trend 60 + Carry (1 MCL)", basis), ("Trend 60 + Carry vol-gesteuert", vol)):
    u, j = trades_oel(pos)
    for per, a, e in (("1986-2005 Entwicklung", 1986, 2005), ("2006-2024 Test", 2006, 2024), ("2006-2011", 2006, 2011), ("2012-2017", 2012, 2017), ("2018-2024", 2018, 2024)):
        x = u[(j >= a) & (j <= e)]; print(f"  {nm:32s} {per:22s} PF {pf(x):.2f} ({len(x)} Trades, {x.sum():+,.0f} $)")
