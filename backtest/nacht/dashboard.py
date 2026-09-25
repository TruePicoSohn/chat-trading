# Erzeugt die Uebersichtsseite dashboard/bot-labor.html aus den Backtest-Ergebnissen (kein Handtippen noetig -> kaum Credits je Aktualisierung).
# Aufruf: python nacht/dashboard.py
import sys, io, os, json, glob, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
# Rollover-korrigierte Daten (seit Runde 74) - beeinflusst v. a. die Value-Area-Filter der IB-Bots
src = open("nacht/r67e.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
pol = POL["dynamisch 15 % / 8 %"]
out = {"stand": pd.Timestamp.now(tz="Europe/Berlin").strftime("%d.%m.%Y %H:%M"), "pakete": {}}
for name, n_ in (("17 Bots (bisher)", 0), ("26 Bots (neu)", 9)):
    TR = paket(n_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx)
    q = np.clip(np.floor(150 / (TR.stop * TR.pv)), 1, 10); TR["usd"] = q * TR.R * TR.stop * TR.pv
    tag = TR.groupby("tag").usd.sum().reindex(pd.DatetimeIndex(tage_idx), fill_value=0).cumsum()
    woche = tag.resample("W-FRI").last()
    grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, "Lucid") for s in ss]; st = np.array([r[0] for r in res])
    erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
    ev_n, ev = kette(DAYS, pol, "Lucid")
    mon = pd.Series([b for _, b in ev], index=[DAYS[k][0].to_period("M") for k, _ in ev]).groupby(level=0).sum()
    alle = pd.period_range(DAYS[0][0].to_period("M"), DAYS[-1][0].to_period("M"), freq="M"); mon = mon.reindex(alle, fill_value=0)
    jm = TR.groupby(pd.to_datetime(TR.t_aus, unit="s").dt.year).R.apply(lambda r: scalp.pf(r.to_numpy()))
    out["pakete"][name] = dict(kurve=[[d.strftime("%Y-%m-%d"), round(v)] for d, v in woche.items()],
                               monate=[[str(p), round(v)] for p, v in mon.items()],
                               tr_mon=round(len(TR) / 60, 1), wr=round(float((TR.R > 0).mean()) * 100), pf=round(scalp.pf(TR.R.to_numpy()), 2),
                               bestanden=round(float((st == "bestanden").mean()) * 100), geplatzt=round(float((st == "geplatzt").mean()) * 100),
                               erste=int(np.median(erste)), je_konto=round(float(np.mean([sum(b for _, b in r[1]) for r in res]))),
                               ein_konto=round(sum(b for _, b in ev)), monate_mit=int((mon.iloc[4:] > 0).sum()), monate_ges=int(len(mon.iloc[4:])),
                               pf_jahr=[[int(y), round(float(v), 2)] for y, v in jm.items()])
    print(name, "fertig", flush=True)
# Bots des 26er-Pakets
bots = []
for k, v in ALT.items():
    g = pd.concat(v); bots.append(dict(markt=k[0], bot=k[2], status="bisher", n=len(g), pf=round(scalp.pf(g.R.to_numpy()), 2)))
for r in L_.itertuples():
    bots.append(dict(markt=r.m, bot=r.bot, status="neu", n=int(r.trades), pf=round(float(r.pf_gesamt), 2)))
out["bots"] = bots
# Letzter Grosstest (Runde 75/76) falls vorhanden
g75 = {}
for modus in ("day", "scalp"):
    fs = sorted(glob.glob(f"nacht/r75_*_{modus}.pkl"))
    if not fs: continue
    e = pd.concat([pd.read_pickle(f) for f in fs]); pfmin = 1.3 if modus == "day" else 1.2
    rob = e[(e.pf >= pfmin) & (e.pf_min_jahr >= 1.0)]
    top = rob.sort_values(["pf"], ascending=False).groupby(["m", "einstieg"]).head(1).head(15)
    g75[modus] = dict(kombis=len(e), median_pf=round(float(e.pf.median()), 2), robust=len(rob), maerkte=sorted(e.m.unique().tolist()),
                      einstieg=e.groupby("einstieg").pf.median().sort_values(ascending=False).round(2).head(12).reset_index().values.tolist(),
                      top=top[["m", "einstieg", "filter", "ausstieg", "n", "wr", "pf", "pf_min_jahr"]].round(2).assign(wr=lambda x: (x.wr * 100).round()).values.tolist())
out["gross"] = g75
out["runden"] = [
    ["48-52", "Zeit-Bots je Symbol, Konten-Pipeline", "15 Bots, 100 % bestanden, erste Auszahlung ~Tag 92"],
    ["54-59", "IFVG 3 Kerzen + CISD, Filter, 1m mit HTF", "auf Gold keine stabile Kante; MNQ nur ab 2025"],
    ["60-61", "Neue Daten 2025/26, Blockieren durch lange Trades", "Paket hält; früher raus ist schlechter"],
    ["62-66", "Bis Tagesschluss, individuelle Ziele, Indikator-Ausstiege", "feste 2R/3R bleiben am besten fürs Prop-Konto"],
    ["67-68", "Automatische Kombination, ICT-Tagesablauf", "26-Bot-Paket: Ø 15.512 $ je Konto, 1. Auszahlung Tag 50"],
    ["69-73", "Internet-Ideen, Podcast, Indikatoren, echtes Scalping", "nichts Robustes dazu; Scalping Median-PF 0,42"],
    ["74", "Fehlerprüfung", "Kontraktwechsel-Sprünge korrigiert (Paket ~5 % schwächer), Look-ahead in neuen Filtern behoben"],
    ["75-76", "Alles mit allem (Daytrading / Scalping getrennt)", "Daytrading 1.936 robuste Kombis, Scalping Median-PF 0,53; +15 Kombis zum Paket: Lucid 98 % bestanden (Auswahl auf allen Daten, geschönt)"]]
os.makedirs("../dashboard", exist_ok=True)
html = open("nacht/dashboard_vorlage.html").read().replace("/*DATEN*/null", json.dumps(out, ensure_ascii=False))
open("../dashboard/bot-labor.html", "w").write(html); print("geschrieben ../dashboard/bot-labor.html", len(html) // 1024, "KB")
