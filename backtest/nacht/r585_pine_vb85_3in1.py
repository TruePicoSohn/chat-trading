# r585: Test der Nutzer-Pine-Skripte "VB 85" (30m_mnq_1.9pf.pine) und "Quant 3in1" (GUT_V2_quant_intraday_3in1.pine, V1 ORB / V2 Gao / V3 Noise-Area).
# Nachbau so nah wie moeglich am Pine-Code (Uhrzeiten, Signale, Ein-/Ausstiege, Feiertage, Kosten wie in den Properties: 0,62 $/Seite + 1 Tick Schlupf auf Markt-/Stop-Fills).
# (a) TICKS: 625 echte MNQ-Tick-Tage (2024-11-25..2026-11-24): Signale aus den 1-Min-Kerzen (= Tick-Kerzen, 99,8 %), Ausfuehrung Tick fuer Tick.
# (b) 16 JAHRE Minuten (Robustheit, Nutzer hat OHLCV freigegeben): NQ 2010-18 (Kosten kursproportional), MNQ 2019-22, MNQ 2023-26; Ausstiege in der Minute
#     mit festem Pfad O -> naeheres Extrem -> anderes Extrem -> C (wie ict_lib.sim). Zusaetzlich "streng": 1,74 Pkt Kosten je Runde statt TV-Kosten.
import sys, os, glob, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
import ict_lib as I
from lesen import lies
SLIP = 0.25; KOMM = 0.62                     # TV: 1 Tick Schlupf je Markt-/Stop-Fill, 0,62 $ je Seite = 0,62 Pkt je Runde (MNQ 2 $/Pkt)
TICKS = {os.path.basename(f)[:10]: f for f in glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def laden(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["t", "c", "v", "inst", "c_adj"])
    D["T"] = R.t.to_numpy(np.int64); D["CROH"] = R.c.to_numpy(float); D["V"] = R.v.to_numpy(float); D["INST"] = R.inst.to_numpy(np.int64)
    D["ADJ"] = (R.c_adj - R.c).to_numpy(); D["TS"] = D["TAG"] + (D["MI"] >= 1080).astype(np.int64)
    return D

def tagesbalken(D):
    """CME-Handelstag (ab 18:00 NY) wie TradingView "D" bei Futures; ATR14 (RMA), SMA15(ATR), SMA50(Schluss) - alles vom VORTAG ([1])."""
    TS = D["TS"]; u, st = np.unique(TS, return_index=True); en = np.r_[st[1:], len(TS)] - 1
    h = np.maximum.reduceat(D["H"], st); l = np.minimum.reduceat(D["L"], st); c = D["C"][en]; pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean()
    return pd.DataFrame({"ts": u, "atr14_v": atr.shift(1).to_numpy(), "atrS15_v": atr.rolling(15).mean().shift(1).to_numpy(),
                         "sma50_v": pd.Series(c).rolling(50).mean().shift(1).to_numpy()}).set_index("ts")

def feiertag(datum):
    """Feiertags-Liste aus dem 3in1-Skript (skipHol) + extraSkip."""
    mo, dom, dow = datum.month, datum.day, datum.weekday(); occ = (dom - 1) // 7 + 1
    return ((mo == 1 and dow == 0 and occ == 3) or (mo == 2 and dow == 0 and occ == 3) or (mo == 5 and dow == 0 and dom > 24) or
            (mo == 6 and (dom == 19 or (dom == 18 and dow == 4) or (dom == 20 and dow == 0))) or (mo == 7 and (dom in (3, 4) or (dom == 5 and dow == 0))) or
            (mo == 9 and dow == 0 and occ == 1) or (mo == 11 and dow == 3 and occ == 4) or (mo == 11 and dow == 4 and 23 <= dom <= 29) or (mo == 12 and dom == 24) or
            datum.strftime("%Y-%m-%d") in ("2024-03-29", "2025-04-18", "2026-04-03"))

@numba.njit
def min_ausstieg(O, H, L, C, j, ende, d, sl, tp):
    """Ab Minute j (Einstieg zur Eroeffnung von j). Rueckgabe (Preis, Minute, Art 1=SL 2=TP 3=Zeit). Zeit = Eroeffnung der Minute 'ende'."""
    for k in range(j, ende):
        if k > j:
            if sl == sl and ((d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl)): return O[k], k, 1
            if tp == tp and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return tp, k, 2
        if O[k] - L[k] <= H[k] - O[k]: p1 = L[k]; p2 = H[k]
        else: p1 = H[k]; p2 = L[k]
        a = O[k]
        for b in (p1, p2, C[k]):
            if d == 1:
                if b < a and sl == sl and b <= sl: return sl, k, 1
                if b > a and tp == tp and b >= tp: return tp, k, 2
            else:
                if b > a and sl == sl and b >= sl: return sl, k, 1
                if b < a and tp == tp and b <= tp: return tp, k, 2
            a = b
    return O[ende], ende, 3

@numba.njit
def tick_ausstieg(t, p, k0, d, sl, tp, t_ende):
    """Ab Trade k0+1. Stop: erster Trade auf/hinter dem Stop (zu dessen Preis); Ziel: Limit, sobald ein Trade das Ziel erreicht (wie TV); Zeit: erster Trade ab t_ende."""
    for k in range(k0 + 1, len(t)):
        if t[k] >= t_ende: return p[k], k, 3
        if sl == sl and ((d == 1 and p[k] <= sl) or (d == -1 and p[k] >= sl)): return p[k], k, 1
        if tp == tp and ((d == 1 and p[k] >= tp) or (d == -1 and p[k] <= tp)): return tp, k, 2
    return np.nan, -1, 0

class Ausfuehrung:
    """modus 'min' (Minutenpfad) oder 'tick'. Einheitliche Schnittstelle fuer die Strategie-Schleifen. Preise der Strategie = angepasste Kurse."""
    def __init__(self, D, modus, f=1.0):
        self.D, self.modus, self.f = D, modus, f; self.cache = {}
    def handel(self, j, d, sl_abst=None, tp_abst=None, sl_abs=None, tp_abs=None, ende=None):
        """Einstieg Markt zur Eroeffnung von Minute j. SL/TP entweder als Abstand vom Fill (Ticks-Logik von strategy.exit loss/profit) oder absolut.
           Rueckgabe dict(pnl_tv, pnl_streng, aus_minute, art) oder None (z. B. keine Ticks)."""
        D = self.D; O = D["O"]
        if self.modus == "min":
            e_roh = O[j]; e = e_roh + d * SLIP * self.f
            sl = (e - d * sl_abst) if sl_abst is not None else (sl_abs if sl_abs is not None else np.nan)
            tp = (e + d * tp_abst) if tp_abst is not None else (tp_abs if tp_abs is not None else np.nan)
            px, k, art = min_ausstieg(O, D["H"], D["L"], D["C"], j, ende, d, sl, tp)
            x = px - d * SLIP * self.f if art != 2 else px
            return dict(pnl_tv=(x - e) * d - KOMM * self.f, pnl_streng=(px - e_roh) * d - 1.74 * self.f, aus_minute=k, art=art)
        dat = pd.Timestamp(int(D["T"][j]), unit="s").strftime("%Y-%m-%d"); fpf = TICKS.get(dat)
        if fpf is None: return None
        if dat not in self.cache:
            if len(self.cache) > 2: self.cache.clear()
            dd = lies(fpf); self.cache[dat] = (dd.t.to_numpy(np.int64), dd.price.to_numpy(np.float64), dd.inst.to_numpy(np.int64))
        t, p, inst = self.cache[dat]; k0 = np.searchsorted(t, int(D["T"][j]) * 10**9)
        if k0 >= len(t) or inst[k0] != D["INST"][j]: return None                      # anderer Kontrakt in den Ticks
        off = D["ADJ"][j]; e_roh = p[k0]; e = e_roh + d * SLIP
        sl = (e - d * sl_abst) if sl_abst is not None else ((sl_abs - off) if sl_abs is not None else np.nan)
        tp = (e + d * tp_abst) if tp_abst is not None else ((tp_abs - off) if tp_abs is not None else np.nan)
        t_ende = int(D["T"][min(ende, len(D["T"]) - 1)]) * 10**9
        px, k, art = tick_ausstieg(t, p, k0, d, sl, tp, t_ende)
        if art == 0: return None
        x = px - d * SLIP if art != 2 else px
        aus_min = int(np.searchsorted(D["T"], t[k] // 10**9, side="right") - 1)
        return dict(pnl_tv=(x - e) * d - KOMM, pnl_streng=(px - e_roh) * d - 1.74, aus_minute=aus_min, art=art)

def minute_ab(D, tag, mi_ziel, idx_tag):
    """erste Minute des NY-Tages mit MI >= mi_ziel (Index), sonst None."""
    m = idx_tag[D["MI"][idx_tag] >= mi_ziel]; return int(m[0]) if len(m) else None

def tage_index(D, j0=None, j1=None):
    TAG = D["TAG"]; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    return [(int(t), np.arange(a, b)) for t, a, b in zip(u, st, en)]

# ------------------------------------------------------------------ VB 85
def vb85(D, X, DB, jahre):
    """30m-Kerzen (Chicago = NY - 60 Min): Noise = Eroeffnung 00:00 CT + 0,7 x SMA15(ATR14)[1]; long wenn 30m-Schluss > Noise, > VWAP (ab 00:00 CT, hlc3 x Vol der 30m-Kerzen)
       und > SMA50 Tag [1]; Einstieg 10:00-14:30 CT (Kerzenende), max 3/Tag, nur flat; Ziel 0,04 x ATR, Stop 0,5 x ATR (Ticks ab Fill), Zeit-Exit Kerzenende 14:30 CT."""
    O, H, L, C, MI, V, J = D["O"], D["H"], D["L"], D["C"], D["MI"], D["V"], D["JAHR"]; erg = []
    for tag, ii in tage_index(D):
        if not (jahre[0] <= J[ii[0]] <= jahre[1]) or D["WT"][ii[0]] >= 5: continue
        a0 = ii[MI[ii] >= 60]                                                            # ab 01:00 NY = 00:00 CT
        if len(a0) == 0 or MI[a0[0]] != 60: continue                                    # Fix: keine Mindestminuten-Pruefung (waere Zukunftswissen)
        ts = D["TS"][a0[0]]
        if ts not in DB.index or not np.isfinite(DB.at[ts, "atrS15_v"]) or not np.isfinite(DB.at[ts, "sma50_v"]): continue
        atr = DB.at[ts, "atrS15_v"]; sma = DB.at[ts, "sma50_v"]; noise = O[a0[0]] + 0.70 * atr
        key = MI[a0] // 30; cpv = cv = 0.0; frei_ab = -1; n = 0; ende = minute_ab(D, tag, 930, ii)            # 14:30 CT = 15:30 NY
        if ende is None: ende = int(ii[-1])                                             # Fix: fehlt die Schlusskerze -> letzte vorhandene Minute
        for kk in np.unique(key):
            b = a0[key == kk]; t_end = (kk + 1) * 30
            if t_end > 960: break
            hlc3 = (H[b].max() + L[b].min() + C[b[-1]]) / 3; cpv += hlc3 * V[b].sum(); cv += V[b].sum(); vw = cpv / cv if cv > 0 else np.nan
            if not (660 <= t_end < 930): continue                                       # Kerzenende 10:00..14:00 CT
            j = int(b[-1]) + 1
            if j <= frei_ab or n >= 3 or j >= len(O): continue
            if C[b[-1]] > noise and C[b[-1]] > vw and C[b[-1]] > sma:
                n += 1; r = X.handel(j, 1, sl_abst=max(1, round(0.50 * atr / 0.25)) * 0.25, tp_abst=max(1, round(0.04 * atr / 0.25)) * 0.25, ende=ende)
                if r is None: continue
                r["tag"] = tag; erg.append(r); frei_ab = r["aus_minute"] - (0 if r["art"] == 3 else 0)
                # Pine: Exit innerhalb der Kerze -> beim Schluss DIESER 30m-Kerze wieder flat -> naechster Einstieg fruehestens ab ihrem Schluss
                frei_ab = r["aus_minute"]
    return erg

# ------------------------------------------------------------------ 3in1
def v1_orb(D, X, jahre, f=1.0):
    O, H, L, C, MI, J = D["O"], D["H"], D["L"], D["C"], D["MI"], D["JAHR"]; erg = []
    for tag, ii in tage_index(D):
        if not (jahre[0] <= J[ii[0]] <= jahre[1]) or D["WT"][ii[0]] >= 5: continue
        if feiertag(pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag)): continue
        orb = ii[(MI[ii] >= 570) & (MI[ii] < 575)]; ende = minute_ab(D, tag, 960, ii)
        if len(orb) < 5 or MI[orb[0]] != 570: continue
        if ende is None: ende = int(ii[-1])                                             # Fix: Einstieg haengt nicht vom Tagesende ab
        sig_c = C[orb[-1]]; orO = O[orb[0]]; up = sig_c > orO; dn = sig_c < orO
        if not (up or dn): continue
        d = 1 if up else -1; stop = L[orb].min() if up else H[orb].max(); risk = abs(sig_c - stop)
        kost_rt = 2 * (0.62 + 1 * 0.25 * 2.0) * f                                     # $ je Runde, wie costRT im Skript (MNQ 2 $/Pkt)
        if risk <= 0 or kost_rt / (risk * 2.0) * 100 > 5: continue                      # Kostenfilter 5 %
        j = int(orb[-1]) + 1; r = X.handel(j, d, sl_abs=stop, tp_abs=sig_c + d * risk * 10, ende=ende)
        if r: r["tag"] = tag; erg.append(r)
    return erg

def v2_gao(D, X, jahre):
    MI, C, J = D["MI"], D["C"], D["JAHR"]; erg = []; letzter_rth = np.nan
    for tag, ii in tage_index(D):
        rth = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(rth) == 0: continue
        vc = letzter_rth; letzter_rth = C[rth[-1]]
        if not (jahre[0] <= J[ii[0]] <= jahre[1]) or D["WT"][ii[0]] >= 5 or not np.isfinite(vc): continue
        if feiertag(pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag)): continue
        b30 = ii[MI[ii] == 599]; b_ein = ii[MI[ii] == 929]; ende = minute_ab(D, tag, 960, ii)
        if len(b30) == 0 or len(b_ein) == 0: continue
        if ende is None: ende = int(ii[-1])
        r1 = C[b30[0]] - vc
        if r1 == 0: continue
        r = X.handel(int(b_ein[0]) + 1, 1 if r1 > 0 else -1, ende=ende)
        if r: r["tag"] = tag; erg.append(r)
    return erg

def v3_noise(D, X, jahre, tage_lb=14, mult=1.0):
    """Pruefung nur zur vollen/halben Stunde (Kerzenende 10:00..15:30), Band = Referenz x (1 +- Mittel |Schluss/Eroeffnung - 1| der letzten 14 Tage zur gleichen Uhrzeit),
       Trailing = max(Band, RTH-VWAP) bzw. min; Umkehr moeglich; Schluss 16:00. Verhaeltnisse aus Rohkursen."""
    MI, C, H, L, V, J, CR = D["MI"], D["C"], D["H"], D["L"], D["V"], D["JAHR"], D["CROH"]; erg = []; hist = []; letzter_rth = np.nan
    for tag, ii in tage_index(D):
        rth = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(rth) == 0 or MI[rth[0]] != 570: continue                                 # Fix: keine Mindestminuten (Zukunftswissen)
        vc = letzter_rth; letzter_rth = C[rth[-1]]; d_open = D["O"][rth[0]]; d_open_r = d_open - D["ADJ"][rth[0]]
        aktiv = (jahre[0] <= J[ii[0]] <= jahre[1]) and D["WT"][ii[0]] < 5 and not feiertag(pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag))
        heute = {}; pos = 0; offen = None; ende = minute_ab(D, tag, 960, ii)
        if ende is None: ende = int(ii[-1])
        hlc3 = (H[rth] + L[rth] + C[rth]) / 3; cpv = np.cumsum(hlc3 * V[rth]); cv = np.cumsum(V[rth])
        for kidx, mi_end in enumerate(range(600, 960, 30)):
            jj = np.flatnonzero(MI[rth] == mi_end - 1)
            if len(jj) == 0: continue
            q = jj[0]; jm = int(rth[q]); cl = C[jm]; cl_r = CR[jm]
            werte = [h_[kidx] for h_ in hist[-tage_lb:] if kidx in h_]; sigma = np.mean(werte) if len(werte) >= 5 else np.nan
            heute[kidx] = abs(cl_r / d_open_r - 1)
            if not aktiv or not np.isfinite(sigma) or not np.isfinite(vc) or ende is None: continue
            up = max(d_open, vc) * (1 + mult * sigma); lo = min(d_open, vc) * (1 - mult * sigma); vw = cpv[q] / cv[q] if cv[q] > 0 else np.nan
            stopL = max(up, vw) if np.isfinite(vw) else up; stopS = min(lo, vw) if np.isfinite(vw) else lo
            goL, goS = cl > up, cl < lo; j_next = jm + 1
            def schliessen(jx):
                nonlocal offen, pos
                d_, j_ein = offen; r = X.handel(j_ein, d_, ende=jx)
                if r: r["tag"] = tag; erg.append(r)
                offen = None; pos = 0
            if pos == 1 and cl < stopL:
                schliessen(j_next)
                if goS: offen = (-1, j_next); pos = -1
            elif pos == -1 and cl > stopS:
                schliessen(j_next)
                if goL: offen = (1, j_next); pos = 1
            elif pos == 0:
                if goL: offen = (1, j_next); pos = 1
                elif goS: offen = (-1, j_next); pos = -1
        if offen is not None and ende is not None: schliessen(ende)
        hist.append(heute)
    return erg

