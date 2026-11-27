"""
GOLD-NACHT-BOT (GNF) fuer MetaTrader 5 - XAUUSD.

Ablauf (Zeiten New York, Serverzeit = NY + SERVER_MINUS_NY_H):
  1. Verbindet sich mit dem laufenden MT5-Terminal, verweigert Echtgeld solange ALLOW_REAL_ACCOUNT = False.
  2. Kurz nach 08:20 NY: Nachtbewegung (20:00 -> 08:19) gegen 0,5 x ATR20 pruefen (strategy.signal).
  3. Signal -> Market-Order in Nachtrichtung MIT Stop (0,5 x ATR20 vom Einstieg), kein Ziel.
  4. Spaetestens 16:25 NY schliessen; nie ueber Nacht (auch nach Neustart / am Folgetag sofort zu).
  5. Hoechstens 1 Trade je Tag, nur Positionen mit MAGIC_NUMBER. Log: bot.log, Journal: trades.csv.

Start: python bot.py   (oder start_bot.bat)      Stopp: Strg + C (der Stop liegt beim Broker).
"""
from __future__ import annotations

import csv
import json
import logging
import math
import os
import sys
import time
from datetime import datetime, timezone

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
log = logging.getLogger("gnf")

JOURNAL_COLS = ["zeit_server", "handelstag", "ereignis", "richtung", "lots", "preis", "sl", "atr", "nacht", "grund", "gewinn"]


# ----------------------------------------------------------------------
# Zustand und Journal
# ----------------------------------------------------------------------
def state_laden() -> dict:
    try:
        with open(config.STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"tag": "", "entschieden": False, "offen_ticket": None}


def state_speichern(st: dict) -> None:
    tmp = config.STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, config.STATE_FILE)


def journal(row: dict) -> None:
    neu = not os.path.exists(config.JOURNAL_FILE)
    with open(config.JOURNAL_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=JOURNAL_COLS, delimiter=";")
        if neu:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in JOURNAL_COLS})


# ----------------------------------------------------------------------
# Verbindung und Pruefungen
# ----------------------------------------------------------------------
def verbinden() -> None:
    kw = dict(login=config.MT5_LOGIN, password=config.MT5_PASSWORD, server=config.MT5_SERVER) if config.MT5_LOGIN else {}
    if not mt5.initialize(**kw):
        log.error(f"MT5-Initialisierung fehlgeschlagen: {mt5.last_error()} - laeuft das Terminal und ist es eingeloggt?")
        sys.exit(1)
    acc = mt5.account_info()
    if acc is None:
        log.error("Kein Konto gefunden - im MT5-Terminal einloggen."); mt5.shutdown(); sys.exit(1)
    demo = acc.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
    log.info(f"Verbunden: Konto {acc.login} ({acc.server}), {'DEMO' if demo else 'ECHTGELD'}, Balance {acc.balance:.2f} {acc.currency}")
    if not demo and not config.ALLOW_REAL_ACCOUNT:
        log.error("SICHERHEITSSTOPP: Echtgeldkonto, aber ALLOW_REAL_ACCOUNT = False (config.py)."); mt5.shutdown(); sys.exit(1)


def symbol_pruefen() -> None:
    info = mt5.symbol_info(config.SYMBOL)
    if info is None:
        log.error(f"{config.SYMBOL}: beim Broker nicht gefunden - Symbolname in config.py anpassen (z. B. 'GOLD')."); mt5.shutdown(); sys.exit(1)
    if not info.visible and not mt5.symbol_select(config.SYMBOL, True):
        log.error(f"{config.SYMBOL}: konnte nicht aktiviert werden ({mt5.last_error()})."); mt5.shutdown(); sys.exit(1)
    log.info(f"{config.SYMBOL}: Kontraktgroesse {info.trade_contract_size}, Lot min/Schritt/max {info.volume_min}/{info.volume_step}/{info.volume_max}, "
             f"Stellen {info.digits}")


