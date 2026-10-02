# Runde 294: CHRIS CREAMER (Robbins World Cup Micro 07/2025) - "Umfeld -> Location -> Bestaetigung", MNQ, 5m, nur 09:30-11:00 NY.
# UMFELD: Wert-Struktur aus RTH-Volumenprofilen der Vortage: POC(d-1) > POC(d-2) [> POC(d-3)] = "value up" -> nur Long; fallend -> nur Short. (GEX: keine Optionsdaten -> nicht testbar.)
# LOCATION: Bein von Swing-Tief zu Swing-Hoch (laufendes Hoch seit Vortag 09:30, Tief davor). Discount = Fib 0,705-0,886 Retracement; Variante: Zone unter dem
#   Value-Area-Low des Vortags (Chris: Fib nicht in der Value Area). Unter 0,886 geschlossen -> Tag fuer Long ungueltig. Ohne Location = Kerze A ist tiefstes Tief der letzten 6 Kerzen.
# BESTAETIGUNG (5m): Kerze A taucht in die Zone, schliesst bullisch mit unterem Docht >= 40 % (Absorption); Kerze B zieht zurueck (Tief < Eroeffnung), Tief > Tief A
#   (Verkaeufer scheitern hoeher), schliesst bullisch -> Long naechste Minute. Stop unter Tief B (-2 Ticks). Variante "nur A": Einstieg nach A, Stop unter A.
#   Orderflow-Variante (nur Tick-Jahr 09/2025-09/2026): Delta A < 0 (Verkaeufer aggressiv, aber kein Erfolg) und Delta B > 0 (Dominanz kippt).
# Volumen: 5m-Volumen >= 20.000 (Chris) oder >= Median der letzten 20 Tage (relativ, da MNQ-Volumen gewachsen) | aus.
# Ziel 1,5R / 2R / Swing-Hoch des Beins (wenn >= 1R, sonst 2R). Ausstieg spaetestens 12:00 oder 16:00. Erstes Signal je Tag. Short gespiegelt.
# Kosten 2,48 $ + 1 Tick je Seite. Kontrollen gegen / Muenze. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
TICK, PV = 0.25, 2.0
d = markt.lade("MNQ").reset_index(drop=True); T = d.t.to_numpy(); O, H, L, C, V = (d[x].to_numpy(np.float64) for x in "ohlcv")
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
DT = ny.strftime("%Y-%m-%d").to_numpy(); TAG = d.tag.to_numpy().astype(np.int64); J = ny.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
DEL = pd.read_parquet("daten/mnq_1m_delta.parquet")[["t", "buy", "sell"]]; DEL = dict(zip(DEL.t, DEL.buy - DEL.sell))
# ---- RTH-Volumenprofil je Tag (5-Pkt-Stufen, Volumen der 1m-Kerze auf typischen Preis)
rth = (NM >= 570) & (NM < 960); prof = {}
for dt, idx in pd.Series(np.flatnonzero(rth)).groupby(DT[rth]):
    idx = idx.to_numpy(); tp = (H[idx] + L[idx] + C[idx]) / 3; b = np.floor(tp / 5).astype(np.int64); u, inv = np.unique(b, return_inverse=True); vv = np.bincount(inv, V[idx])
    p = int(np.argmax(vv)); lo = hi = p; tot = vv.sum(); s = vv[p]
    while s < 0.7 * tot:
        a1 = vv[lo - 1] if lo > 0 else -1; a2 = vv[hi + 1] if hi < len(vv) - 1 else -1
        if a1 >= a2: lo -= 1; s += a1
        else: hi += 1; s += a2
    prof[dt] = ((u[p] + 0.5) * 5, u[lo] * 5, (u[hi] + 1) * 5)          # POC, VAL, VAH
