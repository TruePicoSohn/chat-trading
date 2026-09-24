import pandas as pd, numpy as np, sys
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
e = pd.read_pickle(sys.argv[1])
e["minpf"] = e[["pf1", "pf2"]].min(axis=1)
print(e.groupby("fam").agg(varianten=("n", "size"), pf_median=("pf", "median"),
      beide_ueber_115=("minpf", lambda x: round((x > 1.15).mean(), 3)),
      beide_ueber_13=("minpf", lambda x: round((x > 1.3).mean(), 3))))
ok = e[(e.n1 >= 30) & (e.n2 >= 30)].sort_values("minpf", ascending=False)
drop = [c for c in ["usd", "minpf"] if c in ok]
print(ok.drop(columns=drop).head(int(sys.argv[2]) if len(sys.argv) > 2 else 25).round(2).to_string())
