# Runde 468: Die drei MT5-Python-Bots des Nutzers (1 Haupt-Bot, 2 David-V2, 3 Divergenz Gold/Silber) auf ECHTEN TICKS testen.
# Signale: unveraenderte strategy.py/config.py der Bots (backtest/mt5_bots/...), aufgerufen Kerze fuer Kerze wie im Live-Bot
# (letzte BARS_HISTORY-1 geschlossene Kerzen). Ausfuehrung, Stop und Ziel Tick fuer Tick.
# Ticks (kostenlos, Binance): XAUUSDT/XAGUSDT/XPTUSDT-Perpetual (Gold/Silber/Platin), EURUSDT-Spot (statt EURUSD), BTCUSDT-Spot.
# Nachbildung CFD-Handelszeiten: Metalle So 18:00 - Fr 17:00 NY ohne 17-18 Uhr, EUR So 17:00 - Fr 17:00 NY, BTC 24/7.
# Kerzen H1/H4 auf MT5-Serverzeit (NY + 7 h). Einstieg: erster Tick der Folgekerze (so erkennt der Live-Bot die geschlossene Kerze).
# Kosten je Runde (Spread + Kommission, CFD-typisch) als Preis-Abzug. Swap/Finanzierung NICHT enthalten.
# Aufruf: python nacht/r468_mt5_bots_ticks.py BOT ASSET[,ASSET2] TF   z. B.  haupt XAU H1  |  divergenz XAU,XAG H4
import sys, os, glob, json, importlib, numpy as np, pandas as pd

BOTS = {"haupt": "mt5_bots/1_haupt", "david": "mt5_bots/2_david_v2", "divergenz": "mt5_bots/3_divergenz"}
ASSETS = {  # Ordner, Session-Typ, Kosten je Runde in Preis-Einheiten
    "XAU": ("daten/ticks_XAUUSDT_um", "metall", 0.30), "XAG": ("daten/ticks_XAGUSDT_um", "metall", 0.03),
    "XPT": ("daten/ticks_XPTUSDT_um", "metall", 2.00), "EUR": ("daten/ticks_EURUSDT_spot", "fx", 0.00010),
    "BTC": ("daten/ticks_BTCUSDT", "krypto", 20.0)}
TF_MS = {"H1": 3600_000, "H4": 4 * 3600_000}

def lade_ticks(asset):
    """Ticks laden (nur CFD-Handelszeiten) und dabei Teil-Kerzen H1/H4 je Tagesdatei bilden (spart Speicher)."""
    ordner, art, _ = ASSETS[asset]; ts, ps, teil = [], [], {"H1": [], "H4": []}
    for f in sorted(glob.glob(ordner + "/*.parquet")):
        d = pd.read_parquet(f, columns=["price", "t"]); t = d.t.to_numpy(np.int64); p = d.price.to_numpy(np.float64)
        ny = pd.to_datetime(t, unit="ms", utc=True).tz_convert("America/New_York")
        if art != "krypto":
            wd = ny.day_of_week.to_numpy(); mi = (ny.hour * 60 + ny.minute).to_numpy()
            if art == "metall":
                ok = ~((wd == 5) | ((wd == 4) & (mi >= 1020)) | ((wd == 6) & (mi < 1080)) | ((mi >= 1020) & (mi < 1080)))
            else:
                ok = ~((wd == 5) | ((wd == 4) & (mi >= 1020)) | ((wd == 6) & (mi < 1020)))
            t, p, ny = t[ok], p[ok], ny[ok]
        if len(t) == 0: continue
        srv = ny.tz_localize(None) + pd.Timedelta(hours=7)          # MT5-Serverzeit = NY + 7 h
        for tf, fr in (("H1", "1h"), ("H4", "4h")):
            g = pd.DataFrame({"p": p, "t": t, "srv": srv.floor(fr)}).groupby("srv", sort=True)
            teil[tf].append(pd.DataFrame({"open": g.p.first(), "high": g.p.max(), "low": g.p.min(), "close": g.p.last(), "t_first": g.t.first()}))
        ts.append(t); ps.append(p)
    t = np.concatenate(ts); p = np.concatenate(ps); o = np.argsort(t, kind="stable")
    TEIL[asset] = teil
    return t[o], p[o]

