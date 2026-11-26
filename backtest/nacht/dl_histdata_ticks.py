# Laedt HistData.com TICK-Daten (Bid/Ask je Tick, ms-Zeitstempel, kostenlos, monatsweise) - KEINE Minutenkerzen.
# Aufruf: python nacht/dl_histdata_ticks.py SYM VON_JJJJMM BIS_JJJJMM [ZIELORDNER/]   -> daten/histdata_ticks/zip/<sym>_<JJJJ>_<MM>.zip
import sys, subprocess, re, time, os
sym, von, bis = sys.argv[1].lower(), sys.argv[2], sys.argv[3]; Z = sys.argv[4] if len(sys.argv) > 4 else "daten/histdata_ticks/"; os.makedirs(Z + "zip", exist_ok=True)
j, m = int(von[:4]), int(von[4:])
while j * 100 + m <= int(bis):
    zf = Z + f"zip/{sym}_{j}_{m:02d}.zip"
    if not (os.path.exists(zf) and os.path.getsize(zf) > 100_000):
        page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/{sym}/{j}/{m}"
        for versuch in range(4):
            subprocess.run(["curl", "-s", "-c", Z + "ck.txt", "-b", Z + "ck.txt", "-o", Z + "p.html", "--max-time", "60", page])
            tk = re.search(r'id="tk" value="([^"]+)"', open(Z + "p.html", errors="ignore").read())
            if tk:
                subprocess.run(["curl", "-s", "-b", Z + "ck.txt", "-o", zf, "--max-time", "900", "-X", "POST", "https://www.histdata.com/get.php", "-H", f"Referer: {page}",
                                "-H", "Origin: https://www.histdata.com", "-d", f"tk={tk.group(1)}&date={j}&datemonth={j}{m:02d}&platform=ASCII&timeframe=T&fxpair={sym.upper()}"])
                if os.path.exists(zf) and os.path.getsize(zf) > 100_000: break
            time.sleep(10 * (versuch + 1))
    ok = os.path.exists(zf) and os.path.getsize(zf) > 100_000
    print(sym, j, m, f"ok {os.path.getsize(zf) / 1e6:.1f} MB" if ok else "FEHLT", flush=True)
    if not ok and os.path.exists(zf): os.remove(zf)
    time.sleep(3); m += 1
    if m == 13: j, m = j + 1, 1
