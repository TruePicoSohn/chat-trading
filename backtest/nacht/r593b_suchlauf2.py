# r593b: Suchlauf Runde 2 (NUR Entwicklungsjahr). (a) In r593 fehlkalibrierte Regeln (0-31 Trades: feste Schwellen zu streng) mit Quantil-Schwellen neu;
# (b) neue Fluss-Familien. Ausfuehrung/Kosten/Huerden wie r593.
# Test-Zulassung (fuer r594, hier VOR dem Lauf festgelegt): strenge Huerde (N>=60, PF>=1,20, t>=2, beide Halbjahre >=1) ODER gelockerte Huerde
# (N>=60, PF>=1,25, t>=1,0, beide Halbjahre >=1,0). Gelockert, weil Tagesregeln in einem Jahr nur ~100 Trades haben (t~1,4 bei PF 1,5); Schutz gegen Zufall
# ist der unabhaengige Test (gesperrtes Tick-Jahr 2 + 16 Jahre Preis-Fassung, wo moeglich).
import sys, time, json, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g3 = {"__name__": "modul"}; exec(open("nacht/r593_suchlauf.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3)
ss, Sitzung = g3["ss"], g3["Sitzung"]
_init = Sitzung.__init__
def _init2(s, K, a, b, vor, atr):
    _init(s, K, a, b, vor, atr); s.na = K.na.values[a:b].astype(float); s.cs["na"] = np.r_[0.0, np.cumsum(s.na)]
Sitzung.__init__ = _init2

def checkpunkte(S, von, bis, schritt):
    for x in range(ss(*von), ss(*bis) + 1, schritt):
        j = S.i(x) - 1
        if 0 < j < len(S.t) and abs(S.ss[j] - x) <= 60: yield x, j

def R20r(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 0), (15, 0), 1800):
        j0 = S.i(x - 1800); mv = S.c[j] - S.c[j0]; fl = S.imb("nf", "v", j0 + 1, j + 1)
        if abs(mv) >= 0.1 * S.atr and np.isfinite(fl): out.append(dict(t_ein=S.tein(j), x=fl * np.sign(mv), d_basis=int(np.sign(mv)), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def R21r(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 30), (15, 0), 1800):
        j0 = S.i(x - 3600); mv = S.c[j] - S.c[j0]; fl = S.imb("nf", "v", j - 59, j + 1)
        if abs(mv) >= 0.25 * S.atr and np.isfinite(fl): out.append(dict(t_ein=S.tein(j), x=fl * np.sign(mv), d_basis=int(np.sign(mv)), sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def R23r(S, kk, kt):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 0), (15, 0), 300):
        j0 = S.i(x - 300); an = S.summe(kt, j0, j + 1) / max(S.summe("v", j0, j + 1), 1); mi = S.summe(kt, S.r0, j0) / max(S.summe("v", S.r0, j0), 1)
        net = S.imb(kk, kt, j0, j + 1)
        if mi > 0 and np.isfinite(net) and net != 0: out.append(dict(t_ein=S.tein(j), x=an / mi, d_basis=int(np.sign(net)), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def R14r(S, art):
    if not S.rth_ok: return []
    hi, lo = (S.vor if art == "vortag" else (S.on_h, S.on_l))
    if not (np.isfinite(hi) and np.isfinite(lo)): return []
    out = []; a, b = S.i(ss(9, 45)), S.i(ss(15, 30))
    for Lv, d in ((hi, -1), (lo, 1)):
        if (d == -1 and S.c[a - 1] > Lv) or (d == 1 and S.c[a - 1] < Lv): continue
        hit = np.flatnonzero((S.h[a:b] >= Lv - 0.5) if d == -1 else (S.l[a:b] <= Lv + 0.5))
        if len(hit) == 0: continue
        j = a + hit[0]; j2 = min(j + 12, len(S.t) - 1); tol = 0.02 * S.atr
        durch = (S.h[j:j2 + 1].max() > Lv + tol) if d == -1 else (S.l[j:j2 + 1].min() < Lv - tol)
        druck = S.imb("nf", "v", j, j2 + 1) * (-d)
        if durch or not np.isfinite(druck): continue
        sl = (Lv + 0.1 * S.atr - S.c[j2]) if d == -1 else (S.c[j2] - (Lv - 0.1 * S.atr))
        if sl > 0: out.append(dict(t_ein=S.tein(j2), x=druck, d_basis=d, sl=sl, tp=0, t_aus=S.tein(j2) + 3600))
    return out

def R35(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 0), (15, 30), 300):
        fl = S.imb("nf", "v", S.i(x - 300), j + 1)
        if np.isfinite(fl): out.append(dict(t_ein=S.tein(j), x=fl, sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 900))
    return out

def R36(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 30), (15, 0), 900):
        j0 = S.i(x - 1800); rng = S.h[j0:j + 1].max() - S.l[j0:j + 1].min(); fl = S.imb("nf", "v", j0, j + 1)
        if rng < 0.1 * S.atr and np.isfinite(fl): out.append(dict(t_ein=S.tein(j), x=fl, sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 3600))
    return out

def R37(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 0), (15, 30), 1800):
        fl = S.imb("e1n", "e1t", S.i(x - 1800), j + 1)
        if np.isfinite(fl): out.append(dict(t_ein=S.tein(j), x=fl, sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def R39(S):
    out = []
    if not S.rth_ok: return out
    for x, j in checkpunkte(S, (10, 0), (15, 30), 900):
        j0 = S.i(x - 900); g15 = S.summe("v", j0, j + 1) / max(S.summe("na", j0, j + 1), 1); gs = S.summe("v", S.r0, j0) / max(S.summe("na", S.r0, j0), 1)
        mv = S.c[j] - S.c[j0 - 1] if j0 > 0 else 0.0
        if gs > 0 and mv != 0: out.append(dict(t_ein=S.tein(j), x=g15 / gs, d_basis=int(np.sign(mv)), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def R41(S):
    """ETH (18:00-08:00): 1-Min-Bewegung >= 4 Streuungen (60 Min davor) bei Minuten-Volumen unter dem Median der 60 Min davor -> x = Bewegung (in Streuungen, Vorzeichen)."""
    out = []; m = (S.t // 60); st = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); en = np.r_[st[1:], len(m)] - 1
    mc = S.c[en]; mo = S.o[st]; mv = mc - mo; vol = np.add.reduceat(S.v, st); sse = S.ss[en]
    for q in range(60, len(st)):
        if sse[q] >= ss(8, 0): break
        sd = mv[q - 60:q].std()
        if sd > 0 and abs(mv[q]) >= 4 * sd and vol[q] <= np.median(vol[q - 60:q]):
            j = en[q]; out.append(dict(t_ein=S.tein(j), x=mv[q] / sd, sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 900))
    return out

NEU = {}
NEU["20r Fluss+Preis einig 30 Min (oberes Fuenftel) folgen"] = (R20r, "hi_folgen")
NEU["20r Fluss GEGEN Preis 30 Min (unteres Fuenftel) -> gegen"] = (R20r, "lo_gegen")
NEU["21r Nach grosser Stunde Druck dreht (unteres Fuenftel) -> gegen"] = (R21r, "lo_gegen")
NEU["23r Sweep-Anteil hoch (oberes Fuenftel) folgen"] = (lambda S: R23r(S, "swn", "swt"), "hi_folgen")
NEU["23r Sweep-Anteil hoch (oberes Fuenftel) gegen"] = (lambda S: R23r(S, "swn", "swt"), "hi_gegen")
NEU["22r Gross-Anteil hoch (oberes Fuenftel) folgen"] = (lambda S: R23r(S, "gn", "gt"), "hi_folgen")
NEU["22r Gross-Anteil hoch (oberes Fuenftel) gegen"] = (lambda S: R23r(S, "gn", "gt"), "hi_gegen")
for art in ("vortag", "overnight"):
    NEU[f"14r Abprall {art}-Level (alle)"] = ((lambda S, art=art: R14r(S, art)), "alle")
    NEU[f"14r Abprall {art}-Level (Druck oberes Fuenftel)"] = ((lambda S, art=art: R14r(S, art)), "hi_folgen")
NEU["35 5-Min-Druck folgen (15 Min)"] = (R35, "x+"); NEU["35 5-Min-Druck gegen (15 Min)"] = (R35, "x-")
NEU["36 Ruhige Akkumulation folgen"] = (R36, "x+"); NEU["36 Ruhige Akkumulation gegen"] = (R36, "x-")
NEU["37 Kleinanleger 30 Min gegen"] = (R37, "x-"); NEU["37 Kleinanleger 30 Min folgen"] = (R37, "x+")
NEU["39 Auftraege werden groesser -> Preisrichtung folgen"] = (R39, "hi_folgen"); NEU["39 Auftraege werden groesser -> gegen"] = (R39, "hi_gegen")
NEU["41 Nacht-Spitze bei wenig Volumen gegen"] = (R41, "x-"); NEU["41 Nacht-Spitze bei wenig Volumen folgen"] = (R41, "x+")

def ereignisse2(SS):
    roh = {nm: [] for nm in NEU}
    for S in SS:
        for nm, (fn, md) in NEU.items():
            for e in fn(S): e["ts"] = S.ts; roh[nm].append(e)
    return roh

def schwellen2(roh):
    return {nm: (float(np.nanquantile([e["x"] for e in ev], 0.2)), float(np.nanquantile([e["x"] for e in ev], 0.8))) for nm, ev in roh.items() if NEU[nm][1] != "alle" and len(ev) >= 20}

def richtung(roh, thr):
    """Modi: x+/x- (Vorzeichen von x, oberes/unteres Fuenftel), hi_/lo_ folgen/gegen (d_basis), alle (d_basis)."""
    aus = {}
    for nm, ev in roh.items():
        md = NEU[nm][1]; lo, hi = thr.get(nm, (np.nan, np.nan)); r = []
        for e in ev:
            if md == "alle": d = e["d_basis"]
            elif md in ("x+", "x-"):
                if e["x"] >= hi: d = 1
                elif e["x"] <= lo: d = -1
                else: continue
                d = d if md == "x+" else -d
            elif md.startswith("hi_"):
                if e["x"] < hi: continue
                d = e["d_basis"] if md.endswith("folgen") else -e["d_basis"]
            else:
                if e["x"] > lo: continue
                d = e["d_basis"] if md.endswith("folgen") else -e["d_basis"]
            r.append(dict(e, d=d))
        aus[nm] = r
    return aus

def zulassung(R):
    streng = (R.N >= 60) & (R.PF >= 1.20) & (R.t >= 2.0) & (R["PF H1"] >= 1.0) & (R["PF H2"] >= 1.0)
    locker = (R.N >= 60) & (R.PF >= 1.25) & (R.t >= 1.0) & (R["PF H1"] >= 1.0) & (R["PF H2"] >= 1.0)
    return streng | locker

if __name__ == "__main__":
    t0 = time.time(); K, E = g3["gb"]["laden"](); atr = g3["g5"]["tagesbalken"](g3["g5"]["laden"]("daten/mnq_1m_db.parquet")).atr14_v
    SS = g3["sitzungen"](K, atr); roh = ereignisse2(SS); thr = schwellen2(roh); ev = richtung(roh, thr)
    for nm in ev: g3["REGELN"][nm] = (None, "d")                                               # Ausfuehrung als feste Richtung
    erg = g3["ausfuehren"](K, ev, {}); R = g3["bewerten"](erg); R["Test-Zulassung"] = zulassung(R)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); print(R.to_string(index=False))
    R.to_csv("nacht/r593b_suchlauf2_entwicklung.csv", index=False); json.dump(thr, open("nacht/r593b_schwellen.json", "w"), indent=1)
    R1 = pd.read_csv("nacht/r593_suchlauf_entwicklung.csv"); R1["Test-Zulassung"] = zulassung(R1)
    Z = pd.concat([R1[R1["Test-Zulassung"]], R[R["Test-Zulassung"]]]); Z.to_csv("nacht/r593_zugelassen.csv", index=False)
    print(f"\nZUR PRUEFUNG ZUGELASSEN (r593 + r593b, {len(R1) + len(R)} Regeln): {len(Z)}"); print(Z.to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
