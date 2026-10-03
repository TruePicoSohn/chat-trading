# Runde 370: Renko-Limit-Ruecksetzer (r367/r369) – Fehlerpruefung + neue Einstiege/Ausstiege + Indikator-Merkmale je Trade fuer Filter.
# FEHLER GEFUNDEN: Asien-Dateien (18-24 Uhr NY) kreuzen 0 Uhr UTC; an Rolltagen (2026-03-18, 06-16, 09-16) wechselt der Datensatz um 20:00 NY auf den neuen
#   Kontrakt -> Sprung 211-316 Pkt = falsche Renko-Bewegung. Korrektur: Sprung > 100 Pkt innerhalb einer Sitzung -> Ticks davor um den Sprung verschieben (rueckwaerts angepasst).
# Neu: Einstieg em 0 = 1 Tick unter Ruecksetzer-Stein (wie r369 L1) | em 2 = 3 Steine unter Hoch (wie r369 L3) | Retracement r (0,382/0,5/0,618) der letzten Bewegung (Swing-Tief -> Hoch).
#   Ziel: z Steine oder 0 = Test des letzten Hochs. Break-even nach be Steinen (0 = aus). Stop unter Swing-Tief, raus beim CHoCH. richt -1 = Kontrolle gegen den Trend.
# Merkmale beim Einstieg (fuer Filter, nur Vergangenheit): Delta im Ruecksetzer / 60 s / 5 min / seit Strukturbruch, Abstand VWAP, EMA20/EMA50 (1m, Vorminute),
#   Steine je 5 min (Tempo), Volumen-Schub 60 s, Minute in Sitzung, Trendalter (Steine), wievielter Ruecksetzer, Bewegungsgroesse, Renko-RSI(14), Effizienz(30).
# Kosten: Lucid 1 $ je Runde (0,5 Pkt); Limit-Einstieg/-Ziel ohne Schlupf (Fuellung 1 Tick durch), Stop/Markt 1 Tick Schlupf.
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
NF = 13   # Spalten je Trade aus der Maschine
@numba.njit
def maschine(px, ts, box_t, zz, em, rr, z_st, be_st, richt, ft, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I); out = np.empty((nb + 5, NF)); k = 0
    trend = 0; prev = 0; pos = 0; tr_e = 0; e = 0.0; stp = 0.0; tgt = 0.0; lim = np.nan; ld = 0; ref = 0.0; j = 0
    hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan; alter = 0; npb = 0; ia = 0; i_in = 0; f_alter = 0.0; f_npb = 0.0; f_bein = 0.0; f_rsi = 0.0; f_er = 0.0
    ring = np.zeros(30, np.int64); nring = 0
    f = ft * TK
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if be_st > 0 and (p - e) * pos >= be_st * box and (e + pos * TK - stp) * pos > 0: stp = e + pos * TK
            ex = np.nan; art = 0
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): ex = (min(p, stp) if pos == 1 else max(p, stp)) - pos * TK; art = 2
            elif (pos == 1 and p >= tgt + f) or (pos == -1 and p <= tgt - f): ex = tgt; art = 1
            elif ts[i] >= t_ende: ex = p - pos * TK; art = 4
            if art > 0:
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = art
                out[k, 8] = f_alter; out[k, 9] = f_npb; out[k, 10] = f_bein; out[k, 11] = f_rsi; out[k, 12] = f_er; k += 1; pos = 0
        elif not np.isnan(lim) and ts[i] < t_ende:
            if (ld == 1 and p <= lim - f) or (ld == -1 and p >= lim + f):
                tr_e = ld; pos = ld * richt; e = lim; i_in = i; lim = np.nan
                sw = (sl_ - TK) if ld == 1 else (sh + TK)
                dist = max((e - sw) * ld, 2 * TK)
                stp = e - pos * dist
                if z_st > 0: tgt = e + pos * z_st * box
                else: tgt = e + pos * max((ref - e) * ld, box)
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; hoch = max(hoch, p); tief = min(tief, p)
            ring[nring % 30] = d; nring += 1
            if p <= hoch - zz * box and hoch > -1e17 and (np.isnan(sh) or hoch != sh): sh = hoch; tief = p
            if p >= tief + zz * box and tief < 1e17 and (np.isnan(sl_) or tief != sl_): sl_ = tief; hoch = p
            alt = trend
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if trend != alt: alter = 0; npb = 0
            else: alter += 1
            if pos != 0 and trend != tr_e:
                ex = p - pos * TK
                out[k, 0] = (ex - e) * pos; out[k, 1] = i_in; out[k, 2] = i; out[k, 3] = ia; out[k, 4] = e; out[k, 5] = ex; out[k, 6] = pos; out[k, 7] = 3
                out[k, 8] = f_alter; out[k, 9] = f_npb; out[k, 10] = f_bein; out[k, 11] = f_rsi; out[k, 12] = f_er; k += 1; pos = 0
            if pos == 0:
                if d == trend or trend == 0: lim = np.nan
                elif d == -trend and prev == trend:
                    npb += 1
                    if trend == 1 and np.isnan(sl_): lim = np.nan
                    elif trend == -1 and np.isnan(sh): lim = np.nan
                    else:
                        ref = hoch if trend == 1 else tief
                        lo_leg = sl_ if trend == 1 else sh
                        if em == 0: lim = p - trend * TK
                        elif em == 2: lim = ref - trend * rr * box
                        else: lim = ref - trend * rr * abs(ref - lo_leg)
                        if (trend == 1 and lim >= p) or (trend == -1 and lim <= p): lim = p - trend * TK
                        lim = np.round(lim / TK) * TK; ld = trend; ia = i
                        m = min(nring, 14); up = 0
                        for q in range(m): up += ring[(nring - 1 - q) % 30] == 1
                        m30 = min(nring, 30); sm = 0
                        for q in range(m30): sm += ring[(nring - 1 - q) % 30]
                        f_alter = alter; f_npb = npb; f_bein = abs(ref - lo_leg) / box
                        f_rsi = (up / m * 100.0) if trend == 1 else ((m - up) / m * 100.0)
                        f_er = sm * trend / max(m30, 1)
            prev = d; j += 1
    return out[:k]
