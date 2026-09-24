# Beide Strategien in EINEM Code, immer nur EIN Trade: nach Abschluss wird nach dem naechsten Signal gesucht.
# Korb als Einzeltrades (Netto >= long_ab -> Long, <= -short_ab -> Short, Stop 3 ATR60, Ausstieg bei Signalwechsel),
# COMEX-Ausbruch (Trend 5/5, Ziel 3R). Minuten-Ausfuehrung, 1 Tick Schlupf je Seite, Stop vor Ziel.
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools
from numba import njit
exec(open("levelscalp.py").read().split("SESS =")[0])
import scalp
i60 = mk.idx[60]
p_net = np.where(i60 >= 0, netto[np.clip(i60, 0, None)], 0.0); p_atr = np.where(i60 >= 0, atr[np.clip(i60, 0, None)], np.nan)
frei = np.asarray(mk.frei, bool)
T = d.t.to_numpy(np.int64); O, H, L = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy()
a = scalp.orb(d, tick, 8*60+20, 30, 3)
tt = pd.Series(d.trend.to_numpy(), index=d.t_close.to_numpy()).reindex(a.t.to_numpy()).to_numpy()
a = a[(a.dir * tt >= 5) & (a.stop >= 3 * (2*tick*pv + 1.24) / pv)]
orb_dir = np.zeros(len(T), np.int64); orb_st = np.zeros(len(T))
j = np.searchsorted(T, a.t.to_numpy()); ok = (j < len(T)) & (T[np.clip(j, 0, len(T)-1)] - a.t.to_numpy() <= 300)
orb_dir[j[ok]] = a.dir.to_numpy()[ok]; orb_st[j[ok]] = a.stop.to_numpy()[ok]

@njit(cache=True)
def sim(O, H, L, T, p_net, p_atr, frei, orb_dir, orb_st, lab, sab, slatr, k, mit_korb, mit_orb, orb_vorrang, tick, pv, fee):
    n = len(O); pos = 0; typ = 0; ein = 0.0; stp = 0.0; tp = 0.0; risk = 0.0; sperr = -99.0; t0 = 0
    out = []
    for j in range(n):
        # --- Wunsch des Korbs zur Eroeffnung dieser Minute
        w = 0
        if frei[j] and not np.isnan(p_atr[j]):
            if p_net[j] >= lab: w = 1
            elif p_net[j] <= -sab: w = -1
        if p_net[j] != sperr: sperr = -99.0
        # --- Ausstiege zur Eroeffnung
        if pos != 0:
            raus = (not frei[j]) or (typ == 1 and w != pos)
            if typ == 1 and orb_vorrang and mit_orb and orb_dir[j] != 0 and frei[j]:
                raus = True                                    # Korb-Trade schliessen, Ausbruch uebernimmt
            if raus:
                px = O[j] - pos * tick
                out.append((t0, T[j], typ, pos, ((px - ein) * pos * pv - fee) / (risk * pv))); pos = 0
        # --- Einstieg, wenn flat
        if pos == 0 and frei[j]:
            if mit_orb and orb_dir[j] != 0:
                pos = orb_dir[j]; typ = 2; ein = O[j] + pos * tick; risk = orb_st[j]
                stp = ein - pos * risk; tp = ein + pos * k * risk; t0 = T[j]
            elif mit_korb and w != 0 and sperr == -99.0:
                pos = w; typ = 1; ein = O[j] + pos * tick; risk = slatr * p_atr[j]
                stp = ein - pos * risk; tp = 1e12 * pos; t0 = T[j]
        # --- Stop / Ziel innerhalb der Minute (Stop zuerst)
        if pos != 0:
            if (pos > 0 and L[j] <= stp) or (pos < 0 and H[j] >= stp):
                px = min(O[j], stp) - tick if pos > 0 else max(O[j], stp) + tick
                out.append((t0, T[j], typ, pos, ((px - ein) * pos * pv - fee) / (risk * pv)))
                if typ == 1: sperr = p_net[j]
                pos = 0
            elif typ == 2 and ((pos > 0 and H[j] >= tp + tick) or (pos < 0 and L[j] <= tp - tick)):
                out.append((t0, T[j], typ, pos, ((tp - ein) * pos * pv - fee) / (risk * pv))); pos = 0
    return out

def lauf(name, **kw):
    p = dict(lab=5.0, sab=5.0, slatr=3.0, k=3.0, mit_korb=True, mit_orb=True, orb_vorrang=False); p.update(kw)
    r = np.array(sim(O, H, L, T, p_net, p_atr, frei, orb_dir, orb_st, p["lab"], p["sab"], p["slatr"], p["k"],
                     p["mit_korb"], p["mit_orb"], p["orb_vorrang"], tick, pv, 1.24))
    tr = pd.DataFrame(r, columns=["t0", "t1", "typ", "dir", "R"])
    y = pd.to_datetime(tr.t0, unit="s").dt.year; R = tr.R; eq = R.cumsum()
    mon = (pd.to_datetime(tr.t1, unit="s").dt.to_period("M")); pm = R.groupby(mon).sum()
    print(f"{name:34s} n={len(tr):5d} Korb/ORB={int((tr.typ==1).sum()):4d}/{int((tr.typ==2).sum()):3d} "
          f"L/S={int((tr.dir>0).sum())}/{int((tr.dir<0).sum())} WR={np.mean(R>0):.2f} PF={scalp.pf(R):.2f} "
          f"PF Korb={scalp.pf(R[tr.typ==1]):.2f} PF ORB={scalp.pf(R[tr.typ==2]):.2f} sumR={R.sum():6.1f} maxDD={((eq.cummax()-eq).max()):5.1f}R "
          f"Mon+={np.mean(pm>0):.0%} bis23={scalp.pf(R[y<2024]):.2f} ab24={scalp.pf(R[y>=2024]):.2f} "
          + " ".join(f"{j}:{R[y==j].sum():+.0f}" for j in range(2021, 2027)))
    return tr
lauf("nur Korb (5/5, SL 3 ATR)", mit_orb=False)
lauf("nur COMEX-Ausbruch", mit_korb=False)
lauf("seriell, wer zuerst kommt")
lauf("seriell, Ausbruch hat Vorrang", orb_vorrang=True)
lauf("seriell, Korb 7/5", lab=7.0)
lauf("seriell, Korb 5/5, SL 2 ATR", slatr=2.0)
lauf("seriell, Korb nur Long", sab=99.0)
lauf("seriell, Vorrang, Korb nur Long", sab=99.0, orb_vorrang=True)
