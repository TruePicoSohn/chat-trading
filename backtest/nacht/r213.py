# Runde 213: Kandidaten aus r212 (auf Ticks gelernt, 2021-25 bestanden) als ECHTE Bausteine (nur 1. Signal je Tag) pruefen:
#  W = Three White Soldiers/Black Crows 1m GEGEN, Vorboerse, Filter R:15m-EMA20, raus 16:10
#  W0 = dieselbe ohne Filter | T = Turtle 20 5m mit |Trend|>=3, NY-Vormittag, raus 16:10 | K = Keltner 5m |Trend|>=3 RTH 1R
import numpy as np, pandas as pd
S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl")
cols = ["einstieg", "j", "dr", "stop", "sitzung", "tag", "R:15m-EMA20", "B:Staerke |Trend|>=3", "bis 16:10|gegen", "bis 16:10|mit", "1R|mit"]
T = pd.read_parquet("nacht/r207_trades.parquet", columns=cols)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def baustein(name, ein, sitz, filt, spalte):
    X = T[(T.einstieg == ein) & (T.sitzung.isin(sitz))]
    if filt: X = X[X[filt].astype(bool)]
    X = X.dropna(subset=[spalte]).sort_values("j")
    alle = X[spalte].to_numpy(); erst = X.groupby("tag").head(1); v = erst[spalte].to_numpy(); j = erst.tag.str[:4].to_numpy()
    print(f"{name}: alle Signale N {len(alle)} PF {pf(alle):.2f} | NUR 1. Signal/Tag N {len(v)} PF {pf(v):.2f} Summe {v.sum():+,.0f} $ Ø Stop {erst.stop.mean():.0f} Pkt | " +
          " ".join(f"{y}:{pf(v[j == y]):.2f}" for y in sorted(set(j))))
    ny = pd.to_datetime(b["t"][erst.j.to_numpy()] + 60, unit="s", utc=True).tz_convert("America/New_York")
    return pd.DataFrame({"s": name, "dt": erst.tag.to_numpy(), "ein": (ny.hour * 60 + ny.minute).to_numpy(), "aus": 970,
                         "dr": erst.dr.to_numpy() * (-1 if spalte.endswith("gegen") else 1), "usd": v, "mae": erst.stop.to_numpy() * 2.0})
W = baustein("W", "Kerze Three White Soldiers / Black Crows 1m", ["Vorboerse"], "R:15m-EMA20", "bis 16:10|gegen")
W0 = baustein("W0", "Kerze Three White Soldiers / Black Crows 1m", ["Vorboerse"], None, "bis 16:10|gegen")
Tt = baustein("T", "Turtle 20 5m", ["NY-Vormittag"], "B:Staerke |Trend|>=3", "bis 16:10|mit")
K = baustein("K", "Keltner-Ausbruch 5m", ["NY-Vormittag", "NY-Nachmittag"], "B:Staerke |Trend|>=3", "1R|mit")
pd.concat([W, W0, Tt, K]).to_pickle("nacht/r213_bausteine.pkl")
