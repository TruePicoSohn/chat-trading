# r957: Oel-ORB + leichte Eroeffnung. Vorab r957_vorab.json. Aufruf: cd backtest/nacht && python3 r957_oel.py
import glob, numpy as np, pandas as pd, numba
s32 = open("r932_orb_gold_fx.py").read()
s32 = s32.replace('M = {"XAU_COMEX": ("XAUUSD", "America/New_York", 500), "XAU_LON": ("XAUUSD", "America/New_York", 180), "XAU_NY": ("XAUUSD", "America/New_York", 570),\n     "EURUSD_LON": ("EURUSD", "America/New_York", 180), "GBPUSD_LON": ("GBPUSD", "America/New_York", 180), "USDJPY_TOK": ("USDJPY", "Asia/Tokyo", 540)}',
                  'M = {"WTI_NY": ("WTIUSD", "America/New_York", 540), "BRENT_NY": ("BCOUSD", "America/New_York", 540), "BRENT_LON": ("BCOUSD", "America/New_York", 180)}')
s32 = s32.replace('    if sym == "XAUUSD": return 0.25 + 0.000028 * px\n', '    if sym in ("WTIUSD", "BCOUSD"): return 0.0004 * px\n    if sym == "XAUUSD": return 0.25 + 0.000028 * px\n')
s32 = s32.replace('q(f"r932 - ORB + ER5 Gold/Devisen:', 'q(f"r957 - Oel-ORB + ER5:').replace('open("r932_log.txt"', 'open("r957_log.txt"')
assert "WTI_NY" in s32 and "r957_log" in s32
exec(s32)
