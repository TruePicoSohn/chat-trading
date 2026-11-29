# r743: Nutzer "kann man BTC und ETH zusammen handeln?" - beschreibend, % vom Konto ohne Zinseszins, 2021-01..2026-10:
# BTC Vormittag (beide Schwellen) + ETH Kapitulation (r742), und Kapitulations-Kauf auf BTC UND ETH (je 20 % Positionswert, ohne Stop).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
S = pd.read_csv("nacht/r742_tage.csv", index_col=0, parse_dates=True)
g30 = {"__name__": "modul"}; s30 = open("nacht/r730_btc_laenger.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s30[:s30.index('print("FAMILIE A')], g30)
t, O, zz = g30["lade_B"]("BTC"); out = []; frei = -1
for i in np.flatnonzero(zz <= -4):
    if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
    je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
    if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 3600)) > 300: continue
    out.append((pd.Timestamp(int(t[je]), unit="s").normalize(), 100 * 0.20 * ((O[jx] - O[je]) / O[je] - 0.0008))); frei = jx
S["BTC Kapitulation"] = pd.Series([v for _, v in out], index=[d for d, _ in out]).groupby(level=0).sum().reindex(S.index).fillna(0.0)
def kz(x):
    h = x[x != 0]; eq = x.cumsum(); mon = x.groupby(x.index.to_period("M")).sum(); j = x.groupby(x.index.year).sum()
    return dict(PF=round(h[h > 0].sum() / -h[h < 0].sum(), 2), je_Jahr=round(j.mean(), 1), Rueckgang=round((eq.cummax() - eq).max(), 1), schlechtester_Tag=round(x.min(), 1),
                Monate_plus=round(100 * (mon > 0).mean()), Sharpe=round(x.mean() / x.std() * np.sqrt(365), 2), Jahre=" | ".join(f"{y}: {v:+.1f}" for y, v in j.items()))
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
R = pd.DataFrame({nm: kz(x) for nm, x in (("BTC Vormittag", S["BTC Vormittag"]), ("ETH Kapitulation", S["ETH Kapitulation"]), ("BTC Kapitulation", S["BTC Kapitulation"]),
     ("BTC Vormittag + ETH Kapitulation", S["BTC Vormittag"] + S["ETH Kapitulation"]), ("Kapitulation BTC + ETH", S["BTC Kapitulation"] + S["ETH Kapitulation"]),
     ("alle drei Krypto", S["BTC Vormittag"] + S["ETH Kapitulation"] + S["BTC Kapitulation"]))}).T
print(R.to_string())
gl = (S["BTC Kapitulation"] != 0) & (S["ETH Kapitulation"] != 0)
print(f"\nKorrelation BTC Vormittag / ETH Kapitulation {S['BTC Vormittag'].corr(S['ETH Kapitulation']):+.2f}; BTC Kapitulation / ETH Kapitulation {S['BTC Kapitulation'].corr(S['ETH Kapitulation']):+.2f}")
print(f"Tage, an denen beide Kapitulations-Kaeufe handeln: {int(gl.sum())} von {int((S['ETH Kapitulation'] != 0).sum())} ETH-Tagen")
