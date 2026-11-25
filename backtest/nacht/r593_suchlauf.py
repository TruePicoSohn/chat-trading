# r593: Breiter Suchlauf Orderflow-Hypothesen (Nutzer 25.11.: "such weiter, nicht nur 1-2 und dann aufhoeren"). NUR ENTWICKLUNGSJAHR (Tick-Jahr 2 bleibt gesperrt).
# 25 Familien, je "folgen" und "gegen" (bzw. zwei Ausstiegs-Varianten) = ~50 Regeln, alle vorab in diesem Kopf festgelegt; Schwellen (Quantile) aus dem Entwicklungsjahr.
# Ausfuehrung auf 10-s-Kerzen (Einstieg Eroeffnung der naechsten Kerze +1 Tick, Pfad O->naeheres Extrem->anderes->C, Stop-Fill -1 Tick, Zeitausstieg Eroeffnung -1 Tick,
# Ziel als Limit), Kommission 1,24 Pkt (= streng 1,74 mit Schlupf). Eine Position je Regel, max. 3 Trades/Tag.
# VORAB-HUERDE fuer "Kandidat": N >= 60, PF >= 1,20, t(Mittel) >= 2,0, PF in beiden Halbjahren des Entwicklungsjahres >= 1,0.
# Erwartung bei ~50 Regeln ohne echte Kante: ~1 Zufalls-Kandidat -> Kandidaten muessen danach auf Ticks + gesperrtem Jahr 2 bestehen (r594, vorab festgelegt).
import sys, os, time, json, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
gb = {"__name__": "modul"}; exec(open("nacht/r591b_wer_wann_wie.py").read().rsplit('if __name__ == "__main__":', 1)[0], gb)
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
KOM = 1.24; TK = 0.25; pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
HALB = int(pd.Timestamp("2025-05-25 22:00", tz="UTC").timestamp())                     # Mitte des Entwicklungsjahres (So abend)
def ss(hh, mm=0): return ((hh * 3600 + mm * 60) - 64800) % 86400                         # Sekunden seit Sitzungsbeginn 18:00 ET

@numba.njit
def trade10(T, O, H, L, C, i0, d, sl_d, tp_d, t_aus):
    if i0 >= len(T): return np.nan, 0, 0
    e = O[i0] + d * 0.25; sl = e - d * sl_d if sl_d > 0 else np.nan; tp = e + d * tp_d if tp_d > 0 else np.nan
    for k in range(i0, len(T)):
        if k > i0:
            if T[k] >= t_aus: return (O[k] - d * 0.25 - e) * d, T[k], 3
            if sl == sl and ((d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl)): return (O[k] - d * 0.25 - e) * d, T[k], 1
            if tp == tp and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return (tp - e) * d, T[k], 2
        if O[k] - L[k] <= H[k] - O[k]: p1 = L[k]; p2 = H[k]
        else: p1 = H[k]; p2 = L[k]
        a = O[k]
        for b in (p1, p2, C[k]):
            if d == 1:
                if b < a and sl == sl and b <= sl: return (sl - 0.25 - e), T[k], 1
                if b > a and tp == tp and b >= tp: return (tp - e), T[k], 2
            else:
                if b > a and sl == sl and b >= sl: return (e - sl - 0.25), T[k], 1
                if b < a and tp == tp and b <= tp: return (e - tp), T[k], 2
            a = b
    return np.nan, 0, 0

