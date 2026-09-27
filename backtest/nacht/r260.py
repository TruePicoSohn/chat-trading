# Runde 260: Volumenprofil + Vortages-Level (Runde 250) fuer MARKT (Umgebung): MES/ES, MGC, MCL, BTC. Feste Punkte (Level +-10, 30, Magnet 5) skaliert,
# Profil-Stufe skaliert, Markt-RTH (MGC 08:20-13:30, MCL 09:00-14:30), Kosten 2,48 $ + 1 Tick je Seite.
# Basis Runde 250: VOLUMENPROFIL KOMPLETT (MNQ 1m 10/2021-09/2026). Genaues Profil wie r225 (Volumen ueber Hoch-Tief jeder 1m-Kerze verteilt, 1-Punkt-Stufen, 70 % Wertbereich).
# + Vortages-Hoch/-Tief (RTH und Globex) als Level-Sets mit denselben Setups ("80 %" = Eroeffnung ausserhalb der Vortagesspanne, Rueckkehr hinein).
# Profile: "RTH" = letzte RTH-Sitzung (09:30-16:00), "Globex" = ganze Vorsitzung (18:00-17:00), "Woche" = RTH der Vorwoche (zusammengesetzt).
# Setups (je Sitzung und Seite das erste Ereignis im Fenster):
#   1 VA-Abpraller (Docht durch VAL/VAH, Schluss zurueck im Wertbereich, Vorkerze innen)     -> Richtung Wertbereich
#   2 POC-Abpraller (Docht durch POC, Schluss auf der Ausgangsseite)                          -> weg vom POC
#   3 VA-Ausbruch (erster Schluss jenseits VAH/VAL)                                          -> mit
#   4 Sweep zurueck (unter VAL gehandelt, innerhalb 6 Kerzen Schluss wieder ueber VAL)          -> Richtung Wertbereich
#   5 Ausbruch + Ruecktest (nach Schluss jenseits: Beruehrung des Levels, Schluss wieder jenseits, <= 12 Kerzen) -> mit
#   6/7 80-%-Regel (Eroeffnung 09:30 ausserhalb des Wertbereichs, dann 1 bzw. 2 Schluesse in Folge innen) -> zur anderen Seite
#   8 Nackter POC als Magnet (09:30: naechster unberuehrter RTH-POC der letzten 20 Tage, Abstand <= 0,5 / 1 / 2 Tages-ATR) -> hin
# Stops: Struktur (+2 Ticks) / Level +-10 Pkt / fest 30 Pkt (Magnet: 0,5x / 1x Abstand / 30).  Ziele: T0/T1 = Profil-Level (s. unten), 1,5R, 3R, keins (16:00).
#   Abpraller/Sweep/80 %: T0 = POC, T1 = gegenueberliegende VA-Kante.  POC-Abpraller: T0 = VA-Kante, T1 = Vortag-Hoch/-Tief.
#   Ausbruch/Ruecktest: T0 = naechster nackter POC in Richtung, T1 = Vortag-Hoch/-Tief.  Magnet: T0 = nackter POC.
# Filter Eroeffnungsposition (09:30 vs. Wertbereich): egal / innen / aussen.  Einstieg: sofort (naechste Minute) / Limit am Level (30 Min gueltig).
# Fenster: RTH 09:31-15:30, NY-Vormittag 09:31-12:00, London 03:00-09:30 (nur Globex/Woche) - Ausstieg spaetestens 16:00.
# Kosten 2,48 $ + 1 Tick je Seite. Kontrollen: "gegen" (Richtung, Stop und Ziel am Signalkurs gespiegelt), "Muenze" (zufaellig gespiegelt).
# Lernen 2021-10..2023 | Pruefen 2024-25 | Test 2026 (2026 durch fruehere Runden nicht mehr unberuehrt).
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
from numba import prange
from r225_vp import profil
t0 = time.time()
import os
MARKT = os.environ.get("MARKT", "ES"); TICK_, PV_ = markt.SPEC[MARKT]
RTH0, RTH1 = {"MGC": (860, 1170), "MCL": (900, 1230)}.get(MARKT, (930, 1320)); RM = (RTH0 + RTH1) // 2
SK = {"ES": 0.208, "MGC": 0.084, "MCL": 0.007, "BTC": 5.685, "MNQ": 1.0}[MARKT]; STUFE = max(round(SK / TICK_), 1) * TICK_
d = markt.lade(MARKT); T = d.t.to_numpy(np.int64); O, H, L, C, V = (d[x].to_numpy(np.float64) for x in "ohlcv")
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); nymin = (ny.hour * 60 + ny.minute).to_numpy()
MP = ((nymin - 1080) % 1440).astype(np.int64)
SDd = pd.to_datetime(T + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).to_numpy().astype("datetime64[D]")
uniq, SES = np.unique(SDd, return_inverse=True); SES = SES.astype(np.int64); NS = len(uniq)
jahr = pd.DatetimeIndex(uniq).year.to_numpy(); PERs = np.where(jahr <= 2023, 0, np.where(jahr <= 2025, 1, 2)); PER = PERs[SES].astype(np.int64)
TICK = TICK_; KOST = (2 * 2.48 + 2 * TICK_ * PV_) / PV_
st = np.flatnonzero(np.r_[True, SES[1:] != SES[:-1]]); en = np.r_[st[1:], len(SES)]
rth = (MP >= RTH0) & (MP < RTH1)
PR = {k: np.full((NS, 3), np.nan) for k in ("RTH", "Globex")}; RH = np.full(NS, np.nan); RL = np.full(NS, np.nan); FH = np.full(NS, np.nan); FL = np.full(NS, np.nan)
for s, (a, b) in enumerate(zip(st, en)):
    m = rth[a:b]; FH[s] = H[a:b].max(); FL[s] = L[a:b].min()
    if m.sum() >= 100: PR["RTH"][s] = profil(H[a:b][m], L[a:b][m], V[a:b][m], STUFE); RH[s] = H[a:b][m].max(); RL[s] = L[a:b][m].min()
    if b - a >= 300: PR["Globex"][s] = profil(H[a:b], L[a:b], V[a:b], STUFE)