tage = sorted(prof)
# ---- 5m-Kerzen im Fenster, Signale je Variante
d5 = pd.DataFrame({"k": T // 300, "o": O, "h": H, "l": L, "c": C, "v": V, "i": np.arange(len(T))})
B5 = d5.groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), i0=("i", "first"), i1=("i", "last"))
B5["nm"] = NM[B5.i0.to_numpy()]; B5["dt"] = DT[B5.i0.to_numpy()]; d5["dl"] = pd.Series(T).map(DEL).to_numpy(); _g = d5.groupby("k").dl; B5["dl"] = np.where(_g.count().to_numpy() == _g.size().to_numpy(), _g.sum().to_numpy(), np.nan)
vfen = B5[(B5.nm >= 570) & (B5.nm < 660)].groupby("dt").v.median(); vref = vfen.shift(1).rolling(20, min_periods=10).median()
ri = np.flatnonzero(rth); _u, _f = np.unique(DT[ri], return_index=True); first_rth = dict(zip(_u, ri[_f]))
# Vorberechnung je Tag (unabhaengig von der Variante): 5m-Kerzen 09:30-11:00 und Bein-Werte bis zum Schluss jeder Kerze
B5w = B5[(B5.nm >= 570) & (B5.nm < 660)]; GR = {dt: g for dt, g in B5w.groupby("dt")}
TG = {}
for n in range(3, len(tage)):
    dt = tage[n]
    if dt not in GR or len(GR[dt]) < 10: continue
    g = GR[dt]; s0 = first_rth[tage[n - 1]]; arr = {c: g[c].to_numpy() for c in ("o", "h", "l", "c", "v", "dl", "i0", "i1")}
    sh = []; slo = []; sl2 = []; sh2 = []
    for ia in arr["i1"]:
        hh = H[s0:ia + 1]; ll = L[s0:ia + 1]; jh = int(np.argmax(hh)); jl = int(np.argmin(ll))
        sh.append(hh[jh]); slo.append(ll[:jh + 1].min()); sl2.append(ll[jl]); sh2.append(hh[:jl + 1].max())
    arr.update(SH=np.array(sh), SLo=np.array(slo), SL2=np.array(sl2), SH2=np.array(sh2)); TG[dt] = arr
print("Vorberechnung fertig", flush=True)
def signale(env, loc, conf, vol, of):
    S = []
    for n in range(3, len(tage)):
        dt, d1, d2, d3 = tage[n], tage[n - 1], tage[n - 2], tage[n - 3]
        if dt not in TG: continue
        up = prof[d1][0] > prof[d2][0] and (env != "POC 3T" or prof[d2][0] > prof[d3][0])
        dn = prof[d1][0] < prof[d2][0] and (env != "POC 3T" or prof[d2][0] < prof[d3][0])
        if env == "keine": up = dn = True
        g = TG[dt]; ok_l = ok_s = True; vr = vref.get(dt, np.nan); fertig = False
        for q in range(1, len(g["o"])):
            ao, ah, al, ac, av, adl = g["o"][q - 1], g["h"][q - 1], g["l"][q - 1], g["c"][q - 1], g["v"][q - 1], g["dl"][q - 1]
            bo, bh, bl, bc, bdl = g["o"][q], g["h"][q], g["l"][q], g["c"][q], g["dl"][q]; ia = int(g["i1"][q - 1])
            if vol == "20k" and av < 20000: continue
            if vol == "relativ" and not (av >= vr): continue
            for dr in (1, -1):
                if (dr == 1 and (not up or not ok_l)) or (dr == -1 and (not dn or not ok_s)): continue
                if dr == 1: z_o, z_u, ziel_sw = g["SH"][q - 1] - 0.705 * (g["SH"][q - 1] - g["SLo"][q - 1]), g["SH"][q - 1] - 0.886 * (g["SH"][q - 1] - g["SLo"][q - 1]), g["SH"][q - 1]
                else: z_u, z_o, ziel_sw = g["SL2"][q - 1] + 0.705 * (g["SH2"][q - 1] - g["SL2"][q - 1]), g["SL2"][q - 1] + 0.886 * (g["SH2"][q - 1] - g["SL2"][q - 1]), g["SL2"][q - 1]
                if loc != "keine":
                    if dr == 1 and ac < z_u: ok_l = False; continue
                    if dr == -1 and ac > z_o: ok_s = False; continue
                    if dr == 1 and al > z_o: continue
                    if dr == -1 and ah < z_u: continue
                    if loc == "Fib unter VA" and ((dr == 1 and z_o > prof[d1][1]) or (dr == -1 and z_u < prof[d1][2])): continue
                else:
                    lo6 = g["l"][max(0, q - 7):q - 1]; hi6 = g["h"][max(0, q - 7):q - 1]
                    if len(lo6) and ((dr == 1 and al > lo6.min()) or (dr == -1 and ah < hi6.max())): continue
                rg = max(ah - al, TICK)
                okA = (ac > ao and (min(ao, ac) - al) / rg >= 0.4) if dr == 1 else (ac < ao and (ah - max(ao, ac)) / rg >= 0.4)
                if not okA: continue
                if of and not (adl == adl and np.sign(adl) == -dr): continue
                if conf == "nur A":
                    S.append((ia + 1, dr, al - 2 * TICK if dr == 1 else ah + 2 * TICK, ziel_sw)); fertig = True; break
                okB = (bl < bo and bl > al and bc > bo) if dr == 1 else (bh > bo and bh < ah and bc < bo)
                if okB and of and not (bdl == bdl and np.sign(bdl) == dr): okB = False
                if okB: S.append((int(g["i1"][q]) + 1, dr, bl - 2 * TICK if dr == 1 else bh + 2 * TICK, ziel_sw)); fertig = True; break
            if fertig: break
    return S
