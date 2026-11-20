"""
BTC-Bot für MetaTrader 5 (gebaut für Vantage, Symbol BTCUSD) — Forschung 20.11.2026 (r553-r559).

Bausteine (Details in strategy.py):
  T  Tages-Trend nur Long (8-Regel-Ensemble, Vola-Ziel 50 %/Jahr)     -> nach jedem UTC-Tagesschluss nachjustieren
  W  CME-Wochenende mitgehen (So 18:00 New York, Stop Freitagskurs, Ziel 2R, max. 5 Tage)
  U  Long 21:00-23:00 UTC jeden Tag

Backtest 2019-01..2026-10 (Binance-1s-Daten, 3 Bp Rundturn + echtes Funding): CAGR ~93 %, MaxDD -39 %, 56 % Monate im Plus,
ABER 2025 -12 %, 2026 -4 %. Realistisch eher die Hälfte. Siehe LIESMICH.txt.

Start:  python bot.py      Stopp: Strg + C  (W-Positionen behalten ihren Stop/Ziel beim Broker; T/U bleiben offen!)
"""
from __future__ import annotations

import csv
import json
import logging
import math
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pandas as pd

import config
import strategy

try:
    import MetaTrader5 as mt5
except ImportError:
    print("FEHLER: MetaTrader5-Paket fehlt. Installieren mit:  pip install MetaTrader5 pandas numpy")
    sys.exit(1)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
                    handlers=[logging.FileHandler(config.LOG_FILE, encoding="utf-8"), logging.StreamHandler()])
log = logging.getLogger("btc")
OFFSET: int | None = None   # Serverzeit minus UTC in Sekunden (Vantage: +2 h / +3 h). None = unbekannt -> kein Handel
SYM = config.SYMBOL


