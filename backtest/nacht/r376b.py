# Runde 376b: London Walk-Forward (monatlich auf 3 Monaten neu optimiert, nur ungesehener Folgemonat) – Kennzahlen + Lucid. Einzige Sitzung, die beide Permutationstests bestand.
import sys; sys.argv = ["x"]
exec(open("nacht/r376.py").read().split("\nif __name__ == ")[0])
from metriken import kennzahlen
src9 = open("nacht/r369.py").read(); exec("def lucid" + src9.split("def lucid")[1].split("K = []; LU = []")[0])
DATA.extend((tg, px, ts, te) for tg, px, ts, sz, sg, ts0, te, vor in tage("London")); MON = [d[0][:7] for d in DATA]
G = alle_tage(set(), 0); um = sorted(set(MON)); v_tag = {}; K = []
for i in range(3, len(um)):
    tr = [d for d, m in enumerate(MON) if m in um[i - 3:i]]; c = int(np.argmax([pf(np.concatenate([G[d][c] for d in tr])) for c in range(len(GRID))]))
    for d, m in enumerate(MON):
        if m == um[i]: v_tag[DATA[d][0]] = G[d][c]
alle = sorted(v_tag); v = np.concatenate([v_tag[t] for t in alle]); dd = np.concatenate([[t] * len(v_tag[t]) for t in alle])
for m in (1, 2): K.append(kennzahlen(v * m, dd, alle, f"London Walk-Forward {m} MNQ"))
pd.set_option("display.width", 400); pd.set_option("display.max_columns", 30); print(pd.DataFrame(K).to_string(index=False))
pe = np.array([v_tag[t].sum() for t in alle]); te_ = np.array([min(0, np.cumsum(np.r_[0, v_tag[t]]).min()) for t in alle])
print("Monate (1 MNQ):", pd.Series(pe, index=pd.to_datetime(alle)).resample("ME").sum().round().astype(int).to_dict())
print(pd.DataFrame([dict(**lucid(None, pe * m, te_ * m, m)) for m in (1, 2, 3)]).to_string(index=False))