class Sitzung:
    """Kontext einer CME-Sitzung (lokale Arrays, nur zum Signalzeitpunkt verfuegbare Werte werden von den Regeln benutzt)."""
    def __init__(s, K, a, b, vor, atr):
        s.a = a; s.t = K.t.values[a:b]; s.sek = K.sek.values[a:b]; s.ss = (s.sek - 64800) % 86400
        s.o = K.oa.values[a:b]; s.h = K.ha.values[a:b]; s.l = K.la.values[a:b]; s.c = K.ca.values[a:b]; s.v = K.v.values[a:b].astype(float); s.nf = K.nf.values[a:b]
        s.e1n = (K.e1b.values[a:b] - K.e1a.values[a:b]).astype(float); s.e1t = (K.e1b.values[a:b] + K.e1a.values[a:b]).astype(float)
        s.gn = (K.gb.values[a:b] - K.ga.values[a:b]).astype(float); s.gt = (K.gb.values[a:b] + K.ga.values[a:b]).astype(float)
        s.swn = (K.swb.values[a:b] - K.swa.values[a:b]).astype(float); s.swt = (K.swb.values[a:b] + K.swa.values[a:b]).astype(float)
        s.vor = vor; s.atr = atr; s.ts = int(K.ts.values[a])
        s.cs = {k: np.r_[0.0, np.cumsum(getattr(s, k))] for k in ("v", "nf", "e1n", "e1t", "gn", "gt", "swn", "swt")}
        s.r0 = s.i(ss(9, 30)); s.rth_ok = s.r0 < len(s.t) and abs(s.ss[s.r0] - ss(9, 30)) <= 60
        if s.rth_ok:
            cv = np.cumsum(s.v[s.r0:]); s.vwap = np.full(len(s.t), np.nan); s.vwap[s.r0:] = np.cumsum(s.c[s.r0:] * s.v[s.r0:]) / np.maximum(cv, 1)
            s.cvd = np.full(len(s.t), np.nan); s.cvd[s.r0:] = np.cumsum(s.nf[s.r0:])
            on = slice(0, s.r0); s.on_h = s.h[on].max() if s.r0 > 0 else np.nan; s.on_l = s.l[on].min() if s.r0 > 0 else np.nan
    def i(s, x): return int(np.searchsorted(s.ss, x))                                    # erste Kerze ab Sitzungssekunde x
    def summe(s, k, i0, i1): return s.cs[k][i1] - s.cs[k][i0]                            # Kerzen [i0, i1)
    def imb(s, k, kt, i0, i1): t_ = s.summe(kt, i0, i1); return s.summe(k, i0, i1) / t_ if t_ > 0 else np.nan
    def tein(s, j): return int(s.t[j]) + 10                                              # Einstieg nach Ende der Kerze j
    def taus(s, hh, mm): return int(s.t[0]) + ((ss(hh, mm) - s.ss[0]))                    # Uhrzeit -> Unix-Sekunden in dieser Sitzung

# ---------------------------------------------------------------- Regel-Familien: liefern Ereignisse dict(t_ein, x | d, sl, tp, t_aus)
def F_fenster(S, von, bis, k, kt, aus, sl_atr):
    """Fluss-Ungleichgewicht im Fenster [von, bis) -> x; Einstieg bei 'bis'."""
    i0, i1 = S.i(ss(*von)), S.i(ss(*bis))
    if i1 - i0 < 6 or i1 >= len(S.t) or abs(S.ss[i1 - 1] - ss(*bis)) > 120: return []
    x = S.imb(k, kt, i0, i1)
    return [dict(t_ein=S.tein(i1 - 1), x=x, sl=sl_atr * S.atr, tp=0, t_aus=S.taus(*aus))] if np.isfinite(x) else []

def F_divergenz(S, staerke):
    """Neues RTH-Hoch (nach 10:30, bis 15:00) bei NIEDRIGEREM kumulierten Delta als beim letzten Hoch (>= 15 Min frueher) -> short; gespiegelt."""
    if not S.rth_ok: return []
    out = []; hi_i = lo_i = None; a = S.r0
    for j in range(a, S.i(ss(15, 0))):
        if j == a: hi_i = lo_i = j; continue
        if S.h[j] > S.h[hi_i]:
            if S.ss[j] >= ss(10, 30) and S.ss[j] - S.ss[hi_i] >= 900 and S.cvd[j] < S.cvd[hi_i] and S.h[j] - S.h[hi_i] >= staerke * S.atr:
                out.append(dict(t_ein=S.tein(j), d=-1, sl=(S.h[j] - S.c[j]) + 0.05 * S.atr, tp=0, t_aus=S.tein(j) + 3600))
            hi_i = j
        if S.l[j] < S.l[lo_i]:
            if S.ss[j] >= ss(10, 30) and S.ss[j] - S.ss[lo_i] >= 900 and S.cvd[j] > S.cvd[lo_i] and S.l[lo_i] - S.l[j] >= staerke * S.atr:
                out.append(dict(t_ein=S.tein(j), d=1, sl=(S.c[j] - S.l[j]) + 0.05 * S.atr, tp=0, t_aus=S.tein(j) + 3600))
            lo_i = j
    return out

