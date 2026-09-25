# Runde 60b: wie r60, aber neue Bots nur, wenn sie auch 2021-24 PF >= 1,1 hatten (nicht nur im neuen Regime).
# Runde 60: Neue Daten (2025-09/2026): 15-Zeit-Bot-Paket pruefen, neue Kandidaten aus dem Pool (Auswahl 2025, Pruefung 2026),
# IFVG-Varianten ab 2025, Pakete in Prop-Kette (Konto platzt -> naechstes Eval) und Pipeline (jeden Monat neues Konto).
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import scalp
src = open("nacht/r52.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt, lib
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")])
src = open("nacht/r56b.py").read(); exec(src[src.index("def trades"):src.index("KAND = ")])
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp(); T26 = pd.Timestamp("2026-01-01", tz="UTC").timestamp()
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 200); F = lambda v: f"{v:.2f}"
def kz(g):
    a = g[(g.t_aus >= T25) & (g.t_aus < T26)].R.to_numpy(); b = g[g.t_aus >= T26].R.to_numpy(); v = g[g.t_aus < T25].R.to_numpy()
    return dict(n25=len(a), pf25=scalp.pf(a), n26=len(b), pf26=scalp.pf(b), R_25_26=a.sum() + b.sum(), pf_21_24=scalp.pf(v))
# ---- 1) die 15 Bots auf neuen Daten
print("== 1) 15-Bot-Paket: jeder Bot 2025 / 2026 (und 2021-24 zum Vergleich)")
print(pd.DataFrame([dict(bot=k[2], m=k[0], **kz(pd.concat(v))) for k, v in B15.items()]).to_string(index=False, float_format=F))
# ---- 2) neue Kandidaten aus dem Pool: Auswahl 2025, Pruefung 2026
rows = [dict(m=m, name=nm, **kz(g)) for (m, nm), g in C.groupby(["m", "name"])]
P = pd.DataFrame(rows); P["basis"] = P.name.str.split(" ").str[0]
im_paket = {k[2] for k in B15}
N = P[(P.n25 >= 12) & (P.pf25 >= 1.5) & (P.n26 >= 8) & (P.pf26 >= 1.3)].sort_values("R_25_26", ascending=False)
print(f"\n== 2) Pool: {len(P)} Varianten; 2025 PF >= 1,5 UND 2026 PF >= 1,3: {len(N)}")
BELEGT = {("MGC", "asien20_30"), ("MGC", "asien18_60"), ("MGC", "london03_15"), ("MGC", "crabel"), ("MGC", "comex0820_15"), ("MGC", "gold-ib"),
          ("ES", "nyse0930_5"), ("ES", "nyse0930_15"), ("MNQ", "london03_30"), ("MNQ", "MNQ-IB"), ("MNQ", "S5"),
          ("MCL", "asien18_60"), ("MCL", "nyse0930_5"), ("MCL", "S4"), ("MCL", "nyse0930_15")}
N1 = N[~N.apply(lambda r: (r.m, r.basis) in BELEGT, axis=1)].groupby(["m", "basis"]).head(1)   # nur Sessions, die das Paket noch nicht handelt
print(N1.head(20).to_string(index=False, float_format=F))
# ---- 3) IFVG ab 2025
IF = {("MNQ", "IFVG", "IFVG MNQ 15m Short"): ("MNQ", 15, 3, False, 0, 1440, 1.0, "K", -1, 0.57),
      ("MGC", "IFVG", "IFVG Gold 15m Long"): ("MGC", 15, 3, True, 0, 1440, 0, "", 1, 0.75)}
