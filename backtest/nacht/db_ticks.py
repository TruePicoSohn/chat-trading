# Databento-Tickdaten (MNQ, Schema trades) abholen, verlustfrei packen, ins Datenrepo TruePicoSohn/BTC (databento/MNQ_trades/JJJJ/JJJJ-MM-TT.parquet) legen.
# Schluessel NUR aus Umgebungsvariable DBK (nie im Repo). Aufruf: DBK=... python3 nacht/db_ticks.py JOB_ID [ZIEL]
# Ablauf je Tagesdatei: herunterladen -> Trades lesen (Festkomma-Preise) -> packen -> entpacken + mit Original vergleichen -> speichern -> Rohdatei loeschen.
# Nach jedem Monat: git commit + push im Datenrepo.
import os, sys, re, json, time, glob, subprocess, numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq, databento as db
TICK_FIX = 250_000_000                       # 0,25 Pkt in Databento-Festkomma (1e-9)

def packe(df):
    t = df.ts_event.to_numpy(np.int64); pf = df.price.to_numpy(np.int64)
    if np.any(pf % TICK_FIX): raise ValueError("Preis nicht auf 0,25-Raster")
    p = pf // TICK_FIX; q = df["size"].to_numpy(np.int64)
    side = np.select([df.side.to_numpy() == "B", df.side.to_numpy() == "A"], [1, -1], 0).astype(np.int8)
    inst = df.instrument_id.to_numpy(np.int64)
    cols = {"dt": np.diff(t, prepend=t[:1]), "dp": np.diff(p, prepend=p[:1]).astype(np.int32), "q": q.astype(np.int32), "seite": side,
            "dinst": np.diff(inst, prepend=inst[:1]).astype(np.int32)}
    meta = {"art": "databento_trades", "t0": int(t[0]), "p0": int(p[0]), "inst0": int(inst[0]), "tick": 0.25,
            "hinweis": "t = ts_event ns UTC; seite 1 = Kaeufer aggressiv (B), -1 = Verkaeufer aggressiv (A), 0 = keine"}
    return pa.table(cols).replace_schema_metadata({"pack": json.dumps(meta)})

def entpacke(tab):
    meta = json.loads(tab.schema.metadata[b"pack"]); c = {k: tab.column(k).to_numpy().astype(np.int64) for k in tab.column_names}
    t = np.cumsum(c["dt"]) - c["dt"][0] + meta["t0"]; p = np.cumsum(c["dp"]) - c["dp"][0] + meta["p0"]
    inst = np.cumsum(c["dinst"]) - c["dinst"][0] + meta["inst0"]
    return pd.DataFrame({"t": t, "price": p * meta["tick"], "size": c["q"], "side": np.select([c["seite"] == 1, c["seite"] == -1], ["B", "A"], "N"), "inst": inst})

def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)