def F_grosskauf_ruecksetzer(S, halte):
    """>= 3 Grossauftraege (>= 20) gleicher Seite in 60 s, keine der Gegenseite, Kurs am 30-Min-Tief (bei Kaeufen) bzw. -Hoch -> mit den Grossen."""
    if not S.rth_ok: return []
    out = []
    for j in range(max(S.i(ss(10, 0)), 180), S.i(ss(15, 0))):
        gb_ = S.summe("gt", j - 5, j + 1); gn_ = S.summe("gn", j - 5, j + 1)
        if gb_ <= 0 or abs(gn_) < gb_: continue                                             # nur eine Seite
        if gb_ < 60: continue                                                               # ~>= 3 Auftraege a >= 20
        d = 1 if gn_ > 0 else -1
        if d == 1 and S.l[j] <= S.l[j - 180:j].min(): out.append(dict(t_ein=S.tein(j), d=1, sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 60 * halte))
        if d == -1 and S.h[j] >= S.h[j - 180:j].max(): out.append(dict(t_ein=S.tein(j), d=-1, sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 60 * halte))
    return out

def F_spitze(S, folgen, halte):
    """10-s-Kerze mit >= 8x Volumen (30 Min davor), Bewegung >= 0,02 ATR in Flussrichtung, >= 65/35 einseitig -> danach folgen / gegen."""
    if not S.rth_ok: return []
    out = []
    for j in range(max(S.i(ss(9, 45)), S.r0 + 30), S.i(ss(15, 30))):
        vm = S.summe("v", max(0, j - 180), j) / max(1, j - max(0, j - 180))
        if vm <= 0 or S.v[j] < 8 * vm or abs(S.nf[j]) < 0.3 * S.v[j]: continue
        d_fl = 1 if S.nf[j] > 0 else -1
        if (S.c[j] - S.o[j]) * d_fl < 0.02 * S.atr: continue
        out.append(dict(t_ein=S.tein(j), d=d_fl if folgen else -d_fl, sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 60 * halte))
    return out

def F_level_abprall(S, art, imb_min):
    """Erste Beruehrung (+-2 Ticks) von Vortages- bzw. Overnight-Hoch/-Tief (09:45-15:30); binnen 2 Min KEIN Bruch um > 2 Pkt trotz Druck Richtung Level -> Abprall."""
    if not S.rth_ok: return []
    hi, lo = (S.vor if art == "vortag" else (S.on_h, S.on_l))
    if not (np.isfinite(hi) and np.isfinite(lo)): return []
    out = []; a, b = S.i(ss(9, 45)), S.i(ss(15, 30))
    if S.c[a - 1] > hi - 0.5 or S.c[a - 1] < lo + 0.5: return []
    for Lv, d in ((hi, -1), (lo, 1)):
        hit = np.flatnonzero((S.h[a:b] >= Lv - 0.5) if d == -1 else (S.l[a:b] <= Lv + 0.5))
        if len(hit) == 0: continue
        j = a + hit[0]; j2 = min(j + 12, len(S.t) - 1)
        durch = (S.h[j:j2 + 1].max() > Lv + 2.0) if d == -1 else (S.l[j:j2 + 1].min() < Lv - 2.0)
        druck = S.imb("nf", "v", j, j2 + 1) * (-d)                                            # Druck RICHTUNG Level
        if durch or not np.isfinite(druck) or druck < imb_min: continue
        sl = (Lv + 0.1 * S.atr - S.c[j2]) if d == -1 else (S.c[j2] - (Lv - 0.1 * S.atr))
        if sl <= 0: continue
        out.append(dict(t_ein=S.tein(j2), d=d, sl=sl, tp=0, t_aus=S.tein(j2) + 3600))
    return out

