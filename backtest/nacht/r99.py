# Runde 99: Monatswende-Effekt (Turn of the Month) MES/MNQ: Robustheit (Tagesdefinition, Zeitfenster, Stop) und Paket-Test (ehrliche 9 / alle 17, Lucid).
# Trade: Long Open 09:30 -> Close 15:59 an TOM-Tagen; Stop = k x Tagesspanne-Schnitt (14 Tage, nur Vortage) -> R = Ergebnis / Stop.
import sys, io, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import markt, scalp
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01"))
def tom_trades(m, vorn=3, hinten=1, von=570, bis=960, kstop=1.0):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); nm = d.nymin.to_numpy()
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = (tg.H - tg.L).rolling(14).mean().shift()
    kal = (pd.to_datetime(d.groupby("tag").t.first(), unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None)
    k = kal.reset_index(); k.columns = ["tag", "datum"]; k["ym"] = k.datum.dt.to_period("M"); k["v"] = k.groupby("ym").cumcount(); k["h"] = k.groupby("ym").cumcount(ascending=False)
    tom = set(k[(k.v < vorn) | (k.h < hinten)].tag)
    x = d[(nm >= von) & (nm < bis) & d.tag.isin(tom)]; out = []
    for tg_, g in x.groupby("tag"):
        if tg_ not in rng.index or not np.isfinite(rng[tg_]): continue
        o = g.o.to_numpy(); h = g.h.to_numpy(); l = g.l.to_numpy(); c = g.c.to_numpy(); t = g.t.to_numpy(); sd = kstop * rng[tg_]
        ein = o[0] + tick; stop = ein - sd; aus = c[-1] - tick; ta = t[-1] + 60
        hit = np.flatnonzero(l <= stop)
        if len(hit): aus = min(o[hit[0]], stop) - tick; ta = t[hit[0]] + 60
        out.append((t[0], ta, ((aus - ein) * pv - 1.24) / (sd * pv), sd))
    return pd.DataFrame(out, columns=["t_ein", "t_aus", "R", "stop"])
print("== Robustheit (PF 2021-23 | 01/24-06/25 | Test)")
for m in ("MNQ", "ES"):
    for vorn, hinten in ((3, 1), (2, 1), (4, 1), (3, 0), (0, 1), (3, 2)):
        for kstop in (0.5, 1.0):
            g = pd.DataFrame(tom_trades(m, vorn, hinten, kstop=kstop)); R = g.R.to_numpy(); t = g.t_aus.to_numpy()
            P = [scalp.pf(R[p]) for p in ((t < T24), (t >= T24) & (t < T257), (t >= T257))]
            print(f"  {m} erste {vorn} + letzte {hinten} Tage, Stop {kstop:g}x Spanne: n {len(R)} | PF {scalp.pf(R):.2f} | {P[0]:.2f} | {P[1]:.2f} | {P[2]:.2f}", flush=True)
B = pickle.load(open("nacht/r92_bots.pkl", "rb"))
EH = ["Gold Asien 20:00 (Paket)", "Gold London 03:00 (Paket)", "Gold Crabel (Paket)", "MES NYSE 15m", "MNQ-IB Wochen-VA", "Oel Asien 18:00 60m", "Oel NYSE 5m ruhig", "Oel Stretch", "Oel NYSE 15m ruhig"]
G24 = np.searchsorted(pd.DatetimeIndex(tage_idx), pd.Timestamp("2024-01-01")); pol = POL["dynamisch 15 % / 8 %"]
TOM = {"MNQ": tom_trades("MNQ"), "ES": tom_trades("ES")}
def paket(namen, extra):
    S = {}
    for k, g in B.items():
        if namen is None or k[2] in namen: S.setdefault(k[0], []).append(g[["t_ein", "t_aus", "R", "stop"]])
    for m_, g in extra.items(): S.setdefault(m_, []).append(g)
    return S
def bewerte(name, SEL):
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SEL.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    tot = sum(tage_usd(blocke(v), m_) for m_, v in SEL.items())
    for per, sl in (("ab 2024", slice(G24, None)), ("2021-26", slice(None))):
        globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx][sl]
        ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, "Lucid", eval_max=150, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res])
        erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        print(f"{name:44s} {per:8s} | t 21-23 {tstat(tot[:G24]):.2f} 24-26 {tstat(tot[G24:]):.2f} | Lucid {(st == 'bestanden').mean():.0%} bestanden, {(st == 'geplatzt').mean():.0%} geplatzt, "
              f"1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f}, Ø {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $", flush=True)
print("\n== Paket-Test")
for bn, bb in (("ehrliche 9", EH), ("alle 17", None)):
    bewerte(bn, paket(bb, {}))
    bewerte(bn + " + TOM MNQ", paket(bb, {"MNQ": TOM["MNQ"]}))
    bewerte(bn + " + TOM MNQ + MES", paket(bb, TOM))
