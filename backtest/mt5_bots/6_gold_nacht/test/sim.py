"""
Test des MT5-Gold-Bots (bot.py unveraendert) gegen nachgebautes MT5 (fake_mt5.py) auf Gold-1-Minuten-Kerzen.
Aufruf:  python sim.py <kerzen.csv (t UTC, o, h, l, c)> <referenz.csv> <arbeitsordner> [spread]
Serverzeit wird wie bei Vantage & Co. erzeugt (New York + 7 h). Jede Kerze: Stop-Pruefung zur Eroeffnung -> bot.zyklus() -> Stop im Kerzenverlauf.
"""
import os, sys, time, logging
import numpy as np, pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__)); BOT = os.path.dirname(HIER)
sys.path.insert(0, HIER)
import fake_mt5
sys.modules["MetaTrader5"] = fake_mt5

kerzen_csv, ref_csv, ordner = sys.argv[1], sys.argv[2], sys.argv[3]; spread = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
os.makedirs(ordner, exist_ok=True); os.chdir(ordner)
for f in ("bot_state.json", "trades.csv", "bot.log"):
    if os.path.exists(f): os.remove(f)
sys.path.insert(0, BOT)
import config, bot
for h in list(logging.getLogger().handlers):
    if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler): logging.getLogger().removeHandler(h)

K = pd.read_csv(kerzen_csv)
ny = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
server = ((ny + pd.Timedelta(hours=config.SERVER_MINUS_NY_H)) - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
t = np.asarray(server, dtype=np.int64); o, h, l, c = (K[x].to_numpy(float) for x in "ohlc")
W = fake_mt5.Welt(t, o, h, l, c, spread=spread); fake_mt5.W = W
st = {"tag": "", "entschieden": False, "offen_ticket": None}
t0 = time.time()
for i in range(len(t)):
    W.i = i; W.preis = o[i]
    fake_mt5.stops_eroeffnung()
    bot.zyklus(int(t[i]), st)
    fake_mt5.stops_kerze()
    if i % 1_000_000 == 0: print(f"  {i:,} Kerzen, {time.time() - t0:.0f} s", flush=True)
print(f"fertig: {len(t):,} Kerzen in {time.time() - t0:.0f} s, Fuellungen {len(W.fills)}, offene Positionen am Ende {len(W.pos)}")

# Trades aus den Fuellungen
z = []; ein = None
for f in W.fills:
    if f[1] == "ein": ein = f; continue
    if ein is not None:
        nyt = pd.Timestamp(ein[0] - config.SERVER_MINUS_NY_H * 3600, unit="s"); tag = (nyt + pd.Timedelta(hours=6)).date()
        z.append((tag, ein[3], ein[5], f[5], f[2], ein[3] * (f[5] - ein[5]))); ein = None
B = pd.DataFrame(z, columns=["tag", "richtung", "ein", "aus", "grund", "pnl"]); B.to_csv("bot_trades.csv", index=False)
R = pd.read_csv(ref_csv); R["tag"] = pd.to_datetime(R.tag).dt.date
M = R.merge(B, on="tag", how="outer", suffixes=("_ref", "_bot"), indicator=True); beide = M[M._merge == "both"]
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum()
print(f"MT5-Bot: {len(B)} Trades | Referenz: {len(R)} | beide {len(beide)} | nur Referenz {(M._merge == 'left_only').sum()} | nur Bot {(M._merge == 'right_only').sum()}")
if len(beide):
    print(f"  gleiche Richtung {100 * (beide.richtung_ref == beide.richtung_bot).mean():.1f} %, Einstieg gleich {100 * (abs(beide.ein_ref - beide.ein_bot) < 1e-6).mean():.1f} %, "
          f"Ausstieg |Diff| <= 0,1: {100 * (abs(beide.aus_ref - beide.aus_bot) <= 0.1 + 1e-9).mean():.1f} %")
print(f"  PF brutto Bot {pf(B.pnl.values - spread * 0):.2f} / Referenz {pf(R.pnl.values):.2f}; mit 0,42 $/oz: Bot {pf(B.pnl.values - 0.42):.2f}")
abw = M[(M._merge != "both") | (abs(M.aus_ref - M.aus_bot) > 0.1 + 1e-9) | (M.richtung_ref != M.richtung_bot)]
if len(abw): print("  Abweichungen:"); print(abw.head(15).to_string(index=False))
