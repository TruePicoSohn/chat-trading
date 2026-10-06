# MNQ-DESK: taeglicher Pruefbericht (wird jeden Morgen 07:30 DE von einer Routine aufgerufen, siehe desk/README.md).
#   Agent KALENDER : News-Tage (FOMC/CPI/NFP) der naechsten Tage, Abgleich mit der News-Liste im Pine-Code, Feiertage, Kontraktwechsel.
#   Agent ALARME   : TradingView-Alarm-Mails (Gmail, vom Routine-Agenten nach desk/eingang/alarme_*.json geschrieben) -> Orders je Tag, Plausibilitaet.
#   Agent ABGLEICH : neueste hochgeladene TradingView-CSV (desk/eingang/*.csv) gegen die 5-Jahres-Sollwerte (desk/erwartung.json).
#   Agent RISIKO   : Prop-Konto 50K (Drawdown 2.000 $ vom hoechsten Tagesschluss, fest bei Start+100) aus der CSV.
#   HEAD           : Ampel + Bericht desk/berichte/JJJJ-MM-TT.md, Kurzfassung auf stdout (geht als Push-Nachricht raus).
import sys, os, re, json, glob, datetime as dt
import pandas as pd, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); WURZEL = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(WURZEL, "backtest", "nacht"))
from kalender import NFP, CPI, FOMC
ERW = json.load(open(os.path.join(HIER, "erwartung.json")))
EXTRA = os.path.join(HIER, "news_extra.txt")           # vom Kalender-Agenten ergaenzte Termine: "JJJJ-MM-TT ART"
warn, info = [], []

def news_alle():
    d = {x: "NFP" for x in NFP}; d.update({x: d.get(x, "") + ("+" if x in d else "") + "CPI" for x in CPI}); d.update({x: d.get(x, "") + ("+" if x in d else "") + "FOMC" for x in FOMC})
    if os.path.exists(EXTRA):
        for z in open(EXTRA):
            p = z.split()
            if len(p) >= 2 and re.match(r"\d{4}-\d\d-\d\d", p[0]): d[p[0]] = p[1]
    return d