wk = pd.DatetimeIndex(uniq).to_period("W").astype(str).to_numpy(); PRW = {}
for w in np.unique(wk):
    ss = np.flatnonzero(wk == w); idx = np.concatenate([np.arange(st[s], en[s])[rth[st[s]:en[s]]] for s in ss])
    if len(idx) >= 300: PRW[w] = profil(H[idx], L[idx], V[idx], STUFE)
wl = sorted(PRW)
# Levels je Sitzung s (nur Vergangenheit): RTH = letzte Sitzung < s mit RTH-Profil, Globex = s-1, Woche = Vorwoche
LEV = {k: np.full((NS, 3), np.nan) for k in ("RTH", "Globex", "Woche")}; VH = np.full(NS, np.nan); VLo = np.full(NS, np.nan); last = -1
for s in range(NS):
    if last >= 0: LEV["RTH"][s] = PR["RTH"][last]; VH[s] = RH[last]; VLo[s] = RL[last]
    if not np.isnan(PR["RTH"][s, 0]): last = s
    if s > 0: LEV["Globex"][s] = PR["Globex"][s - 1]
    i = np.searchsorted(wl, wk[s]) - 1
    if i >= 0: LEV["Woche"][s] = PRW[wl[i]]
# Nackte RTH-POCs (letzte 20 Sitzungen, nicht beruehrt von spaeteren Sitzungen bis vor 09:30 der Sitzung s)
I930 = np.full(NS, -1); PRE_H = np.full(NS, np.nan); PRE_L = np.full(NS, np.nan)
for s, (a, b) in enumerate(zip(st, en)):
    w = np.flatnonzero(MP[a:b] == RTH0)
    if len(w): I930[s] = a + w[0]; PRE_H[s] = H[a:a + w[0]].max() if w[0] > 0 else np.nan; PRE_L[s] = L[a:a + w[0]].min() if w[0] > 0 else np.nan
NAB = np.full(NS, np.nan); NBE = np.full(NS, np.nan)
for s in range(NS):
    if I930[s] < 0: continue
    op = O[I930[s]]; ob, un = [], []
    for i in range(max(0, s - 20), s):
        p = PR["RTH"][i, 0]
        if np.isnan(p): continue
        hit = any(FL[k] <= p <= FH[k] for k in range(i + 1, s)) or (not np.isnan(PRE_H[s]) and PRE_L[s] <= p <= PRE_H[s])
        if not hit: (ob if p > op else un).append(p)
    NAB[s] = min(ob) if ob else np.nan; NBE[s] = max(un) if un else np.nan