# ---------------------------------------------------------------- Zustand / Journal
def state_load() -> dict:
    if os.path.exists(config.STATE_FILE):
        try:
            with open(config.STATE_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            log.warning("Zustandsdatei unlesbar - starte leer.")
    return {}


def state_save(st: dict) -> None:
    with open(config.STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)


def journal(ereignis: str, baustein: str, richtung: int, lots: float, preis: float, sl: float = 0, tp: float = 0, grund: str = "") -> None:
    neu = not os.path.exists(config.JOURNAL_FILE)
    acc = mt5.account_info()
    with open(config.JOURNAL_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        if neu:
            w.writerow(["zeit_utc", "ereignis", "baustein", "richtung", "lots", "preis", "sl", "tp", "equity", "grund"])
        w.writerow([jetzt().strftime("%Y-%m-%d %H:%M:%S"), ereignis, baustein, richtung, lots, round(preis, 2), sl, tp,
                    round(acc.equity, 2) if acc else "", grund])


# ---------------------------------------------------------------- Verbindung / Zeit / Kurse
def jetzt() -> datetime:
    return datetime.now(timezone.utc)


def connect() -> None:
    kw = dict(login=config.MT5_LOGIN, password=config.MT5_PASSWORD, server=config.MT5_SERVER) if config.MT5_LOGIN else {}
    if not mt5.initialize(**kw):
        log.error(f"MT5-Start fehlgeschlagen: {mt5.last_error()} - Terminal gestartet und eingeloggt?")
        sys.exit(1)
    acc = mt5.account_info()
    if acc is None:
        log.error("Kein Konto - im MT5-Terminal einloggen.")
        sys.exit(1)
    demo = acc.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
    log.info(f"Verbunden: Konto {acc.login} ({acc.server}) {'DEMO' if demo else 'ECHTGELD'}, Equity {acc.equity:.2f} {acc.currency}, Hebel 1:{acc.leverage}")
    if not demo and not config.ALLOW_REAL_ACCOUNT:
        log.error("SICHERHEITSSTOPP: Echtgeldkonto, aber ALLOW_REAL_ACCOUNT=False.")
        mt5.shutdown()
        sys.exit(1)
    if not mt5.symbol_select(SYM, True) or mt5.symbol_info(SYM) is None:
        log.error(f"Symbol {SYM} nicht gefunden - in config.py den genauen Namen aus der Marktübersicht eintragen.")
        sys.exit(1)
    i = mt5.symbol_info(SYM)
    log.info(f"{SYM}: Kontraktgröße {i.trade_contract_size}, Mindest-Lot {i.volume_min}, Schritt {i.volume_step}, Spread {i.spread} Punkte")


def offset_aktualisieren() -> None:
    """Serverzeit-Versatz aus dem letzten Tick (nur wenn der Tick frisch ist)."""
    global OFFSET
    if config.SERVER_UTC_OFFSET_STUNDEN is not None:
        OFFSET = int(config.SERVER_UTC_OFFSET_STUNDEN * 3600)
        return
    t = mt5.symbol_info_tick(SYM)
    if t is None:
        return
    roh = t.time - time.time()
    gerundet = round(roh / 1800) * 1800
    if abs(roh - gerundet) < 300 and abs(gerundet) <= 14 * 3600:
        if gerundet != OFFSET:
            OFFSET = int(gerundet)
            log.info(f"Serverzeit = UTC {OFFSET / 3600:+.1f} h")
    elif OFFSET is None:
        log.warning("Serverzeit-Versatz nicht erkennbar (kein frischer Tick). Kein Handel, bis er bekannt ist - "
                    "oder in config.py SERVER_UTC_OFFSET_STUNDEN eintragen.")


def kerzen(tf, n: int) -> pd.DataFrame | None:
    r = mt5.copy_rates_from_pos(SYM, tf, 0, n)
    if r is None or len(r) == 0:
        log.warning(f"Keine Kerzen ({mt5.last_error()})")
        return None
    d = pd.DataFrame(r)
    d.index = pd.to_datetime(d["time"] - OFFSET, unit="s")      # -> UTC (naiv)
    return d[["open", "high", "low", "close"]]


def kurs() -> tuple[float, float]:
    t = mt5.symbol_info_tick(SYM)
    return (t.bid, t.ask) if t else (0.0, 0.0)


def konto_usd() -> float:
    acc = mt5.account_info()
    if acc.currency == "USD":
        return acc.equity
    for s, inv in ((f"{acc.currency}USD", False), (f"USD{acc.currency}", True)):
        if mt5.symbol_select(s, True) and mt5.symbol_info_tick(s):
            p = mt5.symbol_info_tick(s).bid
            return acc.equity / p if inv else acc.equity * p
    log.warning(f"Kein Umrechnungskurs für {acc.currency} - rechne 1:1.")
    return acc.equity


# ---------------------------------------------------------------- Positionen / Orders
def meine(baustein: str | None = None) -> list:
    pos = mt5.positions_get(symbol=SYM) or []
    pos = [p for p in pos if p.magic == config.MAGIC_NUMBER]
    return [p for p in pos if p.comment.startswith(f"BTC-{baustein}")] if baustein else pos


def wert_usd(lots: float, preis: float) -> float:
    return lots * mt5.symbol_info(SYM).trade_contract_size * preis


def lots_fuer(anteil: float, konto: float, preis: float) -> float:
    i = mt5.symbol_info(SYM)
    roh = anteil * konto / (preis * i.trade_contract_size)
    lots = math.floor(roh / i.volume_step + 1e-9) * i.volume_step
    if lots < i.volume_min:
        if config.MINDESTLOT_ERLAUBT and roh >= 0.5 * i.volume_min:
            log.info(f"Ziel {roh:.4f} Lot < Mindest-Lot {i.volume_min} -> nehme Mindest-Lot")
            lots = i.volume_min
        else:
            if roh > 0:
                log.info(f"Ziel {roh:.4f} Lot zu klein (Mindest-Lot {i.volume_min}) - übersprungen. Konto zu klein für diesen Baustein.")
            return 0.0
    return round(min(lots, i.volume_max), 6)


def senden(req: dict):
    for fill in (mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN):
        req["type_filling"] = fill
        res = mt5.order_send(req)
        if res is not None and res.retcode == mt5.TRADE_RETCODE_DONE:
            return res
    log.error(f"Order abgelehnt: {res.retcode if res else mt5.last_error()} {res.comment if res else ''}")
    return None


def oeffnen(baustein: str, richtung: int, lots: float, sl: float = 0.0, tp: float = 0.0) -> bool:
    if lots <= 0:
        return False
    bid, ask = kurs()
    preis = ask if richtung > 0 else bid
    konto = konto_usd()
    # Gesamthebel begrenzen
    offen = sum(wert_usd(p.volume, preis) for p in meine())
    frei = config.GESAMT_HEBEL_MAX * konto - offen
    if wert_usd(lots, preis) > frei:
        neu = lots_fuer(max(frei, 0) / konto, konto, preis) if frei > 0 else 0.0
        if wert_usd(neu, preis) > frei:
            neu = 0.0
        log.info(f"{baustein}: Gesamthebel-Grenze {config.GESAMT_HEBEL_MAX}x -> {lots} auf {neu} Lot gekürzt")
        lots = neu
        if lots <= 0:
            return False
    otyp = mt5.ORDER_TYPE_BUY if richtung > 0 else mt5.ORDER_TYPE_SELL
    marge = mt5.order_calc_margin(otyp, SYM, lots, preis)
    acc = mt5.account_info()
    if marge is not None and marge > 0.9 * acc.margin_free:
        log.warning(f"{baustein}: zu wenig freie Marge ({marge:.2f} > 90 % von {acc.margin_free:.2f}) - übersprungen")
        return False
    req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": SYM, "volume": lots, "type": otyp, "price": preis, "deviation": 200,
           "magic": config.MAGIC_NUMBER, "comment": f"BTC-{baustein}", "type_time": mt5.ORDER_TIME_GTC}
    if sl:
        req["sl"] = sl
    if tp:
        req["tp"] = tp
    res = senden(req)
    if res:
        log.info(f"✔ {baustein} {'LONG' if richtung > 0 else 'SHORT'} {lots} Lot @ {res.price or preis:.2f}  SL {sl or '-'}  TP {tp or '-'}")
        journal("auf", baustein, richtung, lots, res.price or preis, sl, tp)
        return True
    return False


def schliessen(p, grund: str, volumen: float | None = None) -> bool:
    bid, ask = kurs()
    lang = p.type == mt5.POSITION_TYPE_BUY
    vol = round(min(volumen or p.volume, p.volume), 6)
    req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": SYM, "volume": vol, "position": p.ticket,
           "type": mt5.ORDER_TYPE_SELL if lang else mt5.ORDER_TYPE_BUY, "price": bid if lang else ask, "deviation": 200,
           "magic": config.MAGIC_NUMBER, "comment": f"zu {grund}"[:31], "type_time": mt5.ORDER_TIME_GTC}
    res = senden(req)
    if res:
        log.info(f"✔ geschlossen {p.comment} {vol} Lot ({grund})")
        journal("zu", p.comment.replace("BTC-", ""), 1 if lang else -1, vol, res.price or req["price"], grund=grund)
        return True
    log.critical(f"✖ Position {p.ticket} ({p.comment}) NICHT geschlossen - bitte im Terminal prüfen!")
    return False