def F_judas(S, art):
    """09:30-10:30: Bruch von Overnight- (bzw. Vortages-)Hoch um >= 1 Pkt, binnen 5 Min Schluss wieder darunter bei Netto-Verkauf (1 Min) -> short (gespiegelt)."""
    if not S.rth_ok: return []
    hi, lo = ((S.on_h, S.on_l) if art == "overnight" else S.vor)
    if not (np.isfinite(hi) and np.isfinite(lo)): return []
    out = []; a, b = S.r0, S.i(ss(10, 30))
    for Lv, d in ((hi, -1), (lo, 1)):
        hit = np.flatnonzero((S.h[a:b] >= Lv + 1) if d == -1 else (S.l[a:b] <= Lv - 1))
        if len(hit) == 0: continue
        j = a + hit[0]
        for k in range(j, min(j + 30, len(S.t))):
            zur = (S.c[k] < Lv) if d == -1 else (S.c[k] > Lv)
            if zur and S.summe("nf", max(0, k - 5), k + 1) * d > 0:
                ext = S.h[j:k + 1].max() if d == -1 else S.l[j:k + 1].min()
                sl = (ext - S.c[k] + 2.0) if d == -1 else (S.c[k] - ext + 2.0)
                out.append(dict(t_ein=S.tein(k), d=d, sl=max(sl, 2.0), tp=0, t_aus=S.tein(k) + 3600)); break
    return out

def F_ib(S):
    """Erster Bruch der Initial Balance (09:30-10:30) zwischen 10:30 und 15:00; x = Netto-Fluss-Anteil der 30 s nach dem Bruch in Bruchrichtung (Vorzeichen = Richtung)."""
    if not S.rth_ok: return []
    a, b = S.r0, S.i(ss(10, 30)); e = S.i(ss(15, 0))
    if b - a < 300: return []
    hi, lo = S.h[a:b].max(), S.l[a:b].min(); out = []
    for Lv, d in ((hi, 1), (lo, -1)):
        hit = np.flatnonzero((S.h[b:e] >= Lv + TK) if d == 1 else (S.l[b:e] <= Lv - TK))
        if len(hit) == 0: continue
        j = b + hit[0]; j3 = min(j + 2, len(S.t) - 1); fl = S.imb("nf", "v", j, j3 + 1) * d
        if np.isfinite(fl): out.append(dict(t_ein=S.tein(j3), x=d * (1 + fl), sl=0.25 * S.atr, tp=0, t_aus=S.tein(j3) + 3600, d_bruch=d, fl=fl))
    return out