TEIL = {}
def kerzen(asset, tf):
    x = pd.concat(TEIL[asset][tf]).sort_index(kind="stable"); g = x.groupby(level=0, sort=True)
    k = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(), "t_first": g.t_first.min()})
    k.index = k.index.tz_localize("UTC")   # Serverzeit-Stempel wie bei MT5 (als UTC interpretiert)
    k["t_next"] = np.append(k.t_first.to_numpy()[1:], -1)   # erster Tick der Folgekerze = Erkennung der geschlossenen Kerze
    return k

def lade_bot(bot):
    pfad = os.path.abspath(BOTS[bot]); sys.path.insert(0, pfad)
    for m in ("config", "strategy"): sys.modules.pop(m, None)
    cfg = importlib.import_module("config"); st = importlib.import_module("strategy"); return cfg, st

def signale(bot, cfg, st, k, k_ref=None):
    """Ruft check_signal Kerze fuer Kerze mit den letzten BARS_HISTORY-1 geschlossenen Kerzen auf (wie der Live-Bot)."""
    n = cfg.BARS_HISTORY - 1; ohlc = k[["open", "high", "low", "close"]]; out = []
    ref_idx = k_ref.index if k_ref is not None else None
    for i in range(len(k) - 1):
        df = ohlc.iloc[max(0, i - n + 1): i + 1]
        if k_ref is not None:
            j = ref_idx.searchsorted(k.index[i], side="right")
            sig = st.check_signal(df, k_ref[["open", "high", "low", "close"]].iloc[max(0, j - n): j])
        else:
            sig = st.check_signal(df)
        if sig:
            out.append({"bar": k.index[i], "t_sig": int(k.t_next.iloc[i]), "dir": 1 if sig.get("dir", "long") == "long" else -1,
                        "stop": float(sig["stop_dist"])})
    return out

def ausstieg(t, p, i0, d, sl, tp, lock=None):
    """Erster Tick ab i0, der Stop oder Ziel beruehrt (bei Sprung: Fuellung zum Tick-Preis). lock = (Ausloeser, neuer Stop) fuer David-V2."""
    i = i0; n = len(p); CH = 2_000_000
    while i < n:
        q = p[i:i + CH]
        hit_sl = (q <= sl) if d == 1 else (q >= sl); hit_tp = (q >= tp) if d == 1 else (q <= tp)
        hit_lk = ((q >= lock[0]) if d == 1 else (q <= lock[0])) if lock else np.zeros(len(q), bool)
        m = hit_sl | hit_tp | hit_lk
        if m.any():
            j = int(np.argmax(m)); k = i + j
            if hit_sl[j]: return k, (min(p[k], sl) if d == 1 else max(p[k], sl)), "SL"
            if hit_tp[j]: return k, tp, "TP"
            sl, lock = lock[1], None; i = k + 1; continue    # Gewinn-Absicherung: Stop nachziehen, weiter
        i += CH
    return n - 1, p[-1], "offen"

def handel(bot, cfg, asset, sigs, t, p):
    kosten = ASSETS[asset][2]; rr = cfg.RR_RATIO; tr = []
    sec = bot == "david" and getattr(cfg, "SECURE_PROFIT_ENABLED", False)
    for s in sigs:
        if s["t_sig"] < 0: continue
        i0 = int(np.searchsorted(t, s["t_sig"]))
        if i0 >= len(t): continue
        e = p[i0]; d = s["dir"]; sd = s["stop"]; sl = e - d * sd; tp = e + d * sd * rr
        lock = None
        if sec:   # Ausloeser/Absicherung in % des Kapitals -> in R (Risiko je Trade = RISK_PERCENT)
            trig_r = cfg.SECURE_PROFIT_TRIGGER_PCT / cfg.RISK_PERCENT; lock_r = cfg.SECURE_PROFIT_LOCK_PCT / cfg.RISK_PERCENT
            lock = (e + d * sd * trig_r, e + d * sd * lock_r)
        k, x, grund = ausstieg(t, p, i0 + 1, d, sl, tp, lock)
        tr.append({"asset": asset, "bar": s["bar"], "t_ein": int(t[i0]), "t_aus": int(t[k]), "dir": d, "ein": e, "aus": x, "stop": sd,
                   "R": ((x - e) * d - kosten) / sd, "grund": grund})
    return tr