atrd = pd.Series(RH - RL).rolling(14, min_periods=5).mean().shift(1).to_numpy()
OPEN = np.where(I930 >= 0, O[np.maximum(I930, 0)], np.nan)
# Vortages-Hoch/-Tief als eigene Level-Sets (Spalten wie Profil: [POC, oben, unten]); Ziel T0 = Vortags-POC, T1 = gegenueberliegende Seite
LEV["Vortag H/L RTH"] = np.column_stack([LEV["RTH"][:, 0], VH, VLo])
GH = np.r_[np.nan, FH[:-1]]; GL = np.r_[np.nan, FL[:-1]]; LEV["Vortag H/L Globex"] = np.column_stack([LEV["Globex"][:, 0], GH, GL])
print(f"Profile fertig {time.time() - t0:.0f}s ({NS} Sitzungen, {len(PRW)} Wochen)", flush=True)

@numba.njit
def gen(o, h, l, c, ses, mpe, VAH, VAL, POC, opp, w0, w1, setup, tick_):
    n = len(c); J = []; D = []; LV = []; SX = []
    cur = -1; doneL = False; doneS = False; brL = -1; brS = -1; exL = 1e18; exS = -1e18; akzL = -1; akzS = -1; inn = 0; hi = -1e18; lo = 1e18
    for j in range(1, n):
        if ses[j] != cur:
            cur = ses[j]; doneL = False; doneS = False; brL = -1; brS = -1; exL = 1e18; exS = -1e18; akzL = -1; akzS = -1; inn = 0; hi = -1e18; lo = 1e18
        if mpe[j] < w0 or mpe[j] > w1 or np.isnan(VAH[j]): continue
        hi = max(hi, h[j]); lo = min(lo, l[j]); va_h = VAH[j]; va_l = VAL[j]; pc = POC[j]
        if setup == 1:
            if not doneL and l[j] <= va_l and c[j] > va_l and c[j - 1] >= va_l: J.append(j); D.append(1); LV.append(va_l); SX.append(l[j]); doneL = True
            if not doneS and h[j] >= va_h and c[j] < va_h and c[j - 1] <= va_h: J.append(j); D.append(-1); LV.append(va_h); SX.append(h[j]); doneS = True
        elif setup == 2:
            if not doneL and l[j] <= pc and c[j] > pc and c[j - 1] > pc: J.append(j); D.append(1); LV.append(pc); SX.append(l[j]); doneL = True
            if not doneS and h[j] >= pc and c[j] < pc and c[j - 1] < pc: J.append(j); D.append(-1); LV.append(pc); SX.append(h[j]); doneS = True
        elif setup == 3:
            if not doneL and c[j] > va_h and c[j - 1] <= va_h: J.append(j); D.append(1); LV.append(va_h); SX.append(l[j]); doneL = True
            if not doneS and c[j] < va_l and c[j - 1] >= va_l: J.append(j); D.append(-1); LV.append(va_l); SX.append(h[j]); doneS = True
        elif setup == 4:
            if brL < 0 and l[j] < va_l - tick_: brL = j
            if brL >= 0: exL = min(exL, l[j])
            if not doneL and brL >= 0 and j - brL <= 6 and c[j] > va_l: J.append(j); D.append(1); LV.append(va_l); SX.append(exL); doneL = True
            if brS < 0 and h[j] > va_h + tick_: brS = j
            if brS >= 0: exS = max(exS, h[j])
            if not doneS and brS >= 0 and j - brS <= 6 and c[j] < va_h: J.append(j); D.append(-1); LV.append(va_h); SX.append(exS); doneS = True
        elif setup == 5:
            if akzL < 0 and c[j] > va_h: akzL = j
            elif not doneL and akzL >= 0 and j - akzL <= 12 and l[j] <= va_h and c[j] > va_h: J.append(j); D.append(1); LV.append(va_h); SX.append(l[j]); doneL = True
            if akzS < 0 and c[j] < va_l: akzS = j
            elif not doneS and akzS >= 0 and j - akzS <= 12 and h[j] >= va_l and c[j] < va_l: J.append(j); D.append(-1); LV.append(va_l); SX.append(h[j]); doneS = True
        else:                                                   # 6/7: 80-%-Regel mit 1 bzw. 2 Schluessen innen
            need = setup - 5
            if doneL or doneS or opp[j] == 0 or opp[j] == 9: continue
            inn = inn + 1 if (c[j] < va_h and c[j] > va_l) else 0
            if inn >= need:
                if opp[j] == 1: J.append(j); D.append(-1); LV.append(va_h); SX.append(hi); doneS = True
                else: J.append(j); D.append(1); LV.append(va_l); SX.append(lo); doneL = True
    return np.array(J, dtype=np.int64), np.array(D, dtype=np.int64), np.array(LV), np.array(SX)

