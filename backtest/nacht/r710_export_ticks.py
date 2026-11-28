# r710: Ticks fuer die Simulation des ATAS-Bots VAAbsorption (r699 Nutzer-Variante) exportieren + Python-Referenztrades.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
_m = {"__name__": "modul"}; exec(open("nacht/r699_va_absorption.py").read().split('\nif __name__ == "__main__":')[0], _m)
lade, TAGE, NUTZER = _m["lade"], _m["TAGE"], _m["NUTZER"]
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r710/"
BLOECKE = [("2025-03-03", "2025-03-14"), ("2026-02-02", "2026-02-13")]
out = pickle.load(open(S + "../r699_roh.pkl", "rb")); ref = []
for tag, res in out:
    a = res.get((1, NUTZER, "Haelfte POC + Runner"))
    if a is None: continue
    for r in a: ref.append(dict(tag=tag, t=int(r[0]), d=int(r[1]), pts=r[2], R=r[3]))
ref = pd.DataFrame(ref)
tage = []
for a, b in BLOECKE: tage += [x for x in TAGE if a <= x <= b and pd.Timestamp(x).weekday() < 5]
for tag in tage:
    D, inst = lade(tag)
    if D is None: continue
    ny0 = pd.Timestamp(tag, tz="America/New_York"); s0 = int((ny0 - pd.Timedelta(hours=6)).tz_convert("UTC").value); s1 = int((ny0 + pd.Timedelta(hours=17)).tz_convert("UTC").value)
    Dv, _ = lade((pd.Timestamp(tag) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), inst)
    A = pd.concat([x for x in (Dv, D) if x is not None]).sort_values("t", kind="stable"); A = A[(A.t >= s0) & (A.t < s1)]
    sd = np.select([A.side.values == "B", A.side.values == "A"], [1, -1], 0)
    pd.DataFrame({"t": A.t.values, "p": A.price.values, "s": A["size"].values, "sd": sd}).to_csv(S + f"ticks_{tag}.csv", index=False, header=False)
    print(tag, inst, len(A), flush=True)
r = ref[ref.tag.isin(tage)]; r.to_csv(S + "python_trades.csv", index=False); print("Referenztrades", len(r))
