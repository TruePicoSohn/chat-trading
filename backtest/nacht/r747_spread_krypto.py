# r747: Wie viel Spread vertragen ETH-Kapitulation und BTC US-Vormittag? (Nutzer: Vantage-Tester zeigt ETH-Spread ~0,41 %)
# Kosten je Runde (Spread + Gebuehr) in % vom Kurs: 0,08 (bisherige Annahme) bis 0,50. 2021-01..2026-10 wie r742.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
VON, BIS = pd.Timestamp("2021-01-04"), pd.Timestamp("2026-10-31")
g30 = {"__name__": "modul"}; s30 = open("nacht/r730_btc_laenger.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s30[:s30.index('print("FAMILIE A')], g30)
def kap(sym):
    t, O, zz = g30["lade_B"](sym); out = []; frei = -1
    for i in np.flatnonzero(zz <= -4):
        if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
        if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 3600)) > 300: continue
        d = pd.Timestamp(int(t[je]), unit="s")
        if VON <= d <= BIS: out.append((O[jx] - O[je]) / O[je])
        frei = jx
    return np.array(out)
g74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g74); g74["ZEITEN"] = [30600, 34200, 39600, 57600, 61200]
M = g74["markt"]("BTC"); T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k0 = T.k30600.values; k1 = T.k39600.values; kx = T.k57600.values
lang = (M["tsr"](39600) - M["tsr"](30600)) / 82800.0; r = np.where((k0 > a) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)
tag = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.dabs.values, unit="D")
def btc_brutto(kk, st):
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > kk * atrv * np.sqrt(lang)) & (tag >= VON) & (tag <= BIS); i = np.flatnonzero(ok)
    d = np.sign(r[i]).astype(np.int64); preis = M["MO"][k1[i]]
    return M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * st, M["MO"], M["MH"], M["ML"]) / preis
eth = kap("ETH"); b1 = btc_brutto(1.0, 0.5); b2 = btc_brutto(1.5, 0.0); btc = np.concatenate([b1, b2])
def pf(x): return x[x > 0].sum() / -x[x < 0].sum()
print(f"ETH-Kapitulation: {len(eth)} Trades, Schnitt brutto {100*eth.mean():.3f} % je Trade | BTC Vormittag (Teil 1+2): {len(btc)} Trades, Schnitt brutto {100*btc.mean():.3f} %\n")
print("Kosten je Runde | ETH PF | ETH Schnitt netto | BTC PF | BTC Schnitt netto")
for k in [0.0008, 0.0015, 0.002, 0.003, 0.004, 0.005]:
    print(f"   {100*k:.2f} %      |  {pf(eth-k):.2f}  |   {100*(eth-k).mean():+.3f} %      |  {pf(btc-k):.2f}  |   {100*(btc-k).mean():+.3f} %")
print(f"\nGewinnschwelle (Schnitt netto = 0): ETH bei {100*eth.mean():.2f} % Kosten je Runde, BTC bei {100*btc.mean():.2f} %")