if __name__ == "__main__":
    job = sys.argv[1]; repo = sys.argv[2] if len(sys.argv) > 2 else "/home/user/btc"
    roh = "daten/databento/roh" + os.environ.get("ROH_SUFFIX", ""); os.makedirs(roh, exist_ok=True)
    MIT_GIT = os.environ.get("GIT", "1") == "1"                 # zweite Instanz (rueckwaerts, REVERSE=1) ohne Git - die erste committet alles
    c = db.Historical(os.environ["DBK"])
    while True:
        try: st = [j for j in c.batch.list_jobs(states=["queued", "processing", "done", "expired"], since="2026-11-24") if j["id"] == job]
        except Exception as e:                                            # Server-Aussetzer (z. B. 504) -> spaeter erneut fragen statt abzustuerzen
            if any(x in str(e) for x in ("401", "403", "auth_", "locked")): raise SystemExit(f"ABBRUCH Anmeldung/Sperre: {str(e)[:120]}")   # nie weiter anklopfen
            print(time.strftime("%H:%M:%S"), "Statusabfrage-Fehler", str(e)[:120], flush=True); time.sleep(120); continue
        zustand = st[0]["state"] if st else "?"
        if zustand == "done": break
        print(time.strftime("%H:%M:%S"), "Auftrag", job, zustand, flush=True); time.sleep(120)
    print("Auftrag fertig:", {k: st[0].get(k) for k in ("cost_usd", "record_count", "billed_size", "package_size")}, flush=True)
    for v in range(6):
        try: dateien = sorted(f["filename"] for f in c.batch.list_files(job) if f["filename"].endswith(".dbn.zst")); break
        except Exception as e: print("Dateiliste-Fehler", str(e)[:120], flush=True); time.sleep(30 * (v + 1))
    if os.environ.get("REVERSE") == "1": dateien = dateien[::-1]
    off = int(os.environ.get("OFFSET", "0")); dateien = dateien[off:] + dateien[:off]       # weitere Instanz ab der Mitte
    print(len(dateien), "Tagesdateien", flush=True)
    monat_alt = None; n_tag = 0; zeilen = 0
    for name in dateien:
        m8 = re.search(r"(\d{8})", name)                                       # z. B. glbx-mdp3-20250102.trades.dbn.zst
        if not m8: raise SystemExit(f"kein Datum im Dateinamen: {name}")       # v1-Fehler: falscher Namensteil -> alle Tage gleicher Zielname
        tag = f"{m8.group(1)[:4]}-{m8.group(1)[4:6]}-{m8.group(1)[6:8]}"
        ziel = f"{repo}/databento/MNQ_trades/{tag[:4]}/{tag}.parquet"
        if os.path.exists(ziel): continue
        monat = tag[:7]
        if MIT_GIT and monat_alt and monat != monat_alt:
            git("add", "databento", cwd=repo); r = git("commit", "-q", "-m", f"MNQ-Ticks (Databento trades) {monat_alt}", cwd=repo)
            for v in range(4):
                p = git("push", "-q", "origin", "HEAD:main", cwd=repo)
                if p.returncode == 0: break
                time.sleep(2 ** (v + 1))
            print("gepusht", monat_alt, p.returncode, p.stderr[-200:], flush=True)
        monat_alt = monat
        for v in range(4):
            try:
                pfade = c.batch.download(job_id=job, output_dir=roh, filename_to_download=name); break
            except Exception as e:
                if any(x in str(e) for x in ("401", "403", "auth_", "locked")): raise SystemExit(f"ABBRUCH Anmeldung/Sperre: {str(e)[:120]}")
                print("Download-Fehler", name, str(e)[:150], flush=True); time.sleep(10 * (v + 1))
        f = [p for p in glob.glob(f"{roh}/**/{name}", recursive=True)][0]
        df = db.DBNStore.from_file(f).to_df(price_type="fixed", map_symbols=False).reset_index()
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        if len(df):
            df = df[["ts_event", "price", "size", "side", "instrument_id"]].copy(); df["ts_event"] = df.ts_event.astype("int64")
            tab = packe(df); back = entpacke(tab)
            ok = (np.array_equal(back.t.to_numpy(), df.ts_event.to_numpy()) and np.array_equal(np.round(back.price.to_numpy() * 4).astype(np.int64), df.price.to_numpy() // TICK_FIX)
                  and np.array_equal(back["size"].to_numpy(), df["size"].to_numpy()) and np.array_equal(back.inst.to_numpy(), df.instrument_id.to_numpy())
                  and np.array_equal(back.side.to_numpy(), np.where(np.isin(df.side.to_numpy(), ["A", "B"]), df.side.to_numpy(), "N")))
            if not ok: raise SystemExit(f"PRUEFUNG FEHLGESCHLAGEN {tag}")
            tmp = ziel + ".tmp"; pq.write_table(tab, tmp, compression="zstd", compression_level=19); os.replace(tmp, ziel)   # atomar: kein halber Tag bei Abbruch
            zeilen += len(df)
        os.remove(f); n_tag += 1
        print(tag, f"{len(df):,} Trades -> {os.path.getsize(ziel) / 1e6 if os.path.exists(ziel) else 0:.1f} MB (geprueft)", flush=True)
    if MIT_GIT and monat_alt:
        git("add", "databento", cwd=repo); git("commit", "-q", "-m", f"MNQ-Ticks (Databento trades) {monat_alt}", cwd=repo)
        p = git("push", "-q", "origin", "HEAD:main", cwd=repo); print("gepusht", monat_alt, p.returncode, flush=True)
    print("FERTIG", n_tag, "Tage,", f"{zeilen:,}", "Trades", flush=True)
