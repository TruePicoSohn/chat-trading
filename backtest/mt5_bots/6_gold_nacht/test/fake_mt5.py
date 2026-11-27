"""
Nachgebautes MetaTrader5-Paket NUR fuer den Test (nicht fuer echten Handel): spielt historische Gold-1-Minuten-Kerzen ab.
Uhr = Eroeffnung der aktuellen Kerze (Serverzeit). Markt-Orders fuellen zum aktuellen Kurs (Mitte, Spread einstellbar),
Stops werden im Kerzenverlauf geprueft (Luecke zur Eroeffnung -> Fuellung zur Eroeffnung, sonst genau am Stop).
"""
from __future__ import annotations
from types import SimpleNamespace as NS
import numpy as np

TIMEFRAME_M1, TIMEFRAME_M5 = 1, 5
ACCOUNT_TRADE_MODE_DEMO = 0
SYMBOL_TRADE_MODE_FULL = 4
POSITION_TYPE_BUY, POSITION_TYPE_SELL = 0, 1
ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
TRADE_ACTION_DEAL, TRADE_ACTION_SLTP = 1, 6
ORDER_TIME_GTC = 0
ORDER_FILLING_FOK, ORDER_FILLING_IOC, ORDER_FILLING_RETURN = 0, 1, 2
TRADE_RETCODE_DONE = 10009
DEAL_ENTRY_IN, DEAL_ENTRY_OUT = 0, 1

_DT = np.dtype([("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"), ("close", "<f8")])


class Welt:
    def __init__(self, t, o, h, l, c, spread=0.0, kontrakt=100.0, punkt=0.1, stellen=1):
        self.t, self.o, self.h, self.l, self.c = t, o, h, l, c
        b5 = t // 300; st = np.r_[0, np.flatnonzero(np.diff(b5)) + 1]; en = np.r_[st[1:], len(t)]
        self.m5 = np.zeros(len(st), _DT); self.m5["time"] = b5[st] * 300; self.m5["open"] = o[st]
        self.m5["high"] = np.maximum.reduceat(h, st); self.m5["low"] = np.minimum.reduceat(l, st); self.m5["close"] = c[en - 1]
        self.m5_von_m1 = np.searchsorted(st, np.arange(len(t)), side="right") - 1
        self.i = 0; self.preis = o[0]; self.spread = spread; self.kontrakt = kontrakt; self.punkt = punkt; self.stellen = stellen
        self.pos = {}; self.deals = []; self.ticket = 1000; self.equity = 100000.0; self.fills = []


W: Welt | None = None


def initialize(**kw): return True
def shutdown(): return True
def last_error(): return (0, "ok")
def symbol_select(s, an): return True


def account_info():
    return NS(login=1, server="SIM", trade_mode=ACCOUNT_TRADE_MODE_DEMO, balance=W.equity, equity=W.equity, currency="USD", margin_free=1e9)


def symbol_info(s):
    return NS(visible=True, trade_contract_size=W.kontrakt, volume_min=0.01, volume_step=0.01, volume_max=100.0, digits=W.stellen,
              point=W.punkt, trade_mode=SYMBOL_TRADE_MODE_FULL, trade_tick_size=W.punkt, trade_tick_value=W.punkt * W.kontrakt)


def symbol_info_tick(s):
    return NS(time=int(W.t[W.i]), bid=W.preis - W.spread / 2, ask=W.preis + W.spread / 2)


def copy_rates_from_pos(s, tf, start, anzahl):
    i = W.i
    if tf == TIMEFRAME_M1:
        a = np.zeros(min(anzahl, i + 1), _DT); lo = i + 1 - len(a)
        a["time"] = W.t[lo:i + 1]; a["open"] = W.o[lo:i + 1]; a["high"] = W.h[lo:i + 1]; a["low"] = W.l[lo:i + 1]; a["close"] = W.c[lo:i + 1]
        a[-1]["high"] = a[-1]["low"] = a[-1]["close"] = a[-1]["open"]                  # laufende Kerze: nur Eroeffnung bekannt
        return a
    k = W.m5_von_m1[i]; lo = max(0, k + 1 - anzahl)
    return W.m5[lo:k + 1].copy()                                                       # letzte = laufende M5-Kerze (Bot entfernt sie)


def positions_get(symbol=None):
    return list(W.pos.values())


def order_calc_profit(typ, s, vol, a, b):
    return (b - a) * vol * W.kontrakt * (1 if typ == ORDER_TYPE_BUY else -1)


def order_calc_margin(typ, s, vol, p): return 0.0


def _schliessen(p, preis, grund):
    sd = 1 if p.type == POSITION_TYPE_BUY else -1
    gewinn = (preis - p.price_open) * sd * p.volume * W.kontrakt
    W.deals.append(NS(position_id=p.ticket, entry=DEAL_ENTRY_OUT, price=preis, profit=gewinn, commission=0.0, swap=0.0))
    W.fills.append((int(W.t[W.i]), "aus", grund, sd, p.volume, preis))
    W.equity += gewinn; del W.pos[p.ticket]


def order_send(req):
    if req["action"] == TRADE_ACTION_SLTP:
        p = W.pos.get(req["position"])
        if p is None: return NS(retcode=10013, price=0.0, order=0)
        p.sl = req["sl"]; return NS(retcode=TRADE_RETCODE_DONE, price=0.0, order=0)
    lang = req["type"] == ORDER_TYPE_BUY; preis = W.preis + (W.spread / 2 if lang else -W.spread / 2)
    if req.get("position"):
        p = W.pos.get(req["position"])
        if p is None: return NS(retcode=10013, price=0.0, order=0)
        _schliessen(p, preis, req.get("comment", "")); return NS(retcode=TRADE_RETCODE_DONE, price=preis, order=0)
    W.ticket += 1
    W.pos[W.ticket] = NS(ticket=W.ticket, magic=req["magic"], type=POSITION_TYPE_BUY if lang else POSITION_TYPE_SELL, volume=req["volume"],
                         price_open=preis, sl=req.get("sl", 0.0), time=int(W.t[W.i]), profit=0.0)
    W.deals.append(NS(position_id=W.ticket, entry=DEAL_ENTRY_IN, price=preis, profit=0.0, commission=0.0, swap=0.0))
    W.fills.append((int(W.t[W.i]), "ein", "", 1 if lang else -1, req["volume"], preis))
    return NS(retcode=TRADE_RETCODE_DONE, price=preis, order=W.ticket)


def history_deals_get(position=None):
    return [d for d in W.deals if d.position_id == position]


# ---------------- Simulation: Stops pruefen ----------------
def stops_eroeffnung():
    for p in list(W.pos.values()):
        if p.sl and (W.o[W.i] <= p.sl if p.type == POSITION_TYPE_BUY else W.o[W.i] >= p.sl):
            _schliessen(p, W.o[W.i], "Stop (Luecke)")


def stops_kerze():
    for p in list(W.pos.values()):
        if p.sl and (W.l[W.i] <= p.sl if p.type == POSITION_TYPE_BUY else W.h[W.i] >= p.sl):
            _schliessen(p, p.sl, "Stop")
    for p in W.pos.values():
        sd = 1 if p.type == POSITION_TYPE_BUY else -1; p.profit = (W.c[W.i] - p.price_open) * sd * p.volume * W.kontrakt