IFT = {k: [trades(*a)[["t_ein", "t_aus", "R", "stop"]].assign(p=0)] for k, a in IF.items()}
# MNQ 1m London Long mit 60m-EMA20
d = markt.lade("MNQ").reset_index(drop=True); tick, pv = markt.SPEC["MNQ"]
SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
o, h, l, c = (d[x].to_numpy(float) for x in "ohlc"); tcl = d.t.to_numpy(np.int64) + 60; nym = d.nymin.to_numpy()
k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e20 = k6.c.ewm(span=20, adjust=False).mean().to_numpy()
ix = np.searchsorted(k6.tz.to_numpy(), tcl, side="right") - 1; tr60 = np.sign(k6.c.to_numpy()[ix] - e20[ix])
s = np.array(signale(o, h, l, c, 3, True)); j = s[:, 0].astype(int); dr = s[:, 1].astype(int); st = np.abs(c[j] - s[:, 2]) + tick
mk = (st >= 4 * tick) & (nym[j] >= 180) & (nym[j] < 480) & (dr == 1) & (tr60[j] == 1)
a = pd.DataFrame({"t": tcl[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": 2 * st[mk], "bis": 0})
IFT[("MNQ", "IFVG", "IFVG MNQ 1m London Long 60m-Trend")] = [lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)[["t_ein", "t_aus", "R", "stop"]].assign(p=0)]
print("\n== 3) IFVG-Varianten"); print(pd.DataFrame([dict(bot=k[2], **kz(v[0])) for k, v in IFT.items()]).to_string(index=False, float_format=F))
# ---- 4) Pakete
NEU = {(r.m, "neu", r.name): [C[(C.m == r.m) & (C.name == r.name)][["t_ein", "t_aus", "R", "stop"]].assign(p=0)] for r in N1[N1.pf_21_24 >= 1.1].groupby("m").head(2).head(5).itertuples()}
print("\n== neue robuste Bots:", [k[2] + " (" + k[0] + ")" for k in NEU])
def days(bots):
    T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    TR = pd.concat(T_).sort_values("t_aus"); TR = TR[TR.t_aus >= T25]; TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {dd: g for dd, g in TR.groupby("tag")}
    idx = [t for t in tage_idx if t >= pd.Timestamp("2025-01-01")]
    return [(dd, grp[dd][["R", "stop", "pv"]].to_numpy() if dd in grp else np.zeros((0, 3))) for dd in idx], len(TR) / 20.8
def konto_kette(D, i, pol, firma):     # ab Tag i: Eval, dann Funded; gibt (Status, Endtag, Auszahlungen)
    kons = 0.5 if firma == "Lucid" else 0.3; bal = hoch = best = 0.0
    while i < len(D):
        room = bal - min(hoch - 2000, 0.0); tp = pnl(D[i][1], pol["eval"](bal, room)).sum(); bal += tp; best = max(best, tp); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): return "Eval geplatzt", i, []
        if bal >= 3000 and best <= kons * bal: break
        i += 1
    else: return "Eval offen", i, []
    ev = []; bal = hoch = 0.0; gt = 0; i += 1
    while i < len(D):
        room = bal - min(hoch - 2000, 0.0); tp = pnl(D[i][1], pol["fund"](bal, room)).sum(); bal += tp; hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): return "Funded geplatzt", i, ev
        if firma == "Lucid":
            gt += tp >= 150
            if gt >= 5 and bal >= 1000: b = min(0.5 * bal, 2000); ev.append((i, 0.9 * b)); bal -= b; hoch = bal; gt = 0
        elif bal - 2100 >= 500: b = bal - 2100; ev.append((i, 0.9 * b)); bal -= b; hoch -= b
        i += 1
    return "Funded laeuft", i, ev
def kette(D, pol, firma):
    i = 0; evals = 0; ev = []
    while i < len(D):
        evals += 1; st_, i, e = konto_kette(D, i, pol, firma); ev += e; i += 1
    return evals, ev
def pipeline(D, pol, firma, maxk=5):   # jeden Monat (21 Handelstage) ein neues Konto, max. maxk gleichzeitig
    aktiv = []; ev = []; gekauft = 0
    for s in range(0, len(D), 21):
        aktiv = [e for e in aktiv if e > s]
        if len(aktiv) < maxk:
            st_, ende, e = konto_kette(D, s, pol, firma); gekauft += 1; ev += e; aktiv.append(ende if st_ in ("Eval geplatzt", "Funded geplatzt") else 10 ** 9)
    mon = pd.Series(0.0, index=range(len(D) // 21 + 1))
    for k, b in ev: mon[k // 21] += b
    return gekauft, mon
PAK = {"15 Zeit-Bots": B15, "15 Zeit-Bots + neue robuste": {**B15, **NEU}, "15 Zeit-Bots + neue robuste + 3 IFVG": {**B15, **NEU, **IFT}}
PAK_ALT = {"15 Zeit-Bots": B15, "15 Zeit-Bots + 3 IFVG": {**B15, **IFT}, "15 Zeit-Bots + neue 2025": {**B15, **NEU},
       "15 Zeit-Bots + 3 IFVG + neue 2025": {**B15, **IFT, **NEU}, "nur 3 IFVG": IFT, "nur neue 2025": NEU}
out = []
for pn, bots in PAK.items():
    D, trm = days(bots)
    for poln in ("dynamisch 15 % / 8 %", "dynamisch 20 % / 12 %"):
        pol = POL.get(poln) or dict(eval=dyn(0.20, 100, 500), fund=dyn(0.12, 100, 500))
        for firma in ("Lucid", "MFFU"):
            ev_n, ev = kette(D, pol, firma); gk, mon = pipeline(D, pol, firma)
            out.append(dict(paket=pn, tr_mon=trm, risiko=poln[11:], firma=firma, kette_evals=ev_n, kette_payouts=len(ev), kette_usd=sum(b for _, b in ev),
                            erste_payout_monat=(ev[0][0] // 21 + 1) if ev else np.nan, pipe_konten=gk, pipe_usd=mon.sum(),
                            pipe_monate_mit_payout=f"{(mon > 0).sum()}/{len(mon)}"))
    print(pn, flush=True)
print("\n== 4) Pakete 2025-09/2026 (Kette = 1 Konto nach dem anderen; Pipeline = jeden Monat 1 neues Konto, max. 5)")
print(pd.DataFrame(out).to_string(index=False, float_format=lambda v: f"{v:,.0f}" if abs(v) >= 100 else f"{v:.1f}"))
