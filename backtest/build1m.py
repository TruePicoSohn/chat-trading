# Minutenkerzen je Markt: nur Outright-Kontrakte, pro Handelstag der Hauptkontrakt.
import io, numpy as np, pandas as pd, zstandard
def lies(pfad):
    df = pd.read_csv(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(open(pfad, "rb"))),
                     usecols=["ts_event", "open", "high", "low", "close", "volume", "symbol"])
    df = df[~df["symbol"].str.contains("-| ", regex=True)]
    for c in ("open", "high", "low", "close"): df[c] = df[c] / 1e9
    df["t"] = (df["ts_event"] // 1_000_000_000).astype("int64")
    return df.rename(columns={"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v", "symbol": "sym"})
def tagesfront(df):
    ny = pd.to_datetime(df["t"].to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    df["tag"] = (ny.tz_localize(None) + pd.Timedelta(hours=6)).values.astype("datetime64[D]").astype("int64")
    front = df.groupby(["tag", "sym"])["v"].sum().reset_index().sort_values("v").groupby("tag").tail(1)
    df = df.merge(front[["tag", "sym"]], on=["tag", "sym"])
    return df.sort_values("t").drop_duplicates("t")[["t", "o", "h", "l", "c", "v", "sym", "tag"]]
for m, f in (("MNQ", "hist_MNQ_1m.csv.zst"), ("ES", "hist_ES_1m.csv.zst"), ("MCL", "hist_MCL_1m.csv.zst")):
    d = tagesfront(lies(f)); d.to_parquet(f"m1_{m}.parquet"); print(m, len(d), d["tag"].nunique(), "Tage")
alt = tagesfront(lies("hist_1m.csv.zst"))
neu = pd.read_parquet("min.parquet")[["t", "o", "h", "l", "c", "v", "sym", "tag"]]
g = pd.concat([alt[alt["t"] < neu["t"].min()], neu]).sort_values("t")
g.to_parquet("m1_MGC.parquet"); print("MGC", len(g), g["tag"].nunique(), "Tage")