# ---------------------------------------------------------------- Bausteine
def baustein_T(st: dict, n: datetime) -> None:
    heute = n.strftime("%Y-%m-%d")
    if st.get("t_tag") == heute or (n.hour == 0 and n.minute < 3):
        return
    h1 = kerzen(mt5.TIMEFRAME_H1, config.H1_HISTORIE)
    if h1 is None:
        return
    d1 = strategy.tageskerzen_utc(h1, n)
    if len(d1) < 130:
        log.warning(f"T: nur {len(d1)} Tage Historie (>= 130 nötig) - im MT5 unter Extras/Optionen/Charts 'Max. Balken' erhöhen.")
        return
    ziel = strategy.trend_ziel(d1)
    bid, ask = kurs()
    mid = (bid + ask) / 2
    konto = konto_usd()
    ist = sum(p.volume for p in meine("T"))
    soll = lots_fuer(ziel, konto, mid) if ziel > 0 else 0.0
    abw = wert_usd(abs(soll - ist), mid) / konto
    log.info(f"T: Ziel {ziel:.2f}x Konto -> {soll} Lot, offen {ist} Lot (Abweichung {abw:.0%})")
    if soll == 0 and ist > 0:
        for p in meine("T"):
            schliessen(p, "T Ziel 0")
    elif abw > config.T_NACHJUSTIEREN_AB:
        if soll > ist:
            oeffnen("T", +1, round(soll - ist, 6))
        else:
            rest = round(ist - soll, 6)
            for p in sorted(meine("T"), key=lambda x: -x.volume):
                if rest <= 0:
                    break
                v = min(p.volume, rest)
                if schliessen(p, "T reduzieren", v):
                    rest = round(rest - v, 6)
    st["t_tag"] = heute
    st["t_ziel"] = round(ziel, 3)
    state_save(st)


def baustein_U(st: dict, n: datetime) -> None:
    heute = n.strftime("%Y-%m-%d")
    up = meine("U")
    if strategy.u_aktiv(n):
        if not up and st.get("u_tag") != heute and n.hour == 21 and n.minute < 10:
            bid, ask = kurs()
            spread_bp = (ask - bid) / ask * 1e4
            if spread_bp > 4:
                log.info(f"U: Spread {spread_bp:.1f} Bp > 4 Bp - heute kein U-Trade (Kosten fressen den Vorteil)")
            else:
                oeffnen("U", +1, lots_fuer(config.U_GEWICHT, konto_usd(), ask))
            st["u_tag"] = heute
            state_save(st)
    else:
        for p in up:
            schliessen(p, "U 23:00 UTC")