@numba.njit(parallel=True)
def sim(e, dd, SP, TP, lvl, per_s, O, H, L, C, MP, SES, exitmp, kost, tick):
    ns, nstp = SP.shape; ntp = TP.shape[1]; nk = nstp * ntp * 2; out = np.zeros((nk, 3, 3)); brut = np.zeros((nk, 2)); N = len(C)
    for q in prange(nk):
        si = q // (ntp * 2); ti = (q // 2) % ntp; em = q % 2; frei = 0
        for z in range(ns):
            i0 = e[z]; d_ = dd[z]; sp = SP[z, si]; tp = TP[z, ti]
            if i0 < frei or np.isnan(sp) or (ti < ntp - 1 and np.isnan(tp)): continue
            s0 = SES[i0]; f = -1; px = 0.0
            if em == 0: f = i0; px = O[i0]
            else:
                k = i0
                while k < N and k < i0 + 30 and SES[k] == s0 and MP[k] < exitmp:
                    if (d_ > 0 and L[k] <= lvl[z]) or (d_ < 0 and H[k] >= lvl[z]): f = k; px = min(lvl[z], O[k]) if d_ > 0 else max(lvl[z], O[k]); break
                    k += 1
            if f < 0 or d_ * (px - sp) < 2 * tick: continue
            if ti < ntp - 1 and d_ * (tp - px) < 2 * tick: continue
            k = f; aus = np.nan
            while True:
                if (d_ > 0 and L[k] <= sp) or (d_ < 0 and H[k] >= sp): aus = sp if k == f else (min(sp, O[k]) if d_ > 0 else max(sp, O[k])); break
                if ti < ntp - 1 and (em == 0 or k > f) and ((d_ > 0 and H[k] >= tp) or (d_ < 0 and L[k] <= tp)): aus = tp; break
                if k + 1 >= N or SES[k + 1] != s0 or MP[k + 1] >= exitmp: aus = C[k]; break
                k += 1
            g = d_ * (aus - px); r = g - kost; p = per_s[z]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            if g > 0: brut[q, 0] += g
            else: brut[q, 1] -= g
            frei = k + 1
    return out, brut

SNAME = {1: "VA-Abpraller", 2: "POC-Abpraller", 3: "VA-Ausbruch", 4: "Sweep zurueck", 5: "Ausbruch+Ruecktest", 6: "80%-Regel 1 Schluss", 7: "80%-Regel 2 Schluesse"}
STN = ["Struktur", "Level+-10", "fest 30"]; TPN = ["T0 Profil", "T1 Profil", "1,5R", "3R", "keins 16:00"]
FEN = {"RTH": (RTH0 + 1, RTH1 - 30), "RTH 1. Haelfte": (RTH0 + 1, RM), "London": (540, RTH0)}
def matrizen(dsig, ref, lvl, sx, s_idx, setup):
    d = dsig.astype(float); SP = np.column_stack([sx - d * 2 * TICK, lvl - d * 10 * SK, ref - d * 30 * SK])
    SP[d[:, None] * (ref[:, None] - SP) < 4 * TICK] = np.nan
    if setup in (1, 4, 6, 7): t0_, t1_ = LEVc[s_idx, 0], np.where(d > 0, LEVc[s_idx, 1], LEVc[s_idx, 2])
    elif setup == 2: t0_, t1_ = np.where(d > 0, LEVc[s_idx, 1], LEVc[s_idx, 2]), np.where(d > 0, VH[s_idx], VLo[s_idx])
    else: t0_, t1_ = np.where(d > 0, NAB[s_idx], NBE[s_idx]), np.where(d > 0, VH[s_idx], VLo[s_idx])
    Rd = np.abs(ref - SP[:, 0]); TP = np.column_stack([t0_, t1_, ref + d * 1.5 * Rd, ref + d * 3 * Rd, np.full(len(d), np.nan)])
    TP[:, :2][d[:, None] * (TP[:, :2] - ref[:, None]) < 4 * TICK] = np.nan
    return SP, TP