def portfolio(bot, cfg, alle, kurse):
    """Max. 1 Position je Symbol, max. MAX_OPEN_POSITIONS gesamt; David-V2 zusaetzlich Tageslimits (Kapital inkl. offener Trades, Tag ab 00:00 UTC)."""
    alle = sorted(alle, key=lambda x: x["t_ein"]); offen = []; ok = []; risk = cfg.RISK_PERCENT
    tag_start = {}; geschlossen_r = []
    def floating(tm):
        r = 0.0
        for o in offen:
            tt, pp = kurse[o["asset"]]; j = max(0, int(np.searchsorted(tt, tm, side="right")) - 1)
            r += ((pp[j] - o["ein"]) * o["dir"]) / o["stop"]
        return r
    for x in alle:
        offen = [o for o in offen if o["t_aus"] > x["t_ein"]]
        if any(o["asset"] == x["asset"] for o in offen) or len(offen) >= cfg.MAX_OPEN_POSITIONS: continue
        if bot == "david":
            tag = pd.Timestamp(x["t_ein"], unit="ms", tz="UTC").strftime("%Y-%m-%d")
            real = sum(g["R"] for g in ok if g["t_aus"] <= x["t_ein"])
            eq = real + floating(x["t_ein"])
            if tag not in tag_start:
                t0 = int(pd.Timestamp(tag, tz="UTC").timestamp() * 1000)
                tag_start[tag] = sum(g["R"] for g in ok if g["t_aus"] <= t0) + floating(t0)
            pct = (eq - tag_start[tag]) * risk
            if pct <= -cfg.DAILY_LOSS_LIMIT_PCT or pct >= cfg.DAILY_PROFIT_LIMIT_PCT: continue
        offen.append(x); ok.append(x)
    return ok

def kennzahlen(tr, risk):
    if not tr: return {"Trades": 0}
    r = np.array([x["R"] for x in tr]); eq = np.cumsum(r)
    g, v = r[r > 0].sum(), -r[r < 0].sum()
    mon = pd.Series(r, index=pd.to_datetime([x["t_ein"] for x in tr], unit="ms").strftime("%Y-%m")).groupby(level=0).sum()
    return {"Trades": len(r), "WR": f"{(r > 0).mean():.0%}", "PF": round(g / v, 2) if v > 0 else float("inf"), "Summe_R": round(r.sum(), 1),
            "Konto_%": round(r.sum() * risk, 1), "MaxDD_R": round(float((np.maximum.accumulate(eq) - eq).max()), 1),
            "Schnitt_R": round(r.mean(), 2), "Monate_plus": f"{(mon > 0).sum()}/{len(mon)}", "TP/SL/sonst": "/".join(str(sum(1 for x in tr if x['grund'] == g)) for g in ("TP", "SL")) + f"/{sum(1 for x in tr if x['grund'] not in ('TP', 'SL'))}"}

if __name__ == "__main__":
    bot, tf = sys.argv[1], sys.argv[3]
    tfs = {a.split(":")[0]: (a.split(":")[1] if ":" in a else tf) for a in sys.argv[2].split(",")}   # z. B. XAU:H4,EUR:H1
    assets = list(tfs)
    cfg, st = lade_bot(bot)
    kurse = {a: lade_ticks(a) for a in assets}
    if bot == "divergenz":
        ka, kb = kerzen(assets[0], tfs[assets[0]]), kerzen(assets[1], tfs[assets[1]])
        sigs = {assets[0]: signale(bot, cfg, st, ka, kb)}
    else:
        sigs = {a: signale(bot, cfg, st, kerzen(a, tfs[a])) for a in assets}
    alle = [x for a in sigs for x in handel(bot, cfg, a, sigs[a], *kurse[a])]
    ok = portfolio(bot, cfg, alle, kurse)   # max. 1 Position je Symbol, Gesamtgrenze, Tageslimits (David)
    z = {"bot": bot, "assets": "+".join(assets), "tf": "+".join(sorted(set(tfs.values()))), "Signale": len(alle), **kennzahlen(ok, cfg.RISK_PERCENT)}
    zeit = {a: (pd.to_datetime(kurse[a][0][0], unit="ms").strftime("%Y-%m-%d"), pd.to_datetime(kurse[a][0][-1], unit="ms").strftime("%Y-%m-%d")) for a in assets}
    z["Zeitraum"] = " | ".join(f"{a} {v[0]}..{v[1]}" for a, v in zeit.items())
    print(json.dumps(z, ensure_ascii=False), flush=True)
    pd.DataFrame(ok).to_csv(f"nacht/r468_trades_{bot}_{'+'.join(f'{a}-{tfs[a]}' for a in assets)}.csv", index=False)