def agent_kalender(heute):
    N = news_alle(); zukunft = sorted(k for k in N if k >= str(heute))
    bis = zukunft[-1] if zukunft else "-"
    naechste = [(k, N[k]) for k in zukunft if k <= str(heute + dt.timedelta(days=14))]
    out = ["## Kalender", f"- News-Termine bekannt bis: **{bis}**"]
    if not zukunft or bis < str(heute + dt.timedelta(days=45)):
        warn.append(f"Kalender: News-Termine nur bis {bis} bekannt -> neue FOMC/CPI/NFP-Termine eintragen (desk/news_extra.txt).")
    out.append("- Naechste 14 Tage: " + (", ".join(f"{k} {v}" for k, v in naechste) if naechste else "keine"))
    for k, v in naechste[:2]:
        if k <= str(heute + dt.timedelta(days=1)): warn.append(f"News-Tag {k} ({v}): Sitzungsplan setzt B und C aus - nichts manuell eingreifen.")
    pine = open(os.path.join(WURZEL, "pine", "mnq-sitzungsplan-50k.pine")).read()
    m = re.search(r'newsTage = input\.string\("([^"]*)"', pine); liste = set(m.group(1).split(",")) if m else set()
    fehlt = [k for k, _ in [(k, N[k]) for k in zukunft if k <= str(heute + dt.timedelta(days=60))] if k not in liste]
    if fehlt:
        info.append("Pine News-Liste (Sitzungsplan, Feld 'Datumsliste') ergaenzen um: " + ",".join(fehlt))
        out.append("- In TradingView ergaenzen (Sitzungsplan -> Einstellungen -> News-Tage): `" + ",".join(sorted(liste | set(fehlt))) + "`")
    else: out.append("- Pine News-Liste ist fuer die naechsten 60 Tage vollstaendig.")
    fm = re.search(r'feiertage = input\.string\("([^"]*)"', pine); fei = set(fm.group(1).split(",")) if fm else set()
    nf = [f for f in sorted(fei) if str(heute) <= f <= str(heute + dt.timedelta(days=7))]
    if nf: info.append("Feiertag/Halbtag in den naechsten 7 Tagen (kein neuer Trade): " + ", ".join(nf))
    # Kontraktwechsel: Verfall 3. Freitag Mar/Jun/Sep/Dez, Wechsel ca. 8 Tage vorher
    for j in (heute.year, heute.year + 1):
        for mo in (3, 6, 9, 12):
            f = dt.date(j, mo, 1); f += dt.timedelta(days=(4 - f.weekday()) % 7 + 14)
            if f >= heute:
                roll = f - dt.timedelta(days=8); code = "HMUZ"[(mo // 3) - 1]
                out.append(f"- Kontrakt: Verfall MNQ{code}{j} am {f}, Wechsel um den {roll}.")
                if roll <= heute + dt.timedelta(days=5):
                    warn.append(f"Kontraktwechsel naht ({roll}): TradersPost-Symbol in BEIDEN Strategien auf den naechsten Kontrakt stellen (Feld 'TradersPost Symbol').")
                return out
    return out

def lade_alarme():
    A = []
    for f in sorted(glob.glob(os.path.join(HIER, "eingang", "alarme_*.json"))):
        try: A += json.load(open(f))
        except Exception as e: warn.append(f"Alarm-Datei {os.path.basename(f)} unlesbar: {e}")
    seen = set(); out = []
    for a in A:
        k = (a.get("zeit"), a.get("text", "")[:200])
        if k in seen: continue
        seen.add(k); out.append(a)
    return out

def agent_alarme(heute):
    A = lade_alarme(); out = ["## Alarme (TradingView-Mails)"]
    if not A:
        out.append("- Noch keine Alarm-Mails gefunden. (TradingView: Alarm -> 'Benachrichtigungen' -> 'E-Mail senden' aktivieren.)"); return out
    rows = []
    for a in A:
        z = pd.Timestamp(a["zeit"]).tz_convert("America/New_York") if pd.Timestamp(a["zeit"]).tzinfo else pd.Timestamp(a["zeit"], tz="UTC").tz_convert("America/New_York")
        txt = a.get("betreff", "") + " " + a.get("text", "")
        strat = "Sitzungsplan" if "Sitzungsplan" in txt else ("Hochzonen-Dip" if "Hochzonen" in txt else "?")
        for js in re.findall(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", a.get("text", "")):
            try: o = json.loads(js)
            except Exception: continue
            rows.append(dict(zeit=z, tag=(z + pd.Timedelta(hours=6)).strftime("%Y-%m-%d"), strat=strat, action=o.get("action"), qty=o.get("quantity"), stop=("stopLoss" in o), ticker=o.get("ticker")))
    if not rows: out.append("- Mails gefunden, aber kein Order-JSON darin (Alarm-Nachricht muss {{strategy.order.alert_message}} sein)."); return out
    R = pd.DataFrame(rows).sort_values("zeit"); gestern = R[R.tag == R.tag.max()]
    out.append(f"- Letzter Handelstag mit Alarmen: **{R.tag.max()}** - " + ", ".join(f"{r.zeit:%H:%M} {r.strat} {r.action}{'' if r.qty is None else ' ' + str(r.qty)}" for r in gestern.itertuples()))
    for s, g in R.groupby("strat"):
        if s == "?": continue
        e = ERW[s]; ein = g[g.action.isin(["buy", "sell"])]
        letzte = pd.Timestamp(ein.tag.max()) if len(ein) else None
        if letzte is not None:
            luecke = int(np.busday_count(letzte.date(), heute))
            if luecke > e["max_tage_ohne_signal"]: warn.append(f"{s}: seit {luecke} Handelstagen kein Einstieg (normal max. {e['max_tage_ohne_signal']}) -> laeuft der Alarm noch?")
        for t, gt in ein.groupby("tag"):
            if s == "Sitzungsplan" and len(gt) > e["max_einstiege_je_tag"]: warn.append(f"Sitzungsplan {t}: {len(gt)} Einstiege (Plan max. {e['max_einstiege_je_tag']}).")
        ohne = ein[~ein.stop]
        if s == "Sitzungsplan" and len(ohne): warn.append(f"Sitzungsplan: {len(ohne)} Einstieg(e) ohne Stop im Webhook ({', '.join(ohne.tag.unique())}).")
        spaet = ein[(ein.zeit.dt.hour * 60 + ein.zeit.dt.minute >= 960) & (ein.zeit.dt.hour < 18)]
        if s == "Sitzungsplan" and len(spaet): warn.append(f"Sitzungsplan: Einstieg nach 16:00 NY am {', '.join(spaet.tag.unique())} - darf nicht sein.")
        if s == "Hochzonen-Dip":
            gross = ein[ein.qty.fillna(1).astype(float) > e["max_kontrakte_50k"]]
            if len(gross): warn.append(f"Hochzonen-Dip: {int(gross.qty.max())} Kontrakte - fuer 50K/2.000 $ Drawdown max. {e['max_kontrakte_50k']} empfohlen.")
            fr = ein[(ein.zeit.dt.hour * 60 + ein.zeit.dt.minute < 570) | (ein.zeit.dt.hour >= 18)]
            if len(fr): warn.append(f"Hochzonen-Dip: Einstieg ausserhalb 09:30-17:00 NY ({', '.join(fr.tag.unique())}) - Regelverstoss.")
        tick = g.ticker.dropna().unique()
        if len(tick) > 1: info.append(f"{s}: verschiedene Symbole in Webhooks: {', '.join(tick)}")
    out.append(f"- Alarme gesamt: {len(R)} Orders seit {R.tag.min()}.")
    return out

def kpi(v):
    v = np.asarray(v, float); s = 0; ms = 0
    for q in v: s = s + 1 if q <= 0 else 0; ms = max(ms, s)
    eq = np.cumsum(v); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min() if len(v) else 0
    pf = v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    return dict(n=len(v), pf=pf, wr=(v > 0).mean() if len(v) else 0, serie=ms, dd=dd, summe=v.sum())

def agent_abgleich_risiko():
    fs = sorted(glob.glob(os.path.join(HIER, "eingang", "*.csv")), key=os.path.getmtime)
    out = ["## Abgleich mit dem 5-Jahres-Test (neueste hochgeladene TradingView-CSV je Strategie)"]
    if not fs: out.append("- Noch keine CSV im Eingang. Einfach die TradingView-Trade-Liste im Chat hochladen."); return out
    for s in ("Sitzungsplan", "Hochzonen-Dip"):
        fl = [f for f in fs if s.split("-")[0] in os.path.basename(f)]
        if not fl: continue
        f = fl[-1]; x = pd.read_csv(f); x.columns = [c.strip("﻿") for c in x.columns]
        a = x[x.Type.str.startswith("Exit")].copy(); a["t"] = pd.to_datetime(a["Date and time"]); a = a.sort_values("t")
        v = a["Net PnL USD"].to_numpy(); q = a["Size (qty)"].astype(float).to_numpy(); k = kpi(v); e = ERW[s]
        tage = pd.bdate_range(a.t.min().normalize(), a.t.max().normalize()); tpt = len(v) / max(len(tage), 1)
        out.append(f"### {s}  ({os.path.basename(f)}, {a.t.min():%d.%m.%Y}-{a.t.max():%d.%m.%Y})")
        out.append("| Kennzahl | Ist | Soll (5 Jahre) |\n|---|---|---|")
        out.append(f"| Trades/Tag | {tpt:.2f} | {e['trades_je_tag']} |\n| Profitfaktor | {k['pf']:.2f} | {e['pf']} |\n| Trefferquote | {k['wr']:.0%} | {e['wr']:.0%} |\n| laengste Verlustserie | {k['serie']} | max. {e['max_verlustserie']} |\n| max. Rueckgang | {k['dd']:+.0f} $ | " + (f"{e['max_dd_je_mnq']} $ je MNQ" if s == "Hochzonen-Dip" else f"{e['max_dd']} $") + f" |\n| Summe | {k['summe']:+.0f} $ | |")
        if k["n"] >= 30 and k["pf"] < 1.0: warn.append(f"{s}: PF {k['pf']:.2f} nach {k['n']} Trades - unter 1 (5-Jahres-Soll {e['pf']}).")
        if k["serie"] > e["max_verlustserie"]: warn.append(f"{s}: Verlustserie {k['serie']} > groesste im 5-Jahres-Test ({e['max_verlustserie']}) - Strategie weicht vom Plan ab.")
        ddsoll = e["max_dd_je_mnq"] * max(np.median(q), 1) if s == "Hochzonen-Dip" else e["max_dd"]
        if k["dd"] < ddsoll: warn.append(f"{s}: Rueckgang {k['dd']:+.0f} $ groesser als der groesste im 5-Jahres-Test ({ddsoll:+.0f} $).")
        if s == "Hochzonen-Dip" and np.median(q) > e["max_kontrakte_50k"]: warn.append(f"Hochzonen-Dip laeuft mit {int(np.median(q))} Kontrakten - fuer 50K max. {e['max_kontrakte_50k']}.")
        # Risiko-Agent: Prop 50K
        start = 50000.0; floor = start - 2000; hoch = start; stand = start; verletzt = None; tag_alt = None
        for tg, val in zip(a.t.dt.date, a["Net PnL USD"]):                   # Grenze gilt jederzeit; sie steigt nur mit Tagesschluessen
            if tag_alt is not None and tg != tag_alt: hoch = max(hoch, stand); floor = min(max(floor, hoch - 2000), start + 100)
            tag_alt = tg; stand += val
            if stand <= floor: verletzt = (tg, stand - start); break
        if verletzt: out.append(f"- **Prop 50K:** Konto waere am {verletzt[0]} verletzt worden ({verletzt[1]:+.0f} $)."); warn.append(f"{s}: mit dieser Kontraktzahl waere ein 50K-Konto am {verletzt[0]} geplatzt.")
        else: out.append(f"- **Prop 50K:** Stand {stand - start:+.0f} $, Abstand zur Verlustgrenze {stand - floor:.0f} $.")
    return out

if __name__ == "__main__":
    heute = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    teile = [f"# MNQ-Desk Bericht {heute}", ""] + agent_kalender(heute) + [""] + agent_alarme(heute) + [""] + agent_abgleich_risiko()
    ampel = "ROT" if warn else ("GELB" if info else "GRUEN")
    kopf = [f"**Ampel: {ampel}**", ""] + [f"- ⚠️ {w}" for w in warn] + [f"- ℹ️ {i}" for i in info] + [""]
    text = "\n".join(teile[:2] + kopf + teile[2:]) + "\n"
    os.makedirs(os.path.join(HIER, "berichte"), exist_ok=True); open(os.path.join(HIER, "berichte", f"{heute}.md"), "w").write(text)
    print(f"MNQ-Desk {heute}: {ampel}" + ("".join(f"\n- {w}" for w in warn[:5]) if warn else "") + ("".join(f"\n- {i}" for i in info[:3]) if info else ""))