def spiegeln(dsig, SP, TP, lvl, ref, maske):
    m = maske.astype(bool); d2 = np.where(m, -dsig, dsig); SP2 = SP.copy(); TP2 = TP.copy(); l2 = lvl.copy()
    SP2[m] = 2 * ref[m, None] - SP[m]; TP2[m] = 2 * ref[m, None] - TP[m]; l2[m] = 2 * ref[m] - lvl[m]; return d2, SP2, TP2, l2

rows = []; rng = np.random.default_rng(5)
def lauf(tag, e, dsig, SP, TP, lvl, ref, per_s):
    for modus in ("Regel", "gegen", "Muenze"):
        mk = np.zeros(len(dsig)) if modus == "Regel" else (np.ones(len(dsig)) if modus == "gegen" else rng.random(len(dsig)) < 0.5)
        d2, SP2, TP2, l2 = spiegeln(dsig, SP, TP, lvl, ref, mk)
        out, brut = sim(e, d2, SP2, TP2, l2, per_s, O, H, L, C, MP, SES, RTH1, KOST, TICK)
        for q in range(out.shape[0]):
            si = q // (5 * 2); ti = (q // 2) % 5; em = q % 2; a = out[q]
            z = dict(tag, Stop=STN[si] if tag["Setup"] != "Nackter-POC-Magnet" else ["0,5x Abstand", "1x Abstand", "fest 30"][si], Ziel=TPN[ti], Einstieg=["sofort", "Limit am Level"][em], Modus=modus)
            for p, lab in enumerate("LPT"): z[f"N_{lab}"] = int(a[p, 2]); z[f"PF_{lab}"] = a[p, 0] / max(a[p, 1], 1e-9)
            z["N"] = int(a[:, 2].sum()); z["PF"] = a[:, 0].sum() / max(a[:, 1].sum(), 1e-9); z["Summe$"] = (a[:, 0].sum() - a[:, 1].sum()) * PV_; z["PF_brutto"] = brut[q, 0] / max(brut[q, 1], 1e-9)
            rows.append(z)
for tf in (1, 5, 15, 30):
    k = T // (tf * 60); B = pd.DataFrame({"k": k, "o": O, "h": H, "l": L, "c": C, "i": np.arange(len(T))}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
    il = B.il.to_numpy(); e = np.minimum(il + 1, len(T) - 1); ok = (SES[e] == SES[il]) & (T[e] - T[il] <= 120)
    o, h, l, c = (B[x].to_numpy() for x in "ohlc"); ses = SES[il]; mpe = MP[il] + 1
    for lv in ("RTH", "Globex", "Woche", "Vortag H/L RTH", "Vortag H/L Globex"):
        LEVc = LEV[lv]; VAHb, VALb, POCb = LEVc[ses, 1], LEVc[ses, 2], LEVc[ses, 0]
        opp = np.where(np.isnan(OPEN[ses]) | (mpe <= RTH0), 9, np.where(OPEN[ses] > VAHb, 1, np.where(OPEN[ses] < VALb, -1, 0)))
        for fen, (w0, w1) in FEN.items():
            if fen == "London" and lv in ("RTH", "Vortag H/L RTH"): continue
            for setup in SNAME:
                if fen == "London" and setup >= 6: continue
                if setup == 2 and "H/L" in lv: continue                 # POC-Abpraller nur fuer echte Profile
                Jall, Dd, LV, SX = gen(o, h, l, c, ses, mpe, VAHb, VALb, POCb, opp, w0, w1, setup, TICK)
                if len(Jall) < 30: continue
                keep = ok[Jall]; Jall, Dd, LV, SX = Jall[keep], Dd[keep], LV[keep], SX[keep]
                s_idx = ses[Jall]; ref = c[Jall]; SP, TP = matrizen(Dd, ref, LV, SX, s_idx, setup); ee = e[Jall]; per_s = PER[ee]
                filt = {"egal": np.ones(len(Jall), bool)} if fen == "London" else {"egal": np.ones(len(Jall), bool), "Open innen": opp[Jall] == 0, "Open aussen": np.isin(opp[Jall], (1, -1))}
                if setup >= 6: filt = {"Open aussen": np.ones(len(Jall), bool)}
                for fn, fm in filt.items():
                    if fm.sum() < 30: continue
                    lauf(dict(Setup=SNAME[setup], Profil=lv, TF=tf, Fenster=fen, Filter=fn), ee[fm], Dd[fm], SP[fm], TP[fm], LV[fm], ref[fm], per_s[fm])
    print(f"TF {tf}m fertig {time.time() - t0:.0f}s", flush=True)
