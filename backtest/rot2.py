exec(open("rot.py").read().split('print("Varianten:"')[0])
from collections import Counter
cols = list(R.columns)
def rot(L, K, score="sum"):
    out = {}; wahl_log = []
    for i in range(L, len(R)):
        blk = R.iloc[i - L:i][cols]
        vor = blk.sum() if score == "sum" else blk.sum() / (blk.std() * np.sqrt(L) + 1e-9)
        akt = N.iloc[i - L:i][cols].sum() >= L
        w = vor[akt].sort_values(ascending=False).index[:K]
        out[R.index[i]] = R.iloc[i][list(w)].mean(); wahl_log += list(w)
    return pd.Series(out), wahl_log
for score in ("sum", "sharpe"):
    for L in (6, 9, 12, 15, 18):
        z = []
        for K in (1, 3, 5, 10, 20):
            s, _ = rot(L, K, score)
            z.append(f"K{K}: {s.mean():+.2f} ({(s>0).mean():.0%})")
        print(f"{score:6s} L={L:2d}  " + " | ".join(z))
s, log = rot(12, 5)
print("\nGewaehlte Maerkte (L=12, K=5):", Counter(k[0] for k in log))
print("Gewaehlte Familien:", Counter(k[1].split(" {")[0].split(" 1")[0] for k in log).most_common(8))
print("R je Jahr:", s.groupby(s.index.year).sum().round(1).to_dict())
print("Handelbare Monate ab", s.index[0])
