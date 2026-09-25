# Runde 47: "Bots" - jede gute Strategie als eigener Bot (eigene Position), alle parallel auf EINEM Prop-Konto (wie Webhooks).
# Ein Bot je Symbol (Tradovate verrechnet je Symbol). Alle Kombinationen, Prop-Simulation (Lucid / MFFU).
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp, markt
src = open("nacht/r43.py").read(); src = src[:src.index("V = {")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
IBVA = ibx[wva][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
A29 = pd.read_pickle("nacht/r29.pkl")
def a29(m, ses, crv, tmin, filt): return A29[(A29.m == m) & (A29.ses == ses) & (A29.crv == crv) & (A29.tmin == tmin) & (A29.filt == filt)][["t_ein", "t_aus", "R", "stop"]].assign(p=0)
# Gold-IB mit Vormonats-Value-Area
gib = B[(B.m == "MGC") & (B.strat == "S2 IB Limit, Ziel IB-Rand+50% (=75% ab Einstieg) (mit Groessenfilter)")].reset_index(drop=True)
Lg = pd.read_pickle("nacht/r40_levels_MGC.pkl"); dg = markt.lade("MGC").reset_index(drop=True)
jg = np.searchsorted(dg.t.to_numpy(), gib.t_ein.to_numpy(np.int64)) - 1; zg = Lg["Monat"].to_numpy()[jg]; cg_ = dg.c.to_numpy()[jg]
gva = np.where(gib.dir.to_numpy() == 1, cg_ > zg[:, 1], cg_ < zg[:, 2])
gap = B[(B.m == "MNQ") & (B.strat == "S5 Gap-Fill, Ziel Vortagesschluss, Stop 0,5x Luecke") & B.ruhig.astype(bool)]
BOTS = {  # name: (symbol, Liste von Trade-Tabellen - innerhalb des Bots hintereinander)
    "Gold ruhig":          ("MGC", G_ALT),
    "Gold-IB (Monats-VA)": ("MGC", [gib[gva][["t_ein", "t_aus", "R", "stop"]].assign(p=0)]),
    "MES NYSE 5m":         ("ES", [MES]),
    "MES NYSE 15m":        ("ES", [a29("ES", "nyse0930_15", 3, 3, "unter_schnitt")]),
    "MNQ-IB (Wochen-VA)":  ("MNQ", [IBVA]),
    "MNQ-IB (Trend)":      ("MNQ", [IBN]),
    "MNQ Gap-Fill":        ("MNQ", [gap[["t_ein", "t_aus", "R", "stop"]].assign(p=0)]),
    "MNQ London 30m":      ("MNQ", [a29("MNQ", "london03_30", 3, 3, "unter_schnitt")]),
    "Oel Crabel":          ("MCL", OEL)}
PVx = {"MGC": 10.0, "ES": 5.0, "MNQ": 2.0, "MCL": 100.0}
EIN = {k: einzeln(v[1]) for k, v in BOTS.items()}
for k, x in EIN.items():
    R = x.R.to_numpy(); y = pd.to_datetime(x.t_aus, unit="s").dt.year.to_numpy()
    print(f"{k:22s} {len(R):4d} Tr ({len(R)/60:4.1f}/Mon) WR {(R>0).mean():.2f} PF {scalp.pf(R):.2f} | 21-23 {scalp.pf(R[y<=2023]):.2f} 24-26 {scalp.pf(R[y>=2024]):.2f}", flush=True)
def usdb(x, m, risk):
    q = np.clip(np.floor(risk / (x.stop.to_numpy() * PVx[m])), 1, 10)
    return pd.DataFrame({"datum": datum(x.t_aus), "R": q * x.R.to_numpy() * x.stop.to_numpy() * PVx[m]})
WAHL = {"MGC": [None, "Gold ruhig", "Gold-IB (Monats-VA)"], "ES": [None, "MES NYSE 5m", "MES NYSE 15m"],
        "MNQ": [None, "MNQ-IB (Wochen-VA)", "MNQ-IB (Trend)", "MNQ Gap-Fill", "MNQ London 30m"], "MCL": [None, "Oel Crabel"]}
rows = []
for kombi in itertools.product(*WAHL.values()):
    bots = [b for b in kombi if b]
    if len(bots) < 2: continue
    for risk, firma in itertools.product((250, 350, 500), ("Lucid", "MFFU")):
        t = pd.concat([usdb(EIN[b], BOTS[b][0], risk) for b in bots]); tv = tage(t); s = sim_hyb(tv, tv, firma)
        rows.append(dict(bots=" + ".join(bots), n_bots=len(bots), risiko_je_bot=risk, firma=firma, tr_mon=len(t) / 60, wr=(t.R > 0).mean(), usd_mon=tv.sum() / 60,
                         **{k: s[k] for k in ("bestanden", "geplatzt", "tage", "erste_ausz_ab_start", "funded_platzt", "je_konto")}))
e = pd.DataFrame(rows); e.to_pickle("nacht/r47.pkl"); pd.set_option("display.width", 280); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 90)
f = lambda v: f"{v:.2f}"
for firma in ("Lucid", "MFFU"):
    x = e[(e.firma == firma) & (e.geplatzt <= 0.10)]
    print(f"\n== {firma}: schnellste 1. Auszahlung (geplatzt <= 10 %)"); print(x.sort_values("erste_ausz_ab_start").head(12).drop(columns="firma").to_string(index=False, float_format=f))
    print(f"\n== {firma}: meiste Auszahlung je Konto (geplatzt <= 10 %)"); print(x.sort_values("je_konto", ascending=False).head(12).drop(columns="firma").to_string(index=False, float_format=f))