def serverzeit_pruefen() -> None:
    """Vergleicht Server-Tickzeit mit echter UTC-Zeit und der New-York-Zeit -> warnt, wenn SERVER_MINUS_NY_H nicht passt."""
    tick = mt5.symbol_info_tick(config.SYMBOL)
    if tick is None:
        log.warning("Kein Tick - Serverzeit-Pruefung uebersprungen."); return
    jetzt_utc = datetime.now(timezone.utc)
    if abs(jetzt_utc.timestamp() - tick.time) > 6 * 3600 + 1800 and abs((tick.time - jetzt_utc.timestamp()) / 3600) > 13:
        log.warning("Letzter Tick ist alt (Markt geschlossen?) - Serverzeit-Pruefung ungenau.")
    server_minus_utc = round((tick.time - jetzt_utc.timestamp()) / 3600)
    ny = pd.Timestamp(jetzt_utc).tz_convert("America/New_York")
    ny_minus_utc = round(ny.utcoffset().total_seconds() / 3600)
    ist = server_minus_utc - ny_minus_utc
    if ist != config.SERVER_MINUS_NY_H:
        log.warning(f"ACHTUNG: Serverzeit scheint NY {ist:+d} h zu sein, eingestellt ist {config.SERVER_MINUS_NY_H:+d} h. "
                    f"Ist der Markt offen und stimmt die PC-Uhr, SERVER_MINUS_NY_H in config.py auf {ist} setzen!")
    else:
        log.info(f"Serverzeit = New York + {ist} h - passt.")


# ----------------------------------------------------------------------
# Daten, Positionen, Lots
# ----------------------------------------------------------------------
def kerzen(tf, anzahl: int) -> pd.DataFrame | None:
    """Fertige Kerzen (laufende Kerze wird entfernt)."""
    try:
        r = mt5.copy_rates_from_pos(config.SYMBOL, tf, 0, anzahl)
    except Exception as exc:
        log.warning(f"Kursabruf fehlgeschlagen: {exc}"); return None
    if r is None or len(r) < 2:
        return None
    return pd.DataFrame(r).iloc[:-1]


def bot_positionen() -> list:
    pos = mt5.positions_get(symbol=config.SYMBOL)
    return [p for p in (pos or []) if p.magic == config.MAGIC_NUMBER]


def runden(preis: float, info) -> float:
    return round(round(preis / info.point) * info.point, info.digits)


def lots_berechnen(is_long: bool, einstieg: float, sl: float, info) -> float | None:
    step = info.volume_step or 0.01
    if config.LOT_MODUS == "fest":
        lots = math.floor(config.LOTS_FEST / step + 1e-9) * step
    else:
        acc = mt5.account_info()
        typ = mt5.ORDER_TYPE_BUY if is_long else mt5.ORDER_TYPE_SELL
        je_lot = mt5.order_calc_profit(typ, config.SYMBOL, 1.0, einstieg, sl)
        if je_lot is None or abs(je_lot) <= 0:
            log.warning(f"order_calc_profit fehlgeschlagen ({mt5.last_error()}) - kein Trade."); return None
        lots = math.floor(acc.equity * config.RISIKO_PROZENT / 100 / abs(je_lot) / step) * step
    lots = round(min(max(lots, 0.0), info.volume_max), 8)
    if lots < info.volume_min:
        if config.LOT_MODUS == "risiko":
            log.warning(f"Risiko-Lots {lots} unter Broker-Minimum {info.volume_min} - kein Trade (Konto zu klein fuer {config.RISIKO_PROZENT} %)."); return None
        lots = info.volume_min
    return lots


def senden(req: dict):
    res = None
    for filling in (mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN):
        req["type_filling"] = filling
        res = mt5.order_send(req)
        if res is not None and res.retcode == mt5.TRADE_RETCODE_DONE:
            return res
    return res


def position_schliessen(pos, grund: str, st: dict) -> bool:
    tick = mt5.symbol_info_tick(config.SYMBOL)
    if tick is None:
        log.error(f"Kein Kurs zum Schliessen von {pos.ticket}."); return False
    lang = pos.type == mt5.POSITION_TYPE_BUY
    res = senden({"action": mt5.TRADE_ACTION_DEAL, "symbol": config.SYMBOL, "volume": pos.volume, "position": pos.ticket,
                  "type": mt5.ORDER_TYPE_SELL if lang else mt5.ORDER_TYPE_BUY, "price": tick.bid if lang else tick.ask,
                  "deviation": 50, "magic": config.MAGIC_NUMBER, "comment": ("GNF " + grund)[:31], "type_time": mt5.ORDER_TIME_GTC})
    if res is not None and res.retcode == mt5.TRADE_RETCODE_DONE:
        gewinn = pos.profit
        log.info(f"Position {pos.ticket} geschlossen ({grund}) @ {res.price} | Gewinn ca. {gewinn:+.2f}")
        journal({"zeit_server": tick.time, "handelstag": st.get("tag"), "ereignis": "Schliessen", "richtung": "LONG" if lang else "SHORT",
                 "lots": pos.volume, "preis": res.price, "grund": grund, "gewinn": round(gewinn, 2)})
        st["offen_ticket"] = None; state_speichern(st)
        return True
    log.critical(f"Position {pos.ticket} konnte NICHT geschlossen werden (Retcode {res.retcode if res else '?'}) - BITTE MANUELL PRUEFEN!")
    return False