def baustein_W(st: dict, n: datetime) -> None:
    for p in meine("W"):
        offen_seit = datetime.fromtimestamp(p.time - OFFSET, timezone.utc)
        if n - offen_seit > timedelta(days=config.W_MAX_TAGE):
            schliessen(p, f"W {config.W_MAX_TAGE} Tage")
    fr, so = strategy.wochenend_zeiten(n)
    key = so.strftime("%Y-%m-%d")
    if meine("W") or st.get("w_wochenende") == key or not (so <= n < so + timedelta(minutes=15)):
        return
    st["w_wochenende"] = key
    state_save(st)
    m1 = kerzen(mt5.TIMEFRAME_M1, 6000)
    if m1 is None:
        return
    fr_naiv = fr.replace(tzinfo=None)
    nach = m1[m1.index >= fr_naiv]
    if nach.empty or (nach.index[0] - fr_naiv) > timedelta(minutes=30):
        log.warning(f"W: kein Kurs zu Freitag 17:00 NY ({fr_naiv} UTC) - Wochenende übersprungen")
        return
    kurs_fr = float(nach["open"].iloc[0])
    bid, ask = kurs()
    sig = strategy.wochenend_signal(kurs_fr, (bid + ask) / 2, config.W_ZIEL_R)
    if sig is None:
        return
    einstieg = ask if sig["richtung"] > 0 else bid
    if (sig["richtung"] > 0 and sig["stop"] >= bid) or (sig["richtung"] < 0 and sig["stop"] <= ask):
        log.info("W: Bewegung kleiner als der Spread - übersprungen")
        return
    i = mt5.symbol_info(SYM)
    if abs(einstieg - sig["stop"]) < (i.trade_stops_level + 1) * i.point:
        log.info("W: Stop zu nah (Broker-Mindestabstand) - übersprungen")
        return
    d = i.digits
    log.info(f"W: Fr 17:00 NY {kurs_fr:.2f} -> So 18:00 NY {(bid + ask) / 2:.2f}: {'LONG' if sig['richtung'] > 0 else 'SHORT'}")
    oeffnen("W", sig["richtung"], lots_fuer(config.W_GEWICHT, konto_usd(), einstieg), round(sig["stop"], d), round(sig["ziel"], d))


def tages_stopp(st: dict, n: datetime) -> bool:
    """True = heute gesperrt."""
    heute = n.strftime("%Y-%m-%d")
    eq = mt5.account_info().equity
    if st.get("tag") != heute:
        st["tag"], st["tag_start_eq"] = heute, eq
        state_save(st)
    if st.get("gesperrt") == heute:
        return True
    if eq < st["tag_start_eq"] * (1 - config.TAGES_VERLUST_STOPP):
        log.critical(f"Tagesverlust > {config.TAGES_VERLUST_STOPP:.0%} -> alle Bot-Positionen schließen, bis morgen Pause")
        for p in meine():
            schliessen(p, "Tagesstopp")
        st["gesperrt"] = heute
        state_save(st)
        return True
    return False


# ---------------------------------------------------------------- Hauptschleife
def main() -> None:
    connect()
    offset_aktualisieren()
    st = state_load()
    letzter_puls = 0.0
    log.info(f"Bausteine: T={config.T_AKTIV} W={config.W_AKTIV} U={config.U_AKTIV} | Gesamthebel max {config.GESAMT_HEBEL_MAX}x")
    while True:
        try:
            n = jetzt()
            if OFFSET is None or (n.minute == 1 and n.second < config.POLL_SECONDS):
                offset_aktualisieren()
            if OFFSET is not None and not tages_stopp(st, n):
                if config.T_AKTIV:
                    baustein_T(st, n)
                if config.U_AKTIV:
                    baustein_U(st, n)
                if config.W_AKTIV:
                    baustein_W(st, n)
            if time.time() - letzter_puls > config.HEARTBEAT_MINUTES * 60:
                bid, ask = kurs()
                acc = mt5.account_info()
                pos = ", ".join(f"{p.comment} {p.volume}" for p in meine()) or "keine"
                log.info(f"♥ {n:%Y-%m-%d %H:%M} UTC | {SYM} {bid:.2f}/{ask:.2f} (Spread {(ask - bid) / ask * 1e4:.1f} Bp) | "
                         f"Equity {acc.equity:.2f} {acc.currency} | T-Ziel {st.get('t_ziel', '?')} | Positionen: {pos}")
                letzter_puls = time.time()
        except KeyboardInterrupt:
            raise
        except Exception as e:
            log.exception(f"Fehler in der Schleife: {e} - weiter in {config.POLL_SECONDS}s")
        time.sleep(config.POLL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Gestoppt (Strg+C). Offene Positionen bleiben bestehen!")
        mt5.shutdown()
