# Runde 507b: Die drei MT5-Bots des Nutzers UNVERAENDERT auf HistData-TICKS 2023-01..2025-11 (Gold, Silber, EURUSD; Bid/Ask-Mitte),
# gleiche Mechanik wie r468 (Kerzen auf Serverzeit NY+7, Einstieg erster Tick der Folgekerze, Stop/Ziel Tick fuer Tick, Kosten wie r468).
# Aufruf: python nacht/r507_bots_2023_2025.py BOT ASSET[:TF][,ASSET2[:TF]] TF    (ASSET: XAU, XAG, EUR)
import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
import r468_mt5_bots_ticks as b
P = os.environ.get("PERIODE", "")   # z. B. 1315 -> Ordner daten/ticks_XAUUSD_hd1315 (andere Jahre)
b.ASSETS.update({"XAU": ("daten/ticks_XAUUSD_hd" + P, "metall", 0.30), "XAG": ("daten/ticks_XAGUSD_hd" + P, "metall", 0.03), "EUR": ("daten/ticks_EURUSD_hd", "fx", 0.00010),
                 "GBP": ("daten/ticks_GBPUSD_hd", "fx", 0.00012), "JPY": ("daten/ticks_USDJPY_hd", "fx", 0.012)})
bot, tf = sys.argv[1], sys.argv[3]
tfs = {a.split(":")[0]: (a.split(":")[1] if ":" in a else tf) for a in sys.argv[2].split(",")}; assets = list(tfs)
cfg, st = b.lade_bot(bot); kurse = {a: b.lade_ticks(a) for a in assets}
if bot == "divergenz":
    sigs = {assets[0]: b.signale(bot, cfg, st, b.kerzen(assets[0], tfs[assets[0]]), b.kerzen(assets[1], tfs[assets[1]]))}
else:
    sigs = {a: b.signale(bot, cfg, st, b.kerzen(a, tfs[a])) for a in assets}
alle = [x for a in sigs for x in b.handel(bot, cfg, a, sigs[a], *kurse[a])]
ok = b.portfolio(bot, cfg, alle, kurse)
z = {"bot": bot, "assets": "+".join(f"{a}-{tfs[a]}" for a in assets), "Signale": len(alle), **b.kennzahlen(ok, cfg.RISK_PERCENT)}
if ok:
    r = pd.DataFrame(ok); r["jahr"] = pd.to_datetime(r.t_ein, unit="ms").dt.year
    z["Jahre"] = " | ".join(f"{j}: {len(g)} Tr. PF {g.R[g.R > 0].sum() / max(1e-9, -g.R[g.R < 0].sum()):.2f} {g.R.sum():+.1f}R" for j, g in r.groupby("jahr"))
    r.to_csv(f"nacht/r507{P}_trades_{bot}_{'+'.join(f'{a}-{tfs[a]}' for a in assets)}.csv", index=False)
print(json.dumps(z, ensure_ascii=False), flush=True)
