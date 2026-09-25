# Runde 61: blockieren lange Trades (bis Tagesschluss) spaetere Signale? 1 Trade je Symbol (Broker-Netting).
# Varianten: V0 wie bisher (neues Signal wird ausgelassen) | max. Haltedauer H min (dann Markt raus, Platz frei)
# | "Ersetzen": neues Signal schliesst den offenen Trade und steigt neu ein | "Ersetzen nur im Gewinn" (sonst neues Signal auslassen).
# 20 Bots (15 + 5 neue), Zeitraum 5 Jahre und 2025-09/2026.
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r60b.py").read(); src = src[:src.index("out = []")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt, scalp
B38 = pd.read_pickle("nacht/r38_tr.pkl")
LK = {(r.m, int(r.t_ein)): (int(r.dir), float(r.ein)) for r in B38[["m", "t_ein", "dir", "ein"]].itertuples()}
BOTS = {**B15, **NEU}
DAT = {}
def preise(m):
    if m not in DAT:
        d = markt.lade(m).reset_index(drop=True); DAT[m] = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy())
    return DAT[m]
def mit_richtung(m, g):
    tick, pv = markt.SPEC[m]; t, o, h, l = preise(m); fee = 1.24
    dr = np.zeros(len(g), int); ein = np.zeros(len(g))
    for k, (te, ta, R, st) in enumerate(zip(g.t_ein.to_numpy(np.int64), g.t_aus.to_numpy(np.int64), g.R.to_numpy(), g.stop.to_numpy())):
        if (m, int(te)) in LK: dr[k], ein[k] = LK[(m, int(te))]; continue
        i = np.searchsorted(t, te); j = min(np.searchsorted(t, ta), len(t) - 1); best = None
        for d in (1, -1):
            f = o[i] + d * tick; ex = f + d * (R * st + fee / pv)
            fehl = max(0.0, l[j] - 2 * tick - ex, ex - h[j] - 2 * tick)
            if best is None or fehl < best[0]: best = (fehl, d, f)
        dr[k], ein[k] = best[1], best[2]
    return g.assign(dir=dr, ein=ein)
def kurs_raus(m, zeit, d):      # Markt-Ausstieg zum Start der Kerze ab 'zeit' (1 Tick Schlupf)
    tick, _ = markt.SPEC[m]; t, o, _, _ = preise(m); i = min(np.searchsorted(t, zeit), len(t) - 1); return o[i] - d * tick
def r_von(m, ein, aus, d, st):
    tick, pv = markt.SPEC[m]; return ((aus - ein) * d * pv - 1.24) / (st * pv)
ROH = {}
for m in {k[0] for k in BOTS}:
    x = pd.concat([pd.concat(v).assign(p=i) for i, (k, v) in enumerate(BOTS.items()) if k[0] == m]).sort_values(["t_ein", "p"]).reset_index(drop=True)
    ROH[m] = mit_richtung(m, x); print(m, len(x), flush=True)
def variante(m, x, modus, H=None):
    out = []; offen = None
    for r in x.itertuples():
        if offen is not None and r.t_ein >= offen["t_aus"]: out.append(offen); offen = None
        if offen is not None:
            if modus == "ersetzen" or (modus == "ersetzen_gewinn" and (kurs_raus(m, r.t_ein, offen["dir"]) - offen["ein"]) * offen["dir"] > 0):
                aus = kurs_raus(m, r.t_ein, offen["dir"]); offen["R"] = r_von(m, offen["ein"], aus, offen["dir"], offen["stop"]); offen["t_aus"] = r.t_ein
                out.append(offen); offen = None
            else: continue
        offen = dict(t_ein=r.t_ein, t_aus=r.t_aus, R=r.R, stop=r.stop, dir=r.dir, ein=r.ein)
        if H is not None and offen["t_aus"] > r.t_ein + H * 60:
            tz = r.t_ein + H * 60; aus = kurs_raus(m, tz, r.dir); offen["R"] = r_von(m, r.ein, aus, r.dir, r.stop); offen["t_aus"] = tz
    if offen is not None: out.append(offen)
    return pd.DataFrame(out)
V = {"V0 wie bisher (Signal auslassen)": ("aus", None), "max. 60 min": ("aus", 60), "max. 120 min": ("aus", 120), "max. 240 min": ("aus", 240),
     "Ersetzen (neues Signal schliesst alten Trade)": ("ersetzen", None), "Ersetzen nur wenn alter Trade im Gewinn": ("ersetzen_gewinn", None)}
pol = POL["dynamisch 15 % / 8 %"]; rows = []
for vn, (mo, H) in V.items():
    TR = pd.concat([variante(m, ROH[m], mo, H).assign(m=m) for m in ROH]).sort_values("t_aus")
    TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {dd: g for dd, g in TR.groupby("tag")}
    DAYS = [(dd, grp[dd][["R", "stop", "pv"]].to_numpy() if dd in grp else np.zeros((0, 3))) for dd in tage_idx]
    R = TR.R.to_numpy(); n25 = TR.t_aus >= T25
    usd = lambda mk: sum(pnl(grp_[1], 150).sum() for grp_ in [(0, TR[mk][["R", "stop", "pv"]].to_numpy())])
    res = [konto_ev(s, pol, "Lucid") for s in range(0, len(DAYS) - 500, 5)]; st_ = np.array([r[0] for r in res])
    D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
    ev_n, ev = kette(D25, pol, "Lucid")
    rows.append(dict(variante=vn, trades_mon=len(TR) / 60, pf_5j=scalp.pf(R), usd_5j_150=usd(np.ones(len(TR), bool)), pf_25_26=scalp.pf(R[n25.to_numpy()]),
                     usd_25_26_150=usd(n25.to_numpy()), lucid_5j_bestanden=(st_ == "bestanden").mean(), lucid_5j_geplatzt=(st_ == "geplatzt").mean(),
                     lucid_5j_ausgezahlt=np.mean([sum(b for _, b in r[1]) for r in res]), kette25_evals=ev_n, kette25_payouts=len(ev), kette25_usd=sum(b for _, b in ev)))
    print(vn, flush=True)
pd.set_option("display.width", 260); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:,.2f}" if abs(v) < 100 else f"{v:,.0f}"))
