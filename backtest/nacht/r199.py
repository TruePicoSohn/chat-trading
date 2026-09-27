# Runde 199: TradingView-Export der ChatGPT ORB Pro (3 Kontrakte, 14.-25.09.2026) Trade fuer Trade gegen echte Ticks (MNQ.v.0) nachrechnen.
# Regel wie r193: Box 09:15-09:30, erster 5m-Schluss ausserhalb (letzter Tick vor 09:35, 09:40, ...), Einstieg erster Tick danach +1 Tick,
# Stop 30 Pkt vom Einstieg (Fuellung Stop -1 Tick, bei Luecke Tickpreis), raus 16:00 (erster Tick -1 Tick). 3 Kontrakte.
import numpy as np, pandas as pd, os
K = 3; STOP = 30.0; T = 0.25
tv = pd.read_csv(os.environ["TVCSV"])
tv = tv[tv.Type.str.startswith("Entry")].merge(tv[tv.Type.str.startswith("Exit")], on="Trade number", suffixes=("_e", "_x"))
def ticks(dt):
    fs = [f"daten/ticks_MNQ/trades/{dt}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{dt}.parquet"]
    fs = [f for f in fs if os.path.exists(f)]
    if len(fs) < 2: return None
    d = pd.concat([pd.read_parquet(f) for f in fs]).sort_values("t", kind="stable")
    ny = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
    d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60 + ny.dt.second + ny.dt.microsecond / 1e6).to_numpy()
    return d.reset_index(drop=True)
zeilen = []
for _, r in tv.iterrows():
    dt = r["Date and time_e"][:10]; d = ticks(dt)
    tvE, tvX, tvP = r["Price USD_e"], r["Price USD_x"], r["Net PnL USD_e"]
    tvDir = 1 if "long" in r["Type_e"] else -1
    if d is None:
        zeilen.append(dict(Tag=dt, TV_Richtung="L" if tvDir > 0 else "S", TV_Ein=tvE, TV_Aus=tvX, TV_USD=tvP, Tick="keine Ticks 09:14-12:00")); continue
    p, s = d.price.to_numpy(), d.s.to_numpy()
    box = (s >= 9.25 * 3600) & (s < 9.5 * 3600); H, L = p[box].max(), p[box].min()
    res = None
    for m in range(9 * 60 + 35, 16 * 60, 5):
        i = np.searchsorted(s, m * 60) - 1; c = p[i]
        dr = 1 if c > H else -1 if c < L else 0
        if dr == 0: continue
        j = i + 1; e = p[j] + dr * T; sl = e - dr * STOP; ende = np.searchsorted(s, 16 * 3600)
        seg = p[j:ende]; hit = np.nonzero(seg <= sl if dr > 0 else seg >= sl)[0]
        if len(hit): k = j + hit[0]; x = (min(p[k], sl) - T) if dr > 0 else (max(p[k], sl) + T); grund = "Stop"
        else: k = ende; x = p[ende] - dr * T; grund = "16:00"
        hh = lambda sec: f"{int(sec // 3600):02d}:{int(sec % 3600 // 60):02d}:{int(sec % 60):02d}"
        usd = ((x - e) * dr * 2.0 - 2.48) * K
        res = dict(Richtung="L" if dr > 0 else "S", Ein=e, Ein_Zeit=hh(s[j]), Aus=x, Aus_Zeit=hh(s[k]), Grund=grund, USD=round(usd, 2)); break
    zeilen.append(dict(Tag=dt, TV_Richtung="L" if tvDir > 0 else "S", TV_Ein=tvE, TV_Aus=tvX, TV_USD=tvP, Box=f"{L}-{H}",
                       **({"Tick": "kein Signal"} if res is None else {("Tick_" + k2): v for k2, v in res.items()})))
Z = pd.DataFrame(zeilen); pd.set_option("display.width", 250); print(Z.to_string(index=False))
ok = Z.dropna(subset=["Tick_USD"]) if "Tick_USD" in Z else Z.iloc[0:0]
print(f"\nVergleichbare Tage {len(ok)}: TV Summe {ok.TV_USD.sum():+,.2f} $ | Ticks Summe {ok.Tick_USD.sum():+,.2f} $ | gleiche Richtung {(ok.TV_Richtung == ok.Tick_Richtung).mean():.0%}")
print(f"Ganzer TV-Export: {len(Z)} Trades, Summe {Z.TV_USD.sum():+,.2f} $")
