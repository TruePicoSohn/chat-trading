# ALLE Gold-Strategien in einem Code: immer nur 1 Trade, nach Abschluss naechstes Signal.
# Einzelstrategien -> Einstiegs-Ereignisse (aus ihrem Einzel-Backtest), Korb als Lueckenfueller.
import sys; sys.argv = ["x", "voll"]; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools
from numba import njit
exec(open("levelscalp.py").read().split("rows = []")[0])
import scalp, strat2
GRENZE = pd.Timestamp("2024-01-01").value // 10**9
T = d.t.to_numpy(np.int64); O, H, L = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy()
i60 = mk.idx[60]
p_net = np.where(i60 >= 0, netto[np.clip(i60, 0, None)], 0.0); p_atr = np.where(i60 >= 0, atr[np.clip(i60, 0, None)], np.nan)
frei = np.asarray(mk.frei, bool)
trend_t = pd.Series(d.trend.to_numpy(), index=d.t_close.to_numpy())
def mit_t5(a, ab):
    tt = trend_t.reindex(a.t.to_numpy()).to_numpy(); return a[a.dir.to_numpy() * tt >= ab]
def ms(a): return scalp.min_stop(a.dropna(), tick, pv, 3)
def tr_atr(k, n):
    pc = k.c.shift(); tr = np.maximum(k.h - k.l, np.maximum((k.h - pc).abs(), (k.l - pc).abs())); return tr.rolling(n).mean()
S = {}
# 1 COMEX-Ausbruch
S["COMEX-Ausbruch"] = ms(mit_t5(scalp.orb(d, tick, 8*60+20, 30, 3), 5))
# 2 Vortageshoch/-tief-Ausbruch
x = pd.concat([signale("Ausbruch", "pdh", 5, 180, 960), signale("Ausbruch", "pdl", 5, 180, 960)])
S["Vortag-Ausbruch"] = ms(scalp.auftr(x.t_close, x.dir, x.stop, 3 * x.stop))
# 3/4 News
NT = pd.read_pickle("news_tage.pkl")
def news(tage, t0, dauer, ab):
    x = d[d.tag.isin(tage) & (d.nymin >= t0) & (d.nymin < t0 + dauer)]
    g = x.groupby("tag").agg(Hh=("h", "max"), Ll=("l", "min"), c=("c", "last"), tc=("t_close", "last"), tr=("trend", "last"))
    g = g.join(d[d.tag.isin(tage) & (d.nymin == t0 - 1)].set_index("tag").c.rename("a"), how="inner")
    dr = np.sign(g.c - g.a).astype(int); g = g[(dr != 0) & (dr * g.tr >= ab)]; dr = np.sign(g.c - g.a).astype(int)
    st = np.where(dr == 1, g.c - g.Ll, g.Hh - g.c) + 2 * tick
    return ms(scalp.auftr(g.tc, dr, st, np.zeros(len(g))))
S["News 10:00"] = news(NT["N1000"], 10*60, 5, 3)
S["FOMC 14:00"] = news(NT["FOMC"], 14*60, 15, 0)
# 5 Fibonacci 30m NY mit 4h-Trend (Limit-Einstieg)
K30 = lib.kerzen(d, 30); A30 = lib.atr(K30, 14); TR240 = strat2.trend_htf(d, 240)
S["Fibonacci 30m"] = ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240))
# 6 EMA20-Kerze 30m (alter Chat): Kerze >= 1,8 ATR beruehrt EMA20, EMA 9>20>50, Stop 3 ATR, Ziel 1R
k = K30.copy(); a48 = tr_atr(k, 48)
e9, e20, e50 = (k.c.ewm(span=n, adjust=False).mean() for n in (9, 20, 50))
gr = (k.h - k.l) >= 1.8 * a48; be = (k.l <= e20) & (k.h >= e20)
sl_ = gr & be & (k.c > k.o) & (e9 > e20) & (e20 > e50); ss_ = gr & be & (k.c < k.o) & (e9 < e20) & (e20 < e50)
x = pd.concat([k[sl_].assign(dir=1, st=3 * a48[sl_]), k[ss_].assign(dir=-1, st=3 * a48[ss_])])
S["EMA20-Kerze 30m"] = ms(scalp.auftr(x.tc, x.dir, x.st, x.st))
# 7 Donchian NY-Nachmittag 60m (alter Chat): Ausbruch 20, EMA 50>200, 12-17 Uhr, Stop 2 ATR, Ziel 2R
k = lib.kerzen(d, 60); a24 = tr_atr(k, 24); eF = k.c.ewm(span=50, adjust=False).mean(); eL = k.c.ewm(span=200, adjust=False).mean()
dcH = k.h.rolling(20).max().shift(1); dcL = k.l.rolling(20).min().shift(1); fe = (k.nymin >= 12*60) & (k.nymin < 17*60)
sl_ = fe & (k.c > dcH) & (k.c > eF) & (eF > eL); ss_ = fe & (k.c < dcL) & (k.c < eF) & (eF < eL)
x = pd.concat([k[sl_].assign(dir=1, st=2 * a24[sl_]), k[ss_].assign(dir=-1, st=2 * a24[ss_])])
S["Donchian NY 60m"] = ms(scalp.auftr(x.tc, x.dir, x.st, 2 * x.st))

