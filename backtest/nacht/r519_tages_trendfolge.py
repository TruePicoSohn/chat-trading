# Runde 519: Klassische Tages-Trendfolge (Zeitreihen-Momentum) auf Gold 2013-2026 (13 Jahre HistData-Ticks + Binance 2026) und NAS100 2017-2025 (Ticks),
# Tagesschluss = letzter Kurs vor 17:00 NY (aus den 1-s-Balken). Signal am Schluss Tag t bestimmt die Position fuer Tag t+1 (kein Vorgriff).
# Regeln: Kurs ueber/unter SMA(n) n = 20/50/100/200 und Momentum (Kurs vs. vor n Tagen) n = 20/60/120/250; Varianten Long/Short und nur Long.
# Kosten: Spread je Positionswechsel (Gold 0,35 $, NAS100 2 Pkt) + Finanzierung CFD-Annahme 4 %/Jahr auf Long, 1 %/Jahr auf Short. Vergleich: Kaufen und Halten.
import numpy as np, pandas as pd
QUELLEN = {"Gold": [f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25)] + ["XAU"], "NAS100": [f"NQH{j}" for j in range(17, 26)]}
SPREAD = {"Gold": 0.35, "NAS100": 2.0}
for markt, qs in QUELLEN.items():
    teile = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        tag = (ny + pd.Timedelta(hours=7)).strftime("%Y-%m-%d")      # Handelstag endet 17:00 NY
        teile.append(pd.Series(k.c.to_numpy(), index=tag).groupby(level=0).last())
    C = pd.concat(teile); C = C[~C.index.duplicated(keep="last")].sort_index(); C.index = pd.to_datetime(C.index); C = C[C.index.dayofweek < 5]
    r = C.diff()                                                     # Tagesbewegung in Preis-Einheiten (fuer Kosten in Punkten)
    ret = C.pct_change()
    jahre = C.index.year; zeilen = []
    for art, n in [("SMA", n) for n in (20, 50, 100, 200)] + [("MOM", n) for n in (20, 60, 120, 250)]:
        ref = C.rolling(n).mean() if art == "SMA" else C.shift(n)
        sig = np.sign(C - ref)
        for modus in ("LS", "L"):
            pos = sig.clip(lower=0) if modus == "L" else sig
            pos = pos.shift(1).fillna(0)                             # Position fuer Tag t+1
            wechsel = pos.diff().abs().fillna(0)
            kost = wechsel * SPREAD[markt] / C.shift(1) + np.where(pos > 0, 0.04, np.where(pos < 0, 0.01, 0.0)) / 252
            netto = pos * ret - kost
            j = netto.groupby(jahre).apply(lambda x: (1 + x.fillna(0)).prod() - 1)
            zeilen.append(dict(regel=f"{art}{n} {modus}", **{str(k): v for k, v in j.items()}, gesamt=(1 + netto.fillna(0)).prod() - 1,
                               sharpe=netto.mean() / netto.std() * np.sqrt(252), jahre_plus=int((j > 0).sum()), wechsel_jahr=wechsel.sum() / (len(C) / 252)))
    bh = ret.groupby(jahre).apply(lambda x: (1 + x.fillna(0)).prod() - 1)
    Z = pd.DataFrame(zeilen).set_index("regel"); jcols = [str(k) for k in bh.index]
    print(f"\n===== {markt}: {C.index[0]:%Y-%m} .. {C.index[-1]:%Y-%m}, {len(C)} Tage (Jahre mit Luecken: Gold fehlt nichts 2013-2026) =====")
    print("Kaufen+Halten: " + " ".join(f"{k}:{v:+.0%}" for k, v in bh.items()) + f" | gesamt {(1 + ret.fillna(0)).prod() - 1:+.0%}")
    print(Z[jcols + ["gesamt", "sharpe", "jahre_plus", "wechsel_jahr"]].to_string(float_format=lambda v: f"{v:+.0%}" if abs(v) < 50 else f"{v:.0f}"))
    Z.to_csv(f"nacht/r519_{markt}.csv")