@numba.njit
def sim(Si, Sd, Ss, Sz, zart, ende, flips, O, H, L, C, NM, TAG, PER, tick, pv):
    out = np.zeros((3, 3)); n = len(C)
    for z in range(len(Si)):
        i = Si[z]; d = Sd[z]
        if i >= n: continue
        px = O[i] + d * tick; risk = (px - Ss[z]) * d
        if risk < 4 * tick or risk > 150: continue
        if zart == 0: tp = px + d * 1.5 * risk
        elif zart == 1: tp = px + d * 2.0 * risk
        else: tp = Sz[z] if (Sz[z] - px) * d >= risk else px + d * 2.0 * risk
        dd = d * flips[z]; sp, zp = (Ss[z], tp) if flips[z] == 1 else (tp, Ss[z]); k = i
        while True:
            if (dd == 1 and L[k] <= sp) or (dd == -1 and H[k] >= sp): aus = (sp if k == i else (min(O[k], sp) if dd == 1 else max(O[k], sp))) - dd * tick; break
            if k > i and ((dd == 1 and H[k] >= zp + tick) or (dd == -1 and L[k] <= zp - tick)): aus = zp; break
            if k + 1 >= n or TAG[k + 1] != TAG[i] or NM[k + 1] >= ende: aus = C[k] - dd * tick; break
            k += 1
        r = dd * (aus - px) * pv - 2.48; p = PER[i]
        if r > 0: out[p, 0] += r
        else: out[p, 1] -= r
        out[p, 2] += 1
    return out
rows = []; rng = np.random.default_rng(7); TR = {}
for env, loc, conf, vol, of in itertools.product(("keine", "POC 2T", "POC 3T"), ("Fib unter VA", "Fib", "keine"), ("A+B", "nur A"), ("aus", "20k", "relativ"), (False, True)):
    S = signale(env, loc, conf, vol, of)
    if of: S = [s for s in S if DT[s[0]] >= "2025-09-01"]
    if len(S) < 15: continue
    Si = np.array([s[0] for s in S], np.int64); Sd = np.array([s[1] for s in S], np.int64); Ss = np.array([s[2] for s in S]); Sz = np.array([s[3] for s in S])
    for zart, ende in itertools.product((0, 1, 2), (720, 960)):
        for mod, fl in (("mit", np.ones(len(S), np.int64)), ("gegen", -np.ones(len(S), np.int64)), ("Muenze", rng.choice(np.array([-1, 1]), len(S)))):
            a = sim(Si, Sd, Ss, Sz, zart, ende, fl, O, H, L, C, NM, TAG, PER, TICK, PV)
            z = dict(Umfeld=env, Location=loc, Bestaetigung=conf, Volumen=vol, Orderflow=of, Ziel=["1.5R", "2R", "Swing"][zart], Ende=ende, Modus=mod, N=int(a[:, 2].sum()))
            for p_, lab in enumerate("LPT"): z[f"N_{lab}"] = int(a[p_, 2]); z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"${lab}"] = round(a[p_, 0] - a[p_, 1])
            z["Treffer"] = None; rows.append(z)
    if not of and env == "POC 2T" and loc == "Fib unter VA" and conf == "A+B" and vol == "20k": TR["Chris"] = S
    print(env, loc, conf, vol, of, len(S), flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r294_chris.csv", index=False); pd.to_pickle(TR, "nacht/r294_sig.pkl")
