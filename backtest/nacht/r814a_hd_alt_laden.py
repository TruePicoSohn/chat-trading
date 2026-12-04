#!/usr/bin/env python3
# r814a: HistData-M1 Devisen 2003-2012 (frische Pruefdaten) in eigenen Ordner histdata_m1_alt laden (frueher Laeufe bleiben reproduzierbar).
# Nutzt holen() aus r784a. Aufruf: cd backtest && python3 nacht/r814a_hd_alt_laden.py SYM [SYM ...]
import sys, os
src = open("nacht/r784a_hd_m1_laden.py").read(); exec(src[:src.index("for s in [a.lower()")].replace("for versuch in range(4)", "for versuch in range(2)"))
for s in [a.lower() for a in sys.argv[1:]]:
    ziel = f"/home/user/ftmo-1/histdata_m1_alt/{s.upper()}_1m/"; os.makedirs(ziel, exist_ok=True)
    for y in range(2012, 2002, -1):                                            # rueckwaerts; erstes fehlendes Jahr = Datenbeginn -> Schluss
        if os.path.exists(ziel + f"{s.upper()}_1m_{y}.parquet"): continue
        d = holen(s, y)
        if d is None or not len(d): break
        d.drop_duplicates("t").sort_values("t").reset_index(drop=True).to_parquet(ziel + f"{s.upper()}_1m_{y}.parquet"); print(s, y, len(d), flush=True)
    print("FERTIG", s, flush=True)