def rollkorrektur(px):
    d = np.diff(px)
    for k in np.where(np.abs(d) > 100)[0]: px[:k + 1] += d[k]
    return px
def tage(sn):
    ordner, m0, m1, ab = SITZ[sn]; vor = None
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        px = rollkorrektur(x.price.to_numpy(float).copy()); ts = x.t.to_numpy(np.int64); sz = x["size"].to_numpy(float); sg = np.where(x.side.to_numpy() == "B", sz, np.where(x.side.to_numpy() == "A", -sz, 0.0))
        sp = pd.Series(px).groupby(ts // 60000).agg(lambda s: s.max() - s.min()).median() / TK
        if vor is not None: yield tg, px, ts, sz, sg, ts0, ts1 - 60000, vor
        vor = sp
def box_von(b, vor): return int(b) if b[0] != "q" else max(4, int(round(float(b[1:]) * vor)))
MERK = ["d_rueck", "d_60s", "d_5min", "d_15min", "vwap", "ema20", "ema50", "tempo", "vol_schub", "minute", "alter", "nr_rueck", "bewegung", "rsi", "effizienz"]
def tagesdaten(px, ts, sz, sg, ts0):
    cd = np.cumsum(sg); cv = np.cumsum(sz); vw = np.cumsum(px * sz) / cv; mi = (ts - ts0) // 60000
    last = pd.Series(px).groupby(mi).last(); e20 = last.ewm(span=20, adjust=False).mean(); e50 = last.ewm(span=50, adjust=False).mean()
    return dict(cd=cd, cv=cv, vw=vw, mi=mi, e20=e20, e50=e50)
def merkmale(o, px, ts, T, box, I):
    if len(o) == 0: return np.empty((0, len(MERK)))
    cd, cv, vw, mi = T["cd"], T["cv"], T["vw"], T["mi"]
    i_in = o[:, 1].astype(int); ia = o[:, 3].astype(int); trd = np.sign(o[:, 6])
    i60 = np.searchsorted(ts, ts[i_in] - 60000); i300 = np.searchsorted(ts, ts[i_in] - 300000); i900 = np.searchsorted(ts, ts[i_in] - 900000)
    m = mi[i_in]; vm = T["e20"].reindex(m - 1).to_numpy(); vm50 = T["e50"].reindex(m - 1).to_numpy()
    tb = ts[I]; nb5 = np.searchsorted(tb, ts[i_in]) - np.searchsorted(tb, ts[i_in] - 300000)
    vol_schnitt = cv[i_in] / np.maximum((ts[i_in] - ts[0]) / 60000, 1)
    return np.column_stack([trd * (cd[i_in] - cd[ia]), trd * (cd[i_in] - cd[i60]), trd * (cd[i_in] - cd[i300]), trd * (cd[i_in] - cd[i900]),
                            trd * (px[i_in] - vw[i_in]) / box, trd * (px[i_in] - vm) / box, trd * (px[i_in] - vm50) / box, nb5, (cv[i_in] - cv[i60]) / vol_schnitt, m,
                            o[:, 8], o[:, 9], o[:, 10], o[:, 11], o[:, 12]])
BOX = ("20", "24", "28", "32", "q1", "q1.25")
CFG = list(itertools.product(BOX, (5, 6), ((0, 0.0), (2, 3.0), (1, 0.382), (1, 0.5), (1, 0.618)), (0, 2, 3, 4, 6), (0, 2)))
def sitzung(sn):
    reihen = []; liste = []
    for di, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        liste.append(tg); cache = {}; T = tagesdaten(px, ts, sz, sg, ts0)
        for ci, (b, zz, (em, rr), z, be) in enumerate(CFG):
            bx = box_von(b, vor); o = maschine(px, ts, bx, zz, em, rr, z, be, 1, 1, te)
            if bx not in cache: cache[bx] = steine(px, bx * TK, 2)[0]
            F = merkmale(o, px, ts, T, bx * TK, cache[bx])
            if len(o): reihen.append(np.column_stack([np.full(len(o), ci), np.full(len(o), di), o[:, [0, 7, 6]], ts[o[:, 1].astype(int)], F]).astype(np.float64))
    A = np.concatenate(reihen); os.makedirs("nacht/r370_daten", exist_ok=True)
    np.savez_compressed(f"nacht/r370_daten/{sn}.npz", A=A, tage=np.array(liste), cfg=np.array([str(c) for c in CFG]))
    print(sn, len(liste), "Tage", len(A), "Trades", flush=True)
if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(4) as pool: pool.map(sitzung, list(SITZ))
