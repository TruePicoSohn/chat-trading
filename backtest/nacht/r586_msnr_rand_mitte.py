# r586: Nachbau "Malaysian SnR - Rand & Mitte" (Nutzer-Pine, Basis = add9bf23 / 2.8PF-Datei identisch; erweitert = mgc_1to2crv...) und Test auf 625 MNQ-TICK-Tagen.
# Logik wie im Pine-Code: Level-TF 4h (CME-Raster 18/22/2/6/10/14 NY), A/V-Level (Farbwechsel, Level = Schluss der vorletzten Kerze) + Open/Close-Level, Toleranz 0,1 x ATR14(4h),
#   fresh/unfresh (Docht auf 4h-Basis), Rollenwechsel nach Koerper-Schluss, loeschen nach 2 Bruechen / 25 ATR / max 60 Level. Range = Hoch/Tief der letzten 30 4h-Kerzen,
#   Raender 25 %. Reversal: Docht durch Level am Rand (>= 2 Ticks) -> Stop-Order 1 Tick zurueck, gueltig 12 Chart-Kerzen; Continuation (Mitte, mit EMA50-Trend):
#   Schluss >= 2 Ticks durch Level -> Retest (Toleranz) -> Stop-Order 1 Tick ueber/unter der letzten Kerze. OCA, eine Position, Glattstellung 16:50 NY.
# Ausfuehrung Tick fuer Tick: Stop-Einstieg beim ersten Trade auf/hinter dem Ausloeser (+1 Tick Schlupf), Stop = erster Trade auf/hinter SL (-1 Tick), Ziel = Limit beim
#   Erreichen; Kosten 0,62 Pkt je Runde (0,62 $/Seite) wie in den Properties. Abweichung zu TV (bewusst): Fills werden VOR dem 4h-Check erkannt (wie in der erweiterten Fassung),
#   damit SL/TP einer gerade gefuellten Position nie geloescht werden.
import sys, os, glob, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
import ict_lib as I
from lesen import lies
TICK = 0.25; SLIP = 0.25; KOMM = 0.62
TICKS = {os.path.basename(f)[:10]: f for f in glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
TP_RR, TP_TICKS, TP_LVL, TP_MID, TP_OPP, TP_EXT = "RR", "TICKS", "LVL", "MID", "OPP", "EXT"

@numba.njit
def scan(t, p, a, b, pos_d, pos_sl, pos_tp, n_pend, pend_d, pend_trig):
    """Ticks a..b-1. Mit Position: erstes SL/TP -> (1=SL bzw. 2=TP, Index, Preis, -1). Ohne Position: erster ausgeloester Stop-Auftrag -> (3, Index, Preis, Auftrag)."""
    for k in range(a, b):
        x = p[k]
        if pos_d != 0:
            if (pos_d == 1 and x <= pos_sl) or (pos_d == -1 and x >= pos_sl): return 1, k, x, -1
            if pos_tp == pos_tp and ((pos_d == 1 and x >= pos_tp) or (pos_d == -1 and x <= pos_tp)): return 2, k, pos_tp, -1
        else:
            for q in range(n_pend):
                if (pend_d[q] == 1 and x >= pend_trig[q]) or (pend_d[q] == -1 and x <= pend_trig[q]): return 3, k, x, q
    return 0, -1, 0.0, -1

class Lvl:
    __slots__ = ("price", "side", "kind", "fresh", "touches", "breaks")
    def __init__(s, price, side, kind): s.price, s.side, s.kind, s.fresh, s.touches, s.breaks = price, side, kind, True, 0, 0

class Setup:
    def __init__(s, d, typ, sid): s.dir, s.typ, s.id = d, typ, sid; s.reset()
    def reset(s): s.stage = 0; s.retest = False; s.lvl = np.nan; s.t = 0; s.kind = ""; s.fresh = True; s.ext = np.nan; s.start = 0; s.trig = s.sl = s.tp = np.nan

def lauf(D, P, tf=5, start="2024-08-01", handel_ab="2024-11-25", ende="2026-11-25"):
    """P: Parameter-dict. Rueckgabe: Liste der Trades (pnl Pkt nach Kosten, Art, Typ/Fresh/Kind)."""
    O, H, L, C, LM, MI, T = D["O"], D["H"], D["L"], D["C"], D["LM"], D["MI"], D["T"]
    # Chart-Kerzen
    key = LM // tf; i0 = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); i1 = np.r_[i0[1:], len(key)] - 1
    co, chh, cl, cc = O[i0], np.maximum.reduceat(H, i0), np.minimum.reduceat(L, i0), C[i1]
    tb0 = T[i0]; tb1 = T[i1] + 60; mi_end = (MI[i1] + 1) % 1440
    # 4h-Kerzen (CME-Raster) und ihre Werte [1]/[2]
    hk = (LM - 18 * 60) // 240; h0 = np.flatnonzero(np.r_[True, hk[1:] != hk[:-1]]); h1 = np.r_[h0[1:], len(hk)] - 1
    ho, hh, hl, hc = O[h0], np.maximum.reduceat(H, h0), np.minimum.reduceat(L, h0), C[h1]
    pc = np.r_[np.nan, hc[:-1]]; tr = np.nanmax(np.c_[hh - hl, np.abs(hh - pc), np.abs(hl - pc)], axis=1)
    hatr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(); hema = pd.Series(hc).ewm(span=P["emaLen"], adjust=False).mean().to_numpy()
    rH = pd.Series(hh).rolling(P["rngLen"]).max().to_numpy(); rL = pd.Series(hl).rolling(P["rngLen"]).min().to_numpy()
    hb_of_chart = np.searchsorted(h0, i0, side="right") - 1                                  # 4h-Kerze, in der die Chart-Kerze beginnt
    j_start = np.searchsorted(tb0, pd.Timestamp(start).value // 10**9); j_handel = np.searchsorted(tb0, pd.Timestamp(handel_ab).value // 10**9)
    j_ende = np.searchsorted(tb0, pd.Timestamp(ende).value // 10**9)
    lvls = []; S = [Setup(-1, 0, "Rev S"), Setup(1, 0, "Rev L"), Setup(1, 1, "Cont L"), Setup(-1, 1, "Cont S")]
    pos = None; pend = {}; trades = []; cache = {}; htfTol = np.nan; flatSess = (P["flatH"] * 60 + P["flatM"] - 1080 + 1440) % 1440
    def zone(px, b):
        sz = rH[b] - rL[b]
        if not np.isfinite(sz) or sz <= 0: return 0
        return 1 if px >= rH[b] - sz * P["edgePct"] / 100 else (-1 if px <= rL[b] + sz * P["edgePct"] / 100 else 0)
    def combo_ok(typ, fresh, kind):
        M = P.get("matrix")
        return True if M is None else M.get((typ, fresh, kind), False)
    def lvl_ok(l, typ):
        if P["version"] == "erweitert": return (l.fresh or P["maxTouch"] == 0 or l.touches <= P["maxTouch"]) and combo_ok(typ, l.fresh, l.kind)
        tOK = P["maxTouch"] == 0 or l.touches <= P["maxTouch"]; fOK = P["tradeFresh"] if l.fresh else (P["tradeUnfresh"] and tOK)
        return fOK and (P["tradeOC"] if l.kind == "OC" else P["tradeClassic"])
    for j in range(max(j_start, 3), j_ende):
        b = hb_of_chart[j] - 1                                                               # letzte abgeschlossene 4h-Kerze ([1])
        if b < max(P["rngLen"], P["emaLen"], 3): continue
        neu_htf = hb_of_chart[j] != hb_of_chart[j - 1]; handeln = j >= j_handel
        sess_min = (mi_end[j] - 1080 + 1440) % 1440; flat_now = P["useFlat"] and sess_min + tf > flatSess
        # ---------- (a) innerhalb der Kerze: Ticks
        gefuellt = False; geschlossen = False
        if handeln and (pos is not None or pend):
            dat = pd.Timestamp(int(tb0[j]), unit="s").strftime("%Y-%m-%d"); fpf = TICKS.get(dat)
            if fpf is not None:
                if dat not in cache:
                    cache.clear(); dd = lies(fpf); cache[dat] = (dd.t.to_numpy(np.int64), dd.price.to_numpy(np.float64), dd.inst.to_numpy(np.int64))
                t, p, inst = cache[dat]; a = np.searchsorted(t, int(tb0[j]) * 10**9); e = np.searchsorted(t, int(tb1[j]) * 10**9)
                off = D["ADJ"][i0[j]]
                if a < e and inst[a] == D["INST"][i0[j]]:
                    k = a
                    while k < e:
                        if pos is not None:
                            code, kk, px, _ = scan(t, p, k, e, pos["d"], pos["sl"] - off, pos["tp"] - off if np.isfinite(pos["tp"]) else np.nan, 0, np.zeros(1, np.int64), np.zeros(1))
                            if code == 0: break
                            x = px - pos["d"] * SLIP if code == 1 else px
                            trades.append(dict(pnl=(x - (pos["fill"] - off)) * pos["d"] - KOMM, art="SL" if code == 1 else "TP", **pos["info"])); pos = None; geschlossen = True; k = kk + 1
                        elif pend:
                            ids = list(pend); pd_ = np.array([pend[i]["d"] for i in ids], np.int64); ptr = np.array([pend[i]["trig"] - off for i in ids])
                            code, kk, px, q = scan(t, p, k, e, 0, 0.0, 0.0, len(ids), pd_, ptr)
                            if code == 0: break
                            o = pend[ids[q]]; fill = px + o["d"] * SLIP + off                                 # zurueck in angepasste Kurse
                            if o["rel"]: sl = fill - o["d"] * o["slTk"] * TICK; tp = fill + o["d"] * o["tpTk"] * TICK
                            else: sl, tp = o["sl"], o["tp"]
                            pos = dict(d=o["d"], fill=fill, sl=sl, tp=tp, sid=ids[q], info=o["info"]); pend = {}; gefuellt = True; k = kk + 1    # OCA: Rest geloescht
                        else: break
        # ---------- (b) Kerzenschluss: Pine-Logik
        if neu_htf and np.isfinite(hc[b]) and np.isfinite(hatr[b]):
            tol = P["tolMult"] * hatr[b]; htfTol = tol
            for l in list(reversed(lvls)):
                if l.side == -1:
                    if hc[b] > l.price: l.side, l.fresh, l.touches, l.breaks = 1, True, 0, l.breaks + 1
                    elif hh[b] >= l.price - tol: l.touches += 1; l.fresh = False
                else:
                    if hc[b] < l.price: l.side, l.fresh, l.touches, l.breaks = -1, True, 0, l.breaks + 1
                    elif hl[b] <= l.price + tol: l.touches += 1; l.fresh = False
                if (P["maxBreaks"] > 0 and l.breaks >= P["maxBreaks"]) or (P["farMult"] > 0 and abs(l.price - hc[b]) > P["farMult"] * hatr[b]): lvls.remove(l)
            bull2, bear2, bull1, bear1 = hc[b - 1] > ho[b - 1], hc[b - 1] < ho[b - 1], hc[b] > ho[b], hc[b] < ho[b]
            neu = [(hc[b - 1], "A") if bull2 and bear1 else None, (hc[b - 1], "V") if bear2 and bull1 else None,
                   (hc[b - 1], "OC") if bull2 and bull1 else None, (hc[b - 1], "OC") if bear2 and bear1 else None]
            for x in neu:
                if x is None or (x[1] == "OC" and not P["useOC"]) or (x[1] != "OC" and not P["useClassic"]): continue
                if any(abs(l.price - x[0]) <= tol for l in lvls): continue
                side = 1 if hc[b] > x[0] else (-1 if hc[b] < x[0] else (-1 if x[1] == "A" else 1)); lvls.append(Lvl(x[0], side, x[1]))
            while len(lvls) > P["maxLvls"]: lvls.pop(0)
        if gefuellt:                                                                         # onFill: alle Setups abbrechen
            for s in S: s.reset()
        if neu_htf and np.isfinite(hc[b]):
            for s in S:
                if s.stage >= 1:
                    bad = (hc[b] > s.lvl if s.t == 1 else hc[b] < s.lvl) if s.typ == 0 else (hc[b] < s.lvl if s.t == 1 else hc[b] > s.lvl)
                    if bad: pend.pop(s.id, None); s.reset()
        can_place = pos is None and not flat_now
        trendUp, trendDn = hc[b] > hema[b], hc[b] < hema[b]; prev_close = cc[j - 1]
        def place(s, trig):
            isL = s.dir == 1; trig = round(trig / TICK) * TICK
            if P["slMode"] == "FIX": sl = trig - P["slTicks"] * TICK if isL else trig + P["slTicks"] * TICK
            else:
                slx = s.ext - P["slBufTk"] * TICK if isL else s.ext + P["slBufTk"] * TICK
                if P["version"] == "erweitert": slm = trig - P["minSlTk"] * TICK if isL else trig + P["minSlTk"] * TICK; slx = min(slx, slm) if isL else max(slx, slm)
                sl = slx
            sl = round(sl / TICK) * TICK; risk = trig - sl if isL else sl - trig
            tpm = P["revTp"] if s.typ == 0 else P["contTp"]; tpRR = round((trig + P["rr"] * risk if isL else trig - P["rr"] * risk) / TICK) * TICK; tgt = np.nan
            if tpm == TP_LVL and risk > 0:
                c_ = [l.price for l in lvls if (l.price >= trig + P["lvlMinRR"] * risk if isL else l.price <= trig - P["lvlMinRR"] * risk)]
                tgt = (min(c_) if isL else max(c_)) if c_ else np.nan
            elif tpm == TP_MID: tgt = (rH[b] + rL[b]) / 2
            elif tpm in (TP_OPP, TP_EXT): tgt = rH[b] if isL else rL[b]
            tp = round((trig + P["tpTicks"] * TICK if isL else trig - P["tpTicks"] * TICK) / TICK) * TICK if tpm == TP_TICKS else (tpRR if tpm == TP_RR else (round(tgt / TICK) * TICK if np.isfinite(tgt) else tpRR))
            tpOK = tp > trig if isL else tp < trig; roomOK = tpm != TP_EXT or (tpOK and abs(tp - trig) >= P["contMinRR"] * risk)
            blocked = P["version"] == "erweitert" and P["oneOrder"] and any(o.stage == 2 and o.id != s.id for o in S)
            if risk >= TICK and can_place and tpOK and roomOK and not blocked:
                rel = P["slMode"] == "FIX" and tpm in (TP_RR, TP_TICKS); tpTk = P["tpTicks"] if tpm == TP_TICKS else int(round(P["rr"] * P["slTicks"]))
                pend[s.id] = dict(d=s.dir, trig=trig, sl=sl, tp=tp, rel=rel, slTk=P["slTicks"], tpTk=tpTk,
                                  info=dict(typ="Rev" if s.typ == 0 else "Cont", fresh="Fresh" if s.fresh else "Unfresh", kind=s.kind))
                s.stage = 2; s.trig, s.sl, s.tp = trig, sl, tp
            elif s.stage == 2: pend.pop(s.id, None); s.stage = 1
        for s in S:
            isL, isRev = s.dir == 1, s.typ == 0
            if s.stage >= 1:
                expired = j - s.start > (P["revValid"] if isRev else P["contValid"])
                if isRev:
                    s.ext = max(s.ext, chh[j]) if s.t == 1 else min(s.ext, cl[j])
                    tooFar = P["maxPenTk"] > 0 and ((s.ext - s.lvl) if s.t == 1 else (s.lvl - s.ext)) > P["maxPenTk"] * TICK
                    if expired or tooFar or flat_now: pend.pop(s.id, None); s.reset()
                    else: place(s, s.lvl - P["revTrigTk"] * TICK if s.t == 1 else s.lvl + P["revTrigTk"] * TICK)
                else:
                    failed = cc[j] < s.lvl - htfTol if s.t == 1 else cc[j] > s.lvl + htfTol
                    if expired or failed or flat_now: pend.pop(s.id, None); s.reset()
                    else:
                        inZone = cl[j] <= s.lvl + htfTol if s.t == 1 else chh[j] >= s.lvl - htfTol
                        if not s.retest and (inZone or not P["needRetest"]): s.retest = True; s.ext = cl[j] if s.t == 1 else chh[j]
                        elif s.retest: s.ext = min(s.ext, cl[j]) if s.t == 1 else max(s.ext, chh[j])
                        if s.retest: place(s, chh[j] + P["contTrigTk"] * TICK if s.t == 1 else cl[j] - P["contTrigTk"] * TICK)
            if s.stage == 0 and np.isfinite(htfTol):
                on = (P["useRev"] and (P["revLong"] if isL else P["revShort"])) if isRev else (P["useCont"] and (P["contLong"] if isL else P["contShort"]) and (not P["contTrend"] or (trendUp if isL else trendDn)))
                if on:
                    side = s.dir if isRev else -s.dir; zreq = ((-1 if isL else 1) if P["revEdge"] else 9) if isRev else (0 if P["contMid"] else 9)
                    pen = (P["penTk"] if isRev else P["brkTk"]) * TICK; useCl = (not isRev) and P["brkClose"]; best = None
                    for l in lvls:
                        if l.side != side or not lvl_ok(l, s.typ) or not (zreq == 9 or zone(l.price, b) == zreq): continue
                        thru = (prev_close < l.price and (cc[j] if useCl else chh[j]) >= l.price + pen) if side == -1 else (prev_close > l.price and (cc[j] if useCl else cl[j]) <= l.price - pen)
                        if thru and (best is None or (l.price > best.price if side == -1 else l.price < best.price)): best = l
                    if best is not None:
                        s.stage, s.lvl, s.t, s.kind, s.fresh = 1, best.price, -side, best.kind, best.fresh; s.ext = chh[j] if s.t == 1 else cl[j]; s.retest = False; s.start = j
                        if isRev: place(s, s.lvl - P["revTrigTk"] * TICK if s.t == 1 else s.lvl + P["revTrigTk"] * TICK)
                        elif not P["needRetest"]: s.retest = True; place(s, chh[j] + P["contTrigTk"] * TICK if s.t == 1 else cl[j] - P["contTrigTk"] * TICK)
        if flat_now:
            pend = {}
            if pos is not None and handeln:                                                  # Glattstellung zum Kerzenschluss (Markt, 1 Tick Schlupf)
                x = cc[j] - pos["d"] * SLIP; trades.append(dict(pnl=(x - pos["fill"]) * pos["d"] - KOMM, art="Flat", **pos["info"])); pos = None
        if not handeln: pend = {}; pos = None
    return trades

BASIS = dict(version="basis", emaLen=50, rngLen=30, edgePct=25, tolMult=0.10, maxBreaks=2, maxLvls=60, farMult=25, useClassic=True, useOC=True,
             tradeFresh=True, tradeUnfresh=True, maxTouch=2, tradeClassic=True, tradeOC=True, useRev=True, revEdge=True, revLong=True, revShort=True, penTk=2, maxPenTk=0,
             revTrigTk=1, revValid=12, revTp=TP_RR, useCont=True, contMid=True, contLong=True, contShort=True, contTrend=True, brkClose=True, brkTk=2, needRetest=True,
             contTrigTk=1, contValid=12, contTp=TP_EXT, contMinRR=1.0, slMode="FIX", slTicks=100, slBufTk=5, minSlTk=20, rr=2.0, tpTicks=200, lvlMinRR=1.0,
             useFlat=True, flatH=16, flatM=50, oneOrder=True)
ALLE = {(t, f, k): True for t in (0, 1) for f in (True, False) for k in ("A", "V", "OC")}
KONFIG = {"K1 Basis-Standard (SL 100 Ticks, Rev 2R, Cont Range-Extrem)": dict(BASIS),
          "K2 Nutzer: SL 3 Ticks, TP 200 Ticks": dict(BASIS, slTicks=3, tpTicks=200, revTp=TP_TICKS, contTp=TP_TICKS),
          "K3 Erweitert-Standard (SL hinter Extrem, min 20 Ticks)": dict(BASIS, version="erweitert", slMode="EXT", slTicks=40, matrix=ALLE),
          "K4 Erweitert: nur Cont Fresh A, CRV 1:2": dict(BASIS, version="erweitert", slMode="EXT", slTicks=40, contTp=TP_RR, rr=2.0,
                                                          matrix={**{k: False for k in ALLE}, (1, True, "A"): True})}

if __name__ == "__main__":
    t0 = time.time(); D = I.lade_daten("daten/mnq_1m_db.parquet"); R = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "inst", "c", "c_adj"])
    D["T"] = R.t.to_numpy(np.int64); D["INST"] = R.inst.to_numpy(np.int64); D["ADJ"] = (R.c_adj - R.c).to_numpy(); zeilen = []
    tfs = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["5", "1"])]
    for tf in tfs:
        for nm, P in KONFIG.items():
            Tr = lauf(D, P, tf=tf); x = np.array([t["pnl"] for t in Tr]) if Tr else np.array([])
            z = {"Chart": f"{tf}m", "Konfiguration": nm, "N": len(x), "Treffer %": round(100 * (x > 0).mean(), 1) if len(x) else np.nan, "PF": round(pf(x), 2) if len(x) else np.nan,
                 "Pkt/Trade": round(x.mean(), 2) if len(x) else np.nan, "$ je MNQ": round(x.sum() * 2) if len(x) else 0,
                 "SL/TP/Flat": "/".join(str(sum(t["art"] == a for t in Tr)) for a in ("SL", "TP", "Flat")),
                 "PF Rev": round(pf(np.array([t["pnl"] for t in Tr if t["typ"] == "Rev"])), 2) if any(t["typ"] == "Rev" for t in Tr) else np.nan,
                 "PF Cont": round(pf(np.array([t["pnl"] for t in Tr if t["typ"] == "Cont"])), 2) if any(t["typ"] == "Cont" for t in Tr) else np.nan}
            zeilen.append(z); print(z, f"({time.time() - t0:.0f}s)", flush=True)
            pd.DataFrame(Tr).to_csv(f"nacht/r586_trades_{tf}m_{nm.split()[0]}.csv", index=False)
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r586_msnr_rand_mitte.csv", index=False); pd.set_option("display.width", 250); print(Z.to_string(index=False))