# 8: Nackter POC als Magnet zur 09:30-Eroeffnung
for grenze, gname in ((0.5, "<=0,5 ATR"), (1.0, "<=1 ATR"), (2.0, "<=2 ATR")):
    E_, D_, SP_, TP_, R_, P_ = [], [], [], [], [], []
    for s in range(NS):
        if I930[s] < 0 or np.isnan(atrd[s]): continue
        op = OPEN[s]; da = NAB[s] - op if not np.isnan(NAB[s]) else np.inf; db = op - NBE[s] if not np.isnan(NBE[s]) else np.inf
        dist, dr, zi = (da, 1, NAB[s]) if da <= db else (db, -1, NBE[s])
        if not (5 * SK <= dist <= grenze * atrd[s]): continue
        E_.append(I930[s]); D_.append(dr); SP_.append([op - dr * 0.5 * dist, op - dr * dist, op - dr * 30 * SK]); TP_.append([zi, np.nan, op + dr * 1.5 * 0.5 * dist, op + dr * 3 * 0.5 * dist, np.nan]); R_.append(op); P_.append(PER[I930[s]])
    if len(E_) >= 30:
        E_ = np.array(E_, dtype=np.int64); D_ = np.array(D_, dtype=np.int64); ref = np.array(R_)
        lauf(dict(Setup="Nackter-POC-Magnet", Profil="RTH", TF=0, Fenster="09:30", Filter=gname), E_, D_, np.array(SP_), np.array(TP_), ref.copy(), ref, np.array(P_, dtype=np.int64))
R = pd.DataFrame(rows); R = R[R.N > 0]
R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1) & (R.N_L >= 15) & (R.N_P >= 15) & (R.N_T >= 10)
R["robust"] = R.besteht & (R.PF_L > 1.1) & (R.PF_P > 1.1)
R.to_csv(f"nacht/r260_{MARKT}_varianten.csv.gz", index=False, float_format="%.3f")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(f"\n{(R.Modus == 'Regel').sum()} Varianten je Modus (mit Trades). Bestanden = PF > 1 in Lernen, Pruefen, Test (>= 15/15/10 Trades); robust = zusaetzlich L und P > 1,1.")
print("\n=== GESAMT"); print(R.groupby("Modus").agg(Median_PF=("PF", "median"), Median_PF_brutto=("PF_brutto", "median"), besteht=("besteht", "mean"), robust=("robust", "sum")).round(3).to_string())
for dim in ("Setup", "Profil", "TF", "Fenster", "Filter", "Stop", "Ziel", "Einstieg"):
    x = R.pivot_table(index=dim, columns="Modus", values="besteht", aggfunc="mean").round(3); x["Median_PF_Regel"] = R[R.Modus == "Regel"].groupby(dim).PF.median().round(2)
    x["Vorsprung"] = (x["Regel"] - x[["gegen", "Muenze"]].max(axis=1)).round(3); print(f"\n=== nach {dim} (Anteil bestanden)"); print(x.sort_values("Vorsprung", ascending=False).to_string())
F = R.pivot_table(index=["Setup", "Ziel"], columns="Modus", values="besteht", aggfunc="mean"); F["Vorsprung"] = F["Regel"] - F[["gegen", "Muenze"]].max(axis=1)
print("\n=== Setup x Ziel (Profil-Ziele vs. R-Ziele)"); print(F.sort_values("Vorsprung", ascending=False).round(3).to_string())
B_ = R[(R.Modus == "Regel") & R.robust].sort_values("PF", ascending=False)
print(f"\n=== Robuste Kandidaten: {len(B_)}"); print(B_.head(30)[["Setup", "Profil", "TF", "Fenster", "Filter", "Stop", "Ziel", "Einstieg", "N", "PF_L", "PF_P", "PF_T", "N_T", "Summe$", "PF_brutto"]].round(2).to_string(index=False))
print(f"\nLaufzeit {time.time() - t0:.0f}s")