# ---- Einzel-Backtests -> Einstiegsereignisse
EV = []; einzel = []
for nr, (name, a) in enumerate(S.items()):
    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
    r = tr.R; y = tr.t_ein < GRENZE
    einzel.append(dict(strategie=name, n=len(tr), proMon=len(tr)/60, wr=np.mean(r > 0), pf=scalp.pf(r), IS=scalp.pf(r[y]), OOS=scalp.pf(r[~y]),
                       sumR=r.sum(), L=(tr.dir == 1).sum(), S=(tr.dir == -1).sum()))
    EV.append(pd.DataFrame({"j": np.searchsorted(T, tr.t_ein.to_numpy().astype(np.int64)), "ein": tr.ein.to_numpy(), "dir": tr.dir.to_numpy(),
                            "stop": tr.stop.to_numpy(), "ziel": tr.ziel.to_numpy(), "s": nr}))
E = pd.concat(EV).sort_values(["j", "s"]).reset_index(drop=True)
NAMEN = list(S)
ein_df = pd.DataFrame(einzel)

@njit(cache=True)
def sim(O, H, L, T, p_net, p_atr, frei, ej, eein, edir, estop, eziel, es, prio, aktiv, korb, lab, slatr, vorrang, tick, pv, fee):
    n = len(O); pos = 0; cur = -1; ein = 0.0; stp = 0.0; tp = 0.0; risk = 0.0; sperr = -99.0; t0 = 0; p = 0; ne = len(ej)
    out = []
    for j in range(n):
        w = 0
        if korb and frei[j] and not np.isnan(p_atr[j]) and p_net[j] >= lab: w = 1
        if p_net[j] != sperr: sperr = -99.0
        # bestes Ereignis dieser Minute
        while p < ne and ej[p] < j: p += 1
        best = -1; q = p
        while q < ne and ej[q] == j:
            if aktiv[es[q]] and (best < 0 or prio[es[q]] < prio[es[best]]): best = q
            q += 1
        # Ausstieg zur Eroeffnung
        if pos != 0:
            raus = (not frei[j]) or (cur == 99 and w != pos)
            if best >= 0 and frei[j] and (cur == 99 or (vorrang and prio[es[best]] < prio[cur])): raus = True
            if raus:
                px = O[j] - pos * tick
                out.append((t0, T[j], cur, pos, ((px - ein) * pos * pv - fee) / (risk * pv))); pos = 0
        # Einstieg
        if pos == 0 and frei[j]:
            if best >= 0:
                pos = edir[best]; cur = es[best]; ein = eein[best]; risk = estop[best]
                stp = ein - pos * risk; tp = ein + pos * eziel[best] if eziel[best] > 0 else 1e12 * pos; t0 = T[j]
            elif w != 0 and sperr == -99.0:
                pos = w; cur = 99; ein = O[j] + pos * tick; risk = slatr * p_atr[j]
                stp = ein - pos * risk; tp = 1e12 * pos; t0 = T[j]
        # Stop / Ziel
        if pos != 0:
            if (pos > 0 and L[j] <= stp) or (pos < 0 and H[j] >= stp):
                px = min(O[j], stp) - tick if pos > 0 else max(O[j], stp) + tick
                out.append((t0, T[j], cur, pos, ((px - ein) * pos * pv - fee) / (risk * pv)))
                if cur == 99: sperr = p_net[j]
                pos = 0
            elif (pos > 0 and H[j] >= tp + tick) or (pos < 0 and L[j] <= tp - tick):
                out.append((t0, T[j], cur, pos, ((tp - ein) * pos * pv - fee) / (risk * pv))); pos = 0
    return out

