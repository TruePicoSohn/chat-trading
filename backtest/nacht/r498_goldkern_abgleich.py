# Runde 498: Abgleich strategy.py (Gold-Kern fuer MT5) gegen die Forschungs-Signale (r481/r483) auf denselben M15-Kerzen aus Ticks.
import sys, importlib, numpy as np, pandas as pd
sys.path.insert(0, "nacht"); sys.path.insert(0, "mt5_bots/4_gold_kern")
from ict_bausteine import kerzen, bausteine
from r481_ict_grid import signale as ict_sig
from r483_indikatoren_ticks import indikatoren
st = importlib.import_module("strategy")
k = kerzen("XAU", 15); ny = pd.to_datetime(k.index, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
df = pd.DataFrame({"open": k.o.to_numpy(), "high": k.h.to_numpy(), "low": k.l.to_numpy(), "close": k.c.to_numpy()}, index=ny + pd.Timedelta(hours=7))
live = {}
for i in range(300, len(df)):
    s = st.check_signal(df.iloc[max(0, i - 598): i + 1])
    if s: live[int(k.index[i])] = (s["familie"], 1 if s["dir"] == "long" else -1)
b = bausteine(k); forsch = {}
for t_end, d, *_ in ict_sig(b, "MSS", "Asien", True, 900): forsch[t_end - 900] = ("MSS Asien", d)
E, I = indikatoren(k)
for name, kz, tr, fam in (("AsienRange", "NY", True, "AsienRange NY"), ("Vortag", "LondonOpen", False, "Vortag London")):
    sg = E[name]; m = (sg != 0) & I["kz"][kz] & np.isfinite(I["atr"]) & (I["adx"] > 20); m[:210] = False
    if tr: m &= ((sg == 1) & (I["c"] > I["e200"])) | ((sg == -1) & (I["c"] < I["e200"]))
    for j in np.flatnonzero(m): forsch.setdefault(int(I["t"][j]), (fam, int(sg[j])))
for fam in ("MSS Asien", "AsienRange NY", "Vortag London"):
    a = {t for t, v in live.items() if v[0] == fam}; b2 = {t for t, v in forsch.items() if v[0] == fam}
    print(f"{fam}: live-Modul {len(a)} | Forschung {len(b2)} | gemeinsam {len(a & b2)} ({len(a & b2) / max(1, len(b2)):.0%} der Forschungs-Signale)")