def oeffnen(sig: dict, st: dict) -> None:
    info = mt5.symbol_info(config.SYMBOL); tick = mt5.symbol_info_tick(config.SYMBOL)
    if info is None or tick is None:
        log.warning("Keine Symbol-/Kursdaten - kein Trade."); return
    if info.trade_mode != mt5.SYMBOL_TRADE_MODE_FULL:
        log.info(f"Handel derzeit nicht moeglich (trade_mode={info.trade_mode}) - kein Trade."); return
    spread = tick.ask - tick.bid
    if spread > config.MAX_SPREAD:
        log.warning(f"Spread {spread:.2f} > MAX_SPREAD {config.MAX_SPREAD} - heute kein Trade."); return
    lang = sig["richtung"] > 0; preis = tick.ask if lang else tick.bid
    sl = runden(preis - sig["richtung"] * sig["stop_abst"], info)
    lots = lots_berechnen(lang, preis, sl, info)
    if lots is None:
        return
    res = senden({"action": mt5.TRADE_ACTION_DEAL, "symbol": config.SYMBOL, "volume": lots, "price": preis, "sl": sl, "tp": 0.0,
                  "type": mt5.ORDER_TYPE_BUY if lang else mt5.ORDER_TYPE_SELL, "deviation": 50, "magic": config.MAGIC_NUMBER,
                  "comment": "GNF", "type_time": mt5.ORDER_TIME_GTC})
    if res is None or res.retcode != mt5.TRADE_RETCODE_DONE:
        log.error(f"Order abgelehnt: Retcode {res.retcode if res else '?'} {mt5.last_error()}"); return
    pos = bot_positionen()
    if not pos:
        log.error("Order ausgefuehrt, aber keine Position gefunden - BITTE IM TERMINAL PRUEFEN!"); return
    p = pos[0]
    sl_echt = runden(p.price_open - sig["richtung"] * sig["stop_abst"], info)     # Stop vom echten Einstieg (wie im Backtest)
    if abs(sl_echt - p.sl) >= info.point / 2:
        r2 = mt5.order_send({"action": mt5.TRADE_ACTION_SLTP, "symbol": config.SYMBOL, "position": p.ticket, "sl": sl_echt, "tp": 0.0, "magic": config.MAGIC_NUMBER})
        if r2 is None or r2.retcode != mt5.TRADE_RETCODE_DONE:
            log.warning(f"Stop-Korrektur auf {sl_echt} abgelehnt - Stop bleibt {p.sl}.")
        else:
            sl = sl_echt
    log.info(f"EINSTIEG {'LONG' if lang else 'SHORT'} {lots} Lot @ {p.price_open}, Stop {sl} | {sig['grund']}")
    journal({"zeit_server": tick.time, "handelstag": st["tag"], "ereignis": "Einstieg", "richtung": "LONG" if lang else "SHORT", "lots": lots,
             "preis": p.price_open, "sl": sl, "atr": round(sig["atr"], 2), "nacht": round(sig["nacht"], 2), "grund": sig["grund"]})
    st["offen_ticket"] = p.ticket; state_speichern(st)


