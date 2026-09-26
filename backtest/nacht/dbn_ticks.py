# Laedt echte MNQ-Ticks (Databento GLBX.MDP3, Schema "tbbo" = jeder Trade mit bestem Bid/Ask davor), nur 08:30-16:15 NY je Handelstag.
# Schluessel NUR aus der Umgebungsvariable DBK (nie im Repo speichern). Erst Kostenschaetzung, Download nur mit "laden".
# Zeitfenster NY ueber DBVON/DBBIS (Standard 08:30-16:15). Schema ueber Umgebungsvariable DBSCHEMA (Standard tbbo, z. B. ohlcv-1s).
# Aufruf: python nacht/dbn_ticks.py kosten [von] [bis]   |   python nacht/dbn_ticks.py laden [von] [bis]
import os, sys, pandas as pd, databento as db
key = os.environ.get("DBK")
if not key: sys.exit("DBK nicht gesetzt - Schluessel als Umgebungsvariable DBK in den Umgebungs-Einstellungen hinterlegen, neue Session starten.")
modus = sys.argv[1] if len(sys.argv) > 1 else "kosten"; SCH = os.environ.get("DBSCHEMA", "tbbo"); von = sys.argv[2] if len(sys.argv) > 2 else "2025-01-01"; bis = sys.argv[3] if len(sys.argv) > 3 else "2026-09-24"
SYM = os.environ.get("DBSYM", "MNQ.v.0"); Z = f"daten/ticks_{SYM.split('.')[0]}/{SCH}{os.environ.get('DBZUSATZ', '')}/"; os.makedirs(Z, exist_ok=True)
c = db.Historical(key)
tage = [t for t in pd.bdate_range(von, bis)]
def fenster(t):
    a = pd.Timestamp(f"{t.date()} {os.environ.get('DBVON', '08:30')}", tz="America/New_York"); b = pd.Timestamp(f"{t.date()} {os.environ.get('DBBIS', '16:15')}", tz="America/New_York")
    return a.tz_convert("UTC").isoformat(), b.tz_convert("UTC").isoformat()
if modus == "kosten":
    stich = tage[:: max(1, len(tage) // 10)]
    k = [c.metadata.get_cost(dataset="GLBX.MDP3", schema=SCH, symbols=[SYM], stype_in="continuous", start=fenster(t)[0], end=fenster(t)[1]) for t in stich]
    print(f"Stichprobe {len(stich)} Tage: Ø {sum(k) / len(k):.4f} $ je Tag -> geschaetzt {sum(k) / len(k) * len(tage):.2f} $ fuer {len(tage)} Handelstage ({von} bis {bis})")
else:
    for t in tage:
        f = Z + f"{t.date()}.parquet"
        if os.path.exists(f): continue
        a, b = fenster(t)
        try:
            df = c.timeseries.get_range(dataset="GLBX.MDP3", schema=SCH, symbols=[SYM], stype_in="continuous", start=a, end=b).to_df()
        except Exception as e:
            print(t.date(), "Fehler", str(e)[:120], flush=True); continue
        if len(df) == 0: continue
        df = df.reset_index(); df = df[[x for x in ("ts_event", "price", "size", "side", "bid_px_00", "ask_px_00", "open", "high", "low", "close", "volume") if x in df.columns]]
        df["t"] = df.ts_event.astype("int64") // 1_000_000; df = df.drop(columns="ts_event")   # Millisekunden UTC
        df.to_parquet(f); print(t.date(), len(df), "Ticks", flush=True)