ZR = (("NQ 2010-18", "nq", (2010, 2018)), ("MNQ 2019-22", "mnq", (2019, 2022)), ("MNQ 2023-26", "mnq", (2023, 2026)))
if __name__ == "__main__":
    t0 = time.time(); DS = {k: laden(p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}
    DB = {k: tagesbalken(D) for k, D in DS.items()}; zeilen = []
    STRAT = {"VB 85 (30m)": lambda D, X, j, k, f: vb85(D, X, DB[k], j), "V1 5-Min-ORB": lambda D, X, j, k, f: v1_orb(D, X, j, f),
             "V2 Gao letzte 30 Min": lambda D, X, j, k, f: v2_gao(D, X, j), "V3 Noise-Area": lambda D, X, j, k, f: v3_noise(D, X, j)}
    def kennz(nm, zr, E, art):
        if not E: return {"Strategie": nm, "Daten": zr, "Ausfuehrung": art, "N": 0}
        tv = np.array([e["pnl_tv"] for e in E]); st = np.array([e["pnl_streng"] for e in E]); n_t = len(set(e["tag"] for e in E))
        return {"Strategie": nm, "Daten": zr, "Ausfuehrung": art, "N": len(tv), "Treffer %": round(100 * (tv > 0).mean(), 1), "PF (TV-Kosten)": round(pf(tv), 2),
                "PF (streng 1,74)": round(pf(st), 2), "Pkt/Trade": round(tv.mean(), 2), "$ je MNQ (TV)": round(tv.sum() * 2),
                "Ziel/Stop/Zeit": "/".join(str(sum(e["art"] == a for e in E)) for a in (2, 1, 3))}
    for nm, fn in STRAT.items():
        # (a) Ticks 2024-11-25..2026-11-24 und Minutenmodell auf denselben Tagen
        D = DS["mnq"]; Et = fn(D, Ausfuehrung(D, "tick"), (2024, 2026), "mnq", 1.0); tage_t = set(e["tag"] for e in Et)
        Em = [e for e in fn(D, Ausfuehrung(D, "min"), (2024, 2026), "mnq", 1.0) if e["tag"] in tage_t]
        zeilen += [kennz(nm, "Tick-Zeitraum 11/2024-11/2026", Et, "TICKS"), kennz(nm, "Tick-Zeitraum 11/2024-11/2026", Em, "Minutenmodell")]
        # (b) 16 Jahre
        for zr, key, jahre in ZR:
            D = DS[key]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); E = []
            for y in range(jahre[0], jahre[1] + 1):
                f = kurs[y] / 20000.0 if key == "nq" else 1.0
                E += [dict(e, pnl_tv=e["pnl_tv"] / f, pnl_streng=e["pnl_streng"] / f) for e in fn(D, Ausfuehrung(D, "min", f), (y, y), key, f)]
            zeilen.append(kennz(nm, zr, E, "Minutenmodell"))
        print(f"{nm} fertig ({time.time() - t0:.0f}s)", flush=True)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r585_pine_vb85_3in1.csv", index=False); pd.set_option("display.width", 250); print(R.to_string(index=False))
    print(f"Laufzeit {time.time() - t0:.0f}s")
