# Runde 448: ROBUSTE GENETISCHE PROGRAMMIERUNG AUF 5 JAHREN echter MNQ-1-Min-Daten (2021-09..2026-09, Globex, Databento) + BTC-Vorlauf (Binance ab 2021-09).
#   Wie r437 (Fitness = schlechtester PF von 3 Lern-Bloecken, gedeckelt 4), aber Bloecke = je ~11 Monate (2021-24), Mindest 3 Trades/Tag je Block.
#   Teil 2 = ca. 2024-07..2025-07, Endtest Teil 3 = ca. 2025-07..2026-09. Ohne Orderflow-Delta (nicht in 5-Jahres-Daten). Eichung: gleiche Evolution auf gemischten Kerzen.
import sys; _s = open("nacht/r437_genetik_robust.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def lade5():
    x = pd.read_parquet("daten/hist/m1_MNQ.parquet"); ny = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    td = (ny + pd.Timedelta(hours=6)).dt.date.astype(str); x["td"] = td.to_numpy(); x["tod"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); x.loc[x.tod >= 1080, "tod"] -= 1440
    haupt = x.groupby("td").sym.agg(lambda s: s.value_counts().index[0]); x = x[x.sym.to_numpy() == haupt.reindex(x.td).to_numpy()]
    x = x[(x.tod >= -360) & (x.tod < 1020)]; n = x.groupby("td").size(); x = x[x.td.isin(n[n >= 600].index)]
    dl = sorted(x.td.unique()); k = {d: i for i, d in enumerate(dl)}; tag = x.td.map(k).to_numpy(np.int64)
    pv = (x.c * x.v).groupby(tag).cumsum().to_numpy() / np.maximum(x.v.groupby(tag).cumsum().to_numpy(), 1)
    B = dict(O=x.o.to_numpy(float), H=x.h.to_numpy(float), L=x.l.to_numpy(float), C=x.c.to_numpy(float), V=x.v.to_numpy(float), DL=np.zeros(len(x)), tod=x.tod.to_numpy(np.int64), tag=tag, vwap=pv.astype(np.float32))
    return B, x.t.to_numpy(np.int64), [f"x/{d}.parquet" for d in dl]
if __name__ == "__main__":
    pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 220)
    B, t, DATEN = lade5(); print(f"5 Jahre: {len(B['O'])} Kerzen, {len(DATEN)} Tage {DATEN[0][2:12]} .. {DATEN[-1][2:12]}", flush=True)
    tg = B["tag"]; tage = np.unique(tg); g1 = tage[int(len(tage) * 0.55)]; g2 = tage[int(len(tage) * 0.75)]
    print(f"Teil 1 bis {DATEN[g1][2:12]}, Teil 2 bis {DATEN[g2][2:12]}, Endtest bis {DATEN[-1][2:12]}", flush=True)
    R = lauf2(B, t, "ECHT 5 Jahre", list(range(301, 313))); R.to_csv("nacht/r448_genetik_5j.csv", index=False)
    print(R.sort_values("PF2", ascending=False).head(15).round(2).to_string(index=False), flush=True)
    Z = lauf2(mischen(B, np.random.default_rng(448)), t, "ZUFALL 5 Jahre (Kerzen je Tag gemischt)", list(range(401, 413))); Z.to_csv("nacht/r448_genetik_5j_zufall.csv", index=False)