def stop_pruefen(st: dict) -> None:
    """Merkt, wenn der Broker die Position per Stop geschlossen hat (Journal-Eintrag)."""
    t = st.get("offen_ticket")
    if not t or any(p.ticket == t for p in bot_positionen()):
        return
    gewinn, preis = "", ""
    try:
        deals = mt5.history_deals_get(position=t) or []
        aus = [d for d in deals if d.entry == mt5.DEAL_ENTRY_OUT]
        if aus:
            gewinn = round(sum(d.profit + d.commission + d.swap for d in deals), 2); preis = aus[-1].price
    except Exception:
        pass
    log.info(f"Position {t} beim Broker geschlossen (Stop) @ {preis} | Gewinn {gewinn}")
    journal({"handelstag": st.get("tag"), "ereignis": "Schliessen", "preis": preis, "grund": "Stop (Broker)", "gewinn": gewinn})
    st["offen_ticket"] = None; state_speichern(st)


# ----------------------------------------------------------------------
# Ein Pruefdurchlauf (jetzt = Server-Sekunden der letzten Kursaenderung)
# ----------------------------------------------------------------------
def zyklus(jetzt: int, st: dict) -> None:
    ny = pd.Timestamp(jetzt - config.SERVER_MINUS_NY_H * 3600, unit="s")
    tag = strategy.handelstag(ny); tag_s = tag.strftime("%Y-%m-%d"); ts = int(strategy.ts_min(ny.hour * 60 + ny.minute))
    stop_pruefen(st)
    # 1) nie ueber 16:25 hinaus und nie in die naechste Sitzung halten
    for p in bot_positionen():
        p_tag = strategy.handelstag(pd.Timestamp(p.time - config.SERVER_MINUS_NY_H * 3600, unit="s"))
        if p_tag != tag:
            position_schliessen(p, "Sitzungswechsel", st)
        elif ts >= strategy.ts_min(strategy.hhmm(config.AUSSTIEG)):
            position_schliessen(p, "Zeitausstieg 16:25", st)
    # 2) neuer Handelstag
    if st.get("tag") != tag_s:
        st.update({"tag": tag_s, "entschieden": False}); state_speichern(st)
    # 3) Einstiegsfenster 08:20 bis 08:20 + EINSTIEG_FENSTER_MIN
    ein = strategy.ts_min(strategy.hhmm(config.EINSTIEG))
    if not st["entschieden"] and ein <= ts < ein + config.EINSTIEG_FENSTER_MIN:
        st["entschieden"] = True; state_speichern(st)
        if bot_positionen():
            log.info("Einstieg ausgelassen: es ist noch eine Bot-Position offen."); return
        m1, m5 = kerzen(mt5.TIMEFRAME_M1, config.BARS_M1), kerzen(mt5.TIMEFRAME_M5, config.BARS_M5)
        if m1 is None or m5 is None:
            log.warning("Keine Kerzen - heute kein Trade."); return
        sig = strategy.signal(m1, m5, tag, config)
        if sig["richtung"] == 0:
            log.info(f"{tag_s}: kein Trade - {sig['grund']}"); return
        log.info(f"{tag_s}: SIGNAL {'LONG' if sig['richtung'] > 0 else 'SHORT'} - {sig['grund']}")
        oeffnen(sig, st)


def main() -> None:
    verbinden(); symbol_pruefen(); serverzeit_pruefen()
    st = state_laden(); letzter_herzschlag = 0
    log.info(f"GNF laeuft: {config.SYMBOL}, {'fest ' + str(config.LOTS_FEST) + ' Lot' if config.LOT_MODUS == 'fest' else str(config.RISIKO_PROZENT) + ' % Risiko'}, "
             f"Einstieg {config.EINSTIEG} NY, Ausstieg {config.AUSSTIEG} NY. Stopp mit Strg + C.")
    try:
        while True:
            tick = mt5.symbol_info_tick(config.SYMBOL)
            if tick is not None and tick.time:
                zyklus(int(tick.time), st)
                if time.time() - letzter_herzschlag > config.HEARTBEAT_MINUTES * 60:
                    letzter_herzschlag = time.time()
                    ny = pd.Timestamp(int(tick.time) - config.SERVER_MINUS_NY_H * 3600, unit="s")
                    log.info(f"Lebenszeichen: NY {ny:%Y-%m-%d %H:%M}, Bot-Positionen {len(bot_positionen())}, Bid {tick.bid}")
            time.sleep(config.POLL_SECONDS)
    except KeyboardInterrupt:
        log.info("Gestoppt (Strg + C). Offene Position behaelt ihren Stop beim Broker - Zeitausstieg 16:25 dann von Hand!")
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
