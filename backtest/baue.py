# Baut pro Tagesdatei Sekunden-/Minutenkerzen und Volumenprofil, dann zusammenfuehren.
import glob, numpy as np, pandas as pd
S, M, V = [], [], []
syms = {}
for f in sorted(glob.glob("ticks/*.npz")):
    z = np.load(f); sym = str(z["symbol"])
    t = pd.DataFrame({"ts": z["ts"], "p": z["price"], "q": z["size"], "s": z["side"]})
    ny = pd.to_datetime(t["ts"].to_numpy(), utc=True).tz_convert("America/New_York")
    t["tag"] = (ny.tz_localize(None) + pd.Timedelta(hours=6)).values.astype("datetime64[D]").astype("int64")
    t["sek"] = t["ts"] // 1_000_000_000
    t["buy"] = np.where(t["s"] == 1, t["q"], 0); t["sell"] = np.where(t["s"] == -1, t["q"], 0)
    g = t.groupby("sek", sort=True)
    s = pd.DataFrame({"o": g["p"].first(), "h": g["p"].max(), "l": g["p"].min(), "c": g["p"].last(),
                      "v": g["q"].sum(), "buy": g["buy"].sum(), "sell": g["sell"].sum(), "tag": g["tag"].last()})
    s["sym"] = sym; S.append(s)
    t["pst"] = np.rint(t["p"] * 10).astype("int64")
    v = t.groupby(["tag", "pst"])["q"].sum().reset_index(); v["sym"] = sym; V.append(v)
sek = pd.concat(S).sort_index(); sek = sek[~sek.index.duplicated()]
sek.index.name = "sek"; sek.reset_index().to_parquet("sek.parquet")
sek["min"] = sek.index // 60 * 60
g = sek.groupby("min")
mn = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(),
                   "v": g["v"].sum(), "buy": g["buy"].sum(), "sell": g["sell"].sum(),
                   "sym": g["sym"].last(), "tag": g["tag"].last()})
mn.index.name = "t"; mn.reset_index().to_parquet("min.parquet")
vp = pd.concat(V).groupby(["tag", "sym", "pst"])["q"].sum().reset_index(); vp.to_parquet("vp.parquet")
print("Sekunden", len(sek), "Minuten", len(mn), "Handelstage", mn["tag"].nunique())
print("Tage mit Kontraktwechsel:", (mn.groupby("tag")["sym"].nunique() > 1).sum())