def F_kapitulation(S, E_tag, folgen):
    """Einzelauftrag >= 100 Kontrakte am 30-Min-Extrem gegen die Bewegung (Verkauf am Tief / Kauf am Hoch), 09:45-15:30 -> gegen den Auftrag (bzw. mit)."""
    if not S.rth_ok or E_tag is None: return []
    out = []
    for te, sd, q in E_tag:
        if q < 100: continue
        j = int(np.searchsorted(S.t, te // 10**9, side="right")) - 1
        if j < S.r0 + 180 or S.ss[j] < ss(9, 45) or S.ss[j] >= ss(15, 30): continue
        am = (sd < 0 and S.l[j] <= S.l[j - 180:j].min()) or (sd > 0 and S.h[j] >= S.h[j - 180:j].max())
        if am: out.append(dict(t_ein=S.tein(j), d=(-sd if not folgen else sd), sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def F_mittag(S, folgen):
    """Spanne 12:00-13:00; erster Bruch 13:00-14:30 -> gegen (Fehlausbruch am Mittag) bzw. folgen; Stop 0,1 ATR, 45 Min."""
    if not S.rth_ok: return []
    a, b, e = S.i(ss(12, 0)), S.i(ss(13, 0)), S.i(ss(14, 30))
    if b - a < 300: return []
    hi, lo = S.h[a:b].max(), S.l[a:b].min(); out = []
    for Lv, d in ((hi, 1), (lo, -1)):
        hit = np.flatnonzero((S.h[b:e] >= Lv + TK) if d == 1 else (S.l[b:e] <= Lv - TK))
        if len(hit): j = b + hit[0]; out.append(dict(t_ein=S.tein(j), d=(d if folgen else -d), sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 2700))
    return out

def F_spaet(S, mit_cvd):
    """15:00: Tagesbewegung seit 09:30 >= 0,3 ATR (und kumuliertes Delta gleiches Vorzeichen) -> bis 15:55 folgen."""
    if not S.rth_ok: return []
    j = S.i(ss(15, 0)) - 1
    if j <= S.r0 or abs(S.ss[j] - ss(15, 0)) > 120: return []
    mv = S.c[j] - S.o[S.r0]
    if abs(mv) < 0.3 * S.atr or (mit_cvd and np.sign(S.cvd[j]) != np.sign(mv)): return []
    return [dict(t_ein=S.tein(j), d=int(np.sign(mv)), sl=0.15 * S.atr, tp=0, t_aus=S.taus(15, 55))]

def F_einig(S, einig):
    """Alle 30 Min 10:00-15:00: 30-Min-Bewegung >= 0,1 ATR und Fluss-Anteil >= 0,08 gleiche Richtung -> folgen 30 Min; Fluss GEGEN die Bewegung -> gegen die Bewegung."""
    if not S.rth_ok: return []
    out = []
    for hh, mm in [(h_, m_) for h_ in range(10, 15) for m_ in (0, 30)] + [(15, 0)]:
        j = S.i(ss(hh, mm)) - 1; j0 = S.i(ss(hh, mm) - 1800)
        if j - j0 < 150 or abs(S.ss[j] - ss(hh, mm)) > 60: continue
        mv = S.c[j] - S.c[j0]; fl = S.imb("nf", "v", j0 + 1, j + 1)
        if abs(mv) < 0.1 * S.atr or not np.isfinite(fl): continue
        if einig and np.sign(fl) == np.sign(mv) and abs(fl) >= 0.08: out.append(dict(t_ein=S.tein(j), d=int(np.sign(mv)), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
        if not einig and np.sign(fl) == -np.sign(mv) and abs(fl) >= 0.03: out.append(dict(t_ein=S.tein(j), d=-int(np.sign(mv)), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def F_dreht(S):
    """Alle 30 Min 10:30-15:00: 60-Min-Bewegung >= 0,25 ATR, Fluss der letzten 10 Min dagegen (<= -0,1) -> gegen die Bewegung 30 Min."""
    if not S.rth_ok: return []
    out = []
    for hh, mm in [(10, 30)] + [(h_, m_) for h_ in range(11, 15) for m_ in (0, 30)] + [(15, 0)]:
        j = S.i(ss(hh, mm)) - 1; j0 = S.i(ss(hh, mm) - 3600)
        if j - j0 < 300 or abs(S.ss[j] - ss(hh, mm)) > 60: continue
        mv = S.c[j] - S.c[j0]; fl = S.imb("nf", "v", j - 59, j + 1)
        if abs(mv) >= 0.25 * S.atr and np.isfinite(fl) and fl * np.sign(mv) <= -0.1:
            out.append(dict(t_ein=S.tein(j), d=-int(np.sign(mv)), sl=0.1 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def F_anteil(S, kk, kt, folgen):
    """5-Min-Fenster (alle 5 Min 10:00-15:00): Anteil von kt (Gross- bzw. Sweep-Volumen) >= 2x Sitzungsmittel bis dahin und >= 75/25 einseitig -> folgen/gegen 30 Min."""
    if not S.rth_ok: return []
    out = []
    for x in range(ss(10, 0), ss(15, 0) + 1, 300):
        j = S.i(x) - 1; j0 = S.i(x - 300)
        if j - j0 < 20: continue
        an = S.summe(kt, j0, j + 1) / max(S.summe("v", j0, j + 1), 1); mittel = S.summe(kt, S.r0, j0) / max(S.summe("v", S.r0, j0), 1)
        net = S.imb(kk, kt, j0, j + 1)
        if an >= 2 * mittel and np.isfinite(net) and abs(net) >= 0.5:
            d = int(np.sign(net)); out.append(dict(t_ein=S.tein(j), d=(d if folgen else -d), sl=0.15 * S.atr, tp=0, t_aus=S.tein(j) + 1800))
    return out

def F_vwap(S):
    """10:30-15:00 alle 5 Min: |Kurs - VWAP| >= 0,25 ATR und Fluss der letzten 5 Min GEGEN die Abweichung -> Richtung VWAP (Ziel VWAP), Stop 0,1 ATR, 60 Min."""
    if not S.rth_ok: return []
    out = []
    for x in range(ss(10, 30), ss(15, 0) + 1, 300):
        j = S.i(x) - 1; dv = S.c[j] - S.vwap[j]; fl = S.imb("nf", "v", j - 29, j + 1)
        if abs(dv) >= 0.25 * S.atr and np.isfinite(fl) and fl * np.sign(dv) < 0:
            out.append(dict(t_ein=S.tein(j), d=-int(np.sign(dv)), sl=0.1 * S.atr, tp=abs(dv), t_aus=S.tein(j) + 3600))
    return out

def F_830(S):
    """08:30-08:35: Bewegung (x = Bewegung in ATR, nur wenn Fluss gleiche Richtung) -> Einstieg 08:35, Ausstieg 09:25."""
    i0, i1 = S.i(ss(8, 30)), S.i(ss(8, 35))
    if i1 - i0 < 20 or i0 == 0 or i1 >= len(S.t): return []
    mv = S.c[i1 - 1] - S.c[i0 - 1]; fl = S.imb("nf", "v", i0, i1)
    if not np.isfinite(fl) or np.sign(fl) != np.sign(mv): return []
    return [dict(t_ein=S.tein(i1 - 1), x=mv / S.atr, sl=0.2 * S.atr, tp=0, t_aus=S.taus(9, 25))]

REGELN = {}                                              # name: (funktion(S, E_tag) -> Ereignisse, modus) ; modus "x+" folgen / "x-" gegen ueber Quantile, "d" feste Richtung
for nm, von, bis, k, kt, aus, sl in (("01 Eroeffnungs-Druck 09:30-09:45 bis 10:45", (9, 30), (9, 45), "nf", "v", (10, 45), 0.25),
                                     ("02 Eroeffnungs-Druck 09:30-09:45 bis 15:55", (9, 30), (9, 45), "nf", "v", (15, 55), 0.25),
                                     ("03 Vormittags-Druck 09:30-11:00 bis 15:55", (9, 30), (11, 0), "nf", "v", (15, 55), 0.25),
                                     ("04 Kleinanleger 1-Lot 09:30-12:00 bis 15:55", (9, 30), (12, 0), "e1n", "e1t", (15, 55), 0.25),
                                     ("05 Overnight-Druck 18:00-09:25 bis 10:30", (18, 0), (9, 25), "nf", "v", (10, 30), 0.25),
                                     ("06 Overnight-Druck 18:00-09:25 bis 15:55", (18, 0), (9, 25), "nf", "v", (15, 55), 0.25),
                                     ("07 Schlussauktion 15:50-16:00 bis 16:45", (15, 50), (16, 0), "nf", "v", (16, 45), 0.15),
                                     ("08 London 03:00-03:30 bis 06:00", (3, 0), (3, 30), "nf", "v", (6, 0), 0.2),
                                     ("09 Grossauftrags-Anteil 09:30-10:00 bis 15:55", (9, 30), (10, 0), "gn", "gt", (15, 55), 0.25),
                                     ("10 Asien 18:00-20:00 bis 02:00", (18, 0), (20, 0), "nf", "v", (2, 0), 0.2)):
    for md in ("x+", "x-"): REGELN[f"{nm} {'folgen' if md == 'x+' else 'gegen'}"] = ((lambda S, E, a=(von, bis, k, kt, aus, sl): F_fenster(S, *a)), md)
REGELN["11 Delta-Divergenz am Tageshoch/-tief"] = (lambda S, E: F_divergenz(S, 0.0), "d")
REGELN["11b Delta-Divergenz (neues Extrem >= 0,02 ATR)"] = (lambda S, E: F_divergenz(S, 0.02), "d")
REGELN["12 Grosse kaufen am 30-Min-Tief, 30 Min"] = (lambda S, E: F_grosskauf_ruecksetzer(S, 30), "d")
REGELN["12b Grosse kaufen am 30-Min-Tief, 60 Min"] = (lambda S, E: F_grosskauf_ruecksetzer(S, 60), "d")
for fo in (True, False):
    for h_ in (15, 30): REGELN[f"13 Volumen-Spitze {'folgen' if fo else 'gegen'} {h_} Min"] = ((lambda S, E, fo=fo, h_=h_: F_spitze(S, fo, h_)), "d")
for art in ("vortag", "overnight"):
    for im in (0.0, 0.3): REGELN[f"14 Abprall am {art}-Level (Druck >= {im})"] = ((lambda S, E, art=art, im=im: F_level_abprall(S, art, im)), "d")
    REGELN[f"15 Judas-Sweep {art}"] = ((lambda S, E, art=art: F_judas(S, art)), "d")
REGELN["16 IB-Bruch mit Fluss folgen"] = (lambda S, E: [dict(e, d=e["d_bruch"]) for e in F_ib(S) if e["fl"] >= 0.15], "d")
REGELN["16b IB-Bruch OHNE Fluss gegen"] = (lambda S, E: [dict(e, d=-e["d_bruch"]) for e in F_ib(S) if e["fl"] <= 0.0], "d")
REGELN["17 Kapitulations-Grossauftrag gegen"] = (lambda S, E: F_kapitulation(S, E, False), "d")
REGELN["17b Kapitulations-Grossauftrag folgen"] = (lambda S, E: F_kapitulation(S, E, True), "d")
REGELN["18 Mittags-Bruch gegen"] = (lambda S, E: F_mittag(S, False), "d")
REGELN["18b Mittags-Bruch folgen"] = (lambda S, E: F_mittag(S, True), "d")
REGELN["19 Spaeter Trendtag mit Delta"] = (lambda S, E: F_spaet(S, True), "d")
REGELN["19b Spaeter Trendtag nur Preis"] = (lambda S, E: F_spaet(S, False), "d")
REGELN["20 Fluss+Preis einig 30 Min folgen"] = (lambda S, E: F_einig(S, True), "d")
REGELN["20b Fluss gegen Preis 30 Min -> gegen"] = (lambda S, E: F_einig(S, False), "d")
REGELN["21 Nach grosser Stunde Druck dreht -> gegen"] = (lambda S, E: F_dreht(S), "d")
for nm_, kk, kt in (("22 Grossauftrags-Schub", "gn", "gt"), ("23 Sweep-Schub", "swn", "swt")):
    for fo in (True, False): REGELN[f"{nm_} {'folgen' if fo else 'gegen'}"] = ((lambda S, E, kk=kk, kt=kt, fo=fo: F_anteil(S, kk, kt, fo)), "d")
REGELN["24 VWAP-Ueberdehnung, Druck dreht -> VWAP"] = (lambda S, E: F_vwap(S), "d")
for md in ("x+", "x-"): REGELN[f"25 08:30-Reaktion {'folgen' if md == 'x+' else 'gegen'}"] = (lambda S, E: F_830(S), md)

def sitzungen(K, atr):
    """Sitzungs-Kontexte (mit Vortages-RTH-Hoch/-Tief)."""
    TS = K.ts.to_numpy(); st = np.flatnonzero(np.r_[True, TS[1:] != TS[:-1]]); en = np.r_[st[1:], len(TS)]; out = []; vor = None
    for a, b in zip(st, en):
        ts = int(TS[a]); S = Sitzung(K, a, b, vor if vor else (np.nan, np.nan), float(atr.get(ts, np.nan)))
        if np.isfinite(S.atr) and S.atr > 0: out.append(S)
        if S.rth_ok:
            e_ = S.i(ss(16, 0)); vor = (S.h[S.r0:e_].max(), S.l[S.r0:e_].min())
    return out

def ereignisse(SS, E):
    Eg = {}
    if E is not None:
        tt = E.t_ns.to_numpy(); ts_e = np.searchsorted([S.t[0] * 10**9 for S in SS], tt, side="right") - 1
        for k in np.unique(ts_e[ts_e >= 0]):
            m = ts_e == k; Eg[k] = list(zip(tt[m], E.seite.to_numpy()[m], E.q.to_numpy()[m]))
    roh = {nm: [] for nm in REGELN}
    for k, S in enumerate(SS):
        for nm, (fn, md) in REGELN.items():
            for e in fn(S, Eg.get(k)): e["ts"] = S.ts; roh[nm].append(e)
    return roh

def schwellen(roh):
    """Quantil-Schwellen (unteres/oberes Fuenftel) fuer x-Regeln aus dem Entwicklungsjahr."""
    return {nm: (float(np.nanquantile([e["x"] for e in ev], 0.2)), float(np.nanquantile([e["x"] for e in ev], 0.8)))
            for nm, ev in roh.items() if REGELN[nm][1] != "d" and len(ev) >= 20}

def ausfuehren(K, roh, thr):
    T, O, H, L, C = K.t.to_numpy(np.int64), K.oa.to_numpy(), K.ha.to_numpy(), K.la.to_numpy(), K.ca.to_numpy(); erg = {}
    for nm, ev in roh.items():
        md = REGELN[nm][1]; tr = []
        if md != "d":
            if nm not in thr: erg[nm] = pd.DataFrame(); continue
            lo, hi = thr[nm]; ev = [dict(e, d=(1 if e["x"] >= hi else -1) * (1 if md == "x+" else -1)) for e in ev if e["x"] >= hi or e["x"] <= lo]
        ev = sorted(ev, key=lambda e: e["t_ein"]); frei = 0; tag = None; n = 0
        for e in ev:
            if e["ts"] != tag: tag, n = e["ts"], 0
            if n >= 3 or e["t_ein"] < frei or e["t_aus"] <= e["t_ein"]: continue
            i0 = int(np.searchsorted(T, e["t_ein"]))
            if i0 >= len(T) or T[i0] - e["t_ein"] > 120: continue
            p, tx, art = trade10(T, O, H, L, C, i0, int(e["d"]), float(e["sl"]), float(e["tp"]), int(e["t_aus"]))
            if not np.isfinite(p): continue
            tr.append({"ts": e["ts"], "t_ein": e["t_ein"], "d": int(e["d"]), "pkt": p - KOM, "R": (p - KOM) / e["sl"] if e["sl"] > 0 else np.nan, "art": art}); frei = tx; n += 1
        erg[nm] = pd.DataFrame(tr)
    return erg

def bewerten(erg):
    z = []
    for nm, X in erg.items():
        if len(X) == 0: z.append({"Regel": nm, "N": 0}); continue
        x = X.pkt.to_numpy(); h1 = X[X.t_ein < HALB].pkt.to_numpy(); h2 = X[X.t_ein >= HALB].pkt.to_numpy(); t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
        z.append({"Regel": nm, "N": len(x), "PF": round(pf(x), 2), "Pkt/Trade": round(x.mean(), 2), "t": round(t, 2), "PF H1": round(pf(h1), 2) if len(h1) else np.nan,
                  "PF H2": round(pf(h2), 2) if len(h2) else np.nan, "PF long": round(pf(X.pkt[X.d > 0].to_numpy()), 2), "PF short": round(pf(X.pkt[X.d < 0].to_numpy()), 2),
                  "PF in R": round(pf(X.R.dropna().to_numpy()), 2), "Treffer %": round(100 * (x > 0).mean())})
    R = pd.DataFrame(z)
    R["Kandidat"] = (R.N >= 60) & (R.PF >= 1.20) & (R.t >= 2.0) & (R["PF H1"] >= 1.0) & (R["PF H2"] >= 1.0)
    return R

if __name__ == "__main__":
    t0 = time.time(); K, E = gb["laden"](); atr = g5["tagesbalken"](g5["laden"]("daten/mnq_1m_db.parquet")).atr14_v
    SS = sitzungen(K, atr); print(f"Entwicklungsjahr: {len(SS)} Sitzungen, {len(REGELN)} Regeln ({time.time() - t0:.0f}s)", flush=True)
    roh = ereignisse(SS, E); thr = schwellen(roh); erg = ausfuehren(K, roh, thr); R = bewerten(erg)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); print(R.to_string(index=False))
    R.to_csv("nacht/r593_suchlauf_entwicklung.csv", index=False); json.dump(thr, open("nacht/r593_schwellen.json", "w"), indent=1)
    print(f"\nKANDIDATEN (vorab-Huerde N>=60, PF>=1,20, t>=2, beide Halbjahre PF>=1): {R.Kandidat.sum()} von {len(R)}")
    print(R[R.Kandidat].to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
