# Runde 66: Paket mit Indikator-Ausstieg + Stop-Treppe (r66a) - Vorauswahl nach PF, dann Prop 5 Jahre + ab 2025.
# (Vorlage 65:) Paket mit KLEINEREN Zielen fuer alle Ausbruch-Bots (0,5-1,5R, 1/4-1/3 Tages-ATR, naechstes Niveau) - Prop 5 Jahre + ab 2025.
# (Vorlage 63c:) bisheriges Paket (15 + 2x US 10:00), Ausbruch-Bots mit anderem Ausstieg (bis Schluss / Ziel 1 Tages-ATR) - Prop 5 Jahre + ab 2025.
import sys, io, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r61.py").read(); src = src[:src.index("ROH = {}")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
TRS = pickle.load(open("nacht/r66_tr.pkl", "rb"))
us = {k: NEU[k] for k in NEU if "us1000" in k[2]}; ALT = {**B15, **us}
MAP = {"Gold Asien 20:00 (Paket)": ("MGC", "ORB Asien 20:00 30m", "T>=3", "ruhig", "3R (bisher)"), "Gold Asien 18:00 60m": ("MGC", "ORB Asien 18:00 60m", "T>=3", "unter Schnitt", "3R (bisher)"),
       "Gold London 03:00 (Paket)": ("MGC", "ORB London 03:00 15m", "T>=3", "ruhig", "3R (bisher)"), "Gold Crabel (Paket)": ("MGC", "Crabel Vortagesspanne", "T>=3", "ruhig", "2R"),
       "Gold COMEX (Paket)": ("MGC", "ORB COMEX 08:20 15m", "T>=3", "ruhig", "3R (bisher)"), "MES NYSE 5m": ("ES", "ORB NYSE 09:30 5m", "T>=3", "alle", "3R (bisher)"),
       "MES NYSE 15m": ("ES", "ORB NYSE 09:30 15m", "T>=3", "unter Schnitt", "3R (bisher)"), "MNQ London 30m": ("MNQ", "ORB London 03:00 30m", "T>=3", "unter Schnitt", "3R (bisher)"),
       "Oel Asien 18:00 60m": ("MCL", "ORB Asien 18:00 60m", "T>=3", "alle", "2R"), "Oel NYSE 5m ruhig": ("MCL", "ORB NYSE 09:30 5m", "T>=3", "ruhig", "3R (bisher)"),
       "Oel NYSE 15m ruhig": ("MCL", "ORB NYSE 09:30 15m", "T>=3", "ruhig", "2R"), "Oel Stretch": ("MCL", "Stretch", "T>=3", "ruhig", None)}
for k in us: MAP[k[2] + k[0]] = (k[0], "ORB US 10:00 15m", "T>=3" if k[0] == "MNQ" else "T>=2", "unter Schnitt" if k[0] == "MNQ" else "ruhig", "3R (bisher)")
def tausch(aus):   # aus: fester Ausstieg fuer alle Ausbruch-Bots, oder dict je Bot
    b = {}
    for k, v in ALT.items():
        key = k[2] if k[2] in MAP else k[2] + k[0]
        if key not in MAP: b[k] = v; continue
        m_, sn, tn, dn, orig = MAP[key]; a_ = aus.get(key, orig) if isinstance(aus, dict) else (orig if aus == "orig" else aus)
        if a_ is None or (m_, sn, tn, dn, a_) not in TRS: b[k] = v; continue
        b[k] = [TRS[(m_, sn, tn, dn, a_)].assign(p=0)]
    return b
pol = POL["dynamisch 15 % / 8 %"]; rows = []
VAR = sorted({k[4] for k in TRS})
vor = []
for z in VAR:
    bots = tausch(z); T_ = pd.concat([einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)])
    vor.append((z, scalp.pf(T_.R.to_numpy()), scalp.pf(T_[T_.t_aus < T25].R.to_numpy())))
vor = sorted(vor, key=lambda x: -x[2]); print("Vorauswahl (PF gesamt / PF 2021-24):"); [print(f"  {z:60s} {p:.2f} {pa:.2f}") for z, p, pa in vor]
LISTE = [("bisher (2R/3R, bis Tagesschluss)", ALT)] + [(z, tausch(z)) for z, _, _ in vor[:10]]
for vn, bots in LISTE:
    T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    TR = pd.concat(T_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
    for firma in ("Lucid", "MFFU"):
        ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res])
        erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]; ev_n, ev = kette(D25, pol, firma)
        rows.append(dict(variante=vn, firma=firma, tr_mon=len(TR) / 60, wr=(TR.R > 0).mean(), pf=scalp.pf(TR.R.to_numpy()), pf_25_26=scalp.pf(TR[TR.t_aus >= T25].R.to_numpy()),
                         bestanden=(st == "bestanden").mean(), geplatzt=(st == "geplatzt").mean(), erste_ausz_tag=np.median(erste), ausgezahlt_5j=np.mean([sum(b for _, b in r[1]) for r in res]),
                         ab25_payouts=len(ev), ab25_usd=sum(b for _, b in ev)))
    print(vn, flush=True)
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:,.0f}" if abs(v) >= 100 else f"{v:.2f}"))