def kombi(aktiv_namen, korb=True, vorrang=True, prio_liste=None):
    prio = np.array([prio_liste.index(nm) if nm in prio_liste else 50 for nm in NAMEN], np.int64)
    aktiv = np.array([nm in aktiv_namen for nm in NAMEN])
    r = np.array(sim(O, H, L, T, p_net, p_atr, frei, E.j.to_numpy(np.int64), E.ein.to_numpy(), E.dir.to_numpy(np.int64),
                     E.stop.to_numpy(), E.ziel.to_numpy(), E.s.to_numpy(np.int64), prio, aktiv, korb, 5.0, 3.0, vorrang, tick, pv, 1.24))
    if len(r) == 0: return None
    return pd.DataFrame(r, columns=["t0", "t1", "s", "dir", "R"])

def kennz(tr, teil=None):
    if teil == "IS": tr = tr[tr.t0 < GRENZE]
    elif teil == "OOS": tr = tr[tr.t0 >= GRENZE]
    R = tr.R.to_numpy(); eq = np.cumsum(R); dd = (np.maximum.accumulate(eq) - eq).max() if len(R) else 0
    return dict(n=len(R), pf=scalp.pf(R), sumR=R.sum(), dd=dd, rdd=R.sum() / dd if dd > 0 else np.nan)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); f = lambda v: f"{v:.2f}"
    print("EINZELN (je Strategie allein):"); print(ein_df.sort_values("IS", ascending=False).to_string(index=False, float_format=f))
    # Prioritaet nach IS-PF (nur Daten bis 2023, kein Blick in die Zukunft)
    PR = list(ein_df.sort_values("IS", ascending=False).strategie)
    print("\nPrioritaet (IS-PF):", PR)
    rows = []
    def zeile(name, tr):
        g, i, o = kennz(tr), kennz(tr, "IS"), kennz(tr, "OOS"); y = pd.to_datetime(tr.t0, unit="s").dt.year
        rows.append(dict(kombi=name, n=g["n"], pf=g["pf"], sumR=g["sumR"], maxDD=g["dd"], R_DD=g["rdd"], IS_pf=i["pf"], OOS_pf=o["pf"],
                         **{str(j): tr.R[y == j].sum() for j in range(2021, 2027)}))
    zeile("nur Korb", kombi([], True, True, PR))
    zeile("Korb + COMEX (bisher)", kombi(["COMEX-Ausbruch"], True, True, PR))
    for korb, vr in itertools.product((True, False), (True, False)):
        zeile(f"ALLE {'+Korb' if korb else 'ohne Korb'} {'Vorrang' if vr else 'wer zuerst'}", kombi(NAMEN, korb, vr, PR))
    # Vorwaerts-Auswahl NUR auf IS (2021-2023): Strategie rein, wenn IS-Rendite/Drawdown steigt
    for korb in (True, False):
        gew = []; bester = kennz(kombi(gew, korb, True, PR), "IS")["rdd"] if korb else -9
        while True:
            kand = [(kennz(kombi(gew + [nm], korb, True, PR), "IS")["rdd"], nm) for nm in NAMEN if nm not in gew]
            if not kand: break
            wert, nm = max(kand)
            if wert <= bester: break
            gew.append(nm); bester = wert
        zeile(f"IS-Auswahl {'+Korb' if korb else 'ohne Korb'}: " + ", ".join(gew), kombi(gew, korb, True, PR))
    e = pd.DataFrame(rows)
    print("\nKOMBINATIONEN (1 Trade gleichzeitig, R je Jahr):"); print(e.to_string(index=False, float_format=f))
    tr = kombi(NAMEN, True, True, PR)
    tr["name"] = [NAMEN[int(s)] if s < 50 else "Korb" for s in tr.s]
    print("\nALLE+Korb Vorrang, je Strategie:"); print(tr.groupby("name").R.agg(n="size", sumR="sum", pf=lambda r: scalp.pf(r.to_numpy())).round(2).to_string())
    e.to_pickle("alle_ergeb.pkl"); ein_df.to_pickle("alle_einzel.pkl")
