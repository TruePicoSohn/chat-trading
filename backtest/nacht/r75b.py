# Runde 75b: robuste Daytrading-Kombis aus "alles mit allem" (r75) zum 26er-Paket dazu - gierig, ganzer Zeitraum.
# (Vorlage 70b:) robuste Scalps (r70) zum 26-Bot-Paket dazunehmen - gierig, ganzer Zeitraum, 1 Trade je Symbol. Prop-Vergleich.
import sys, io, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r67e.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
SC = {}
for _m in ('MGC', 'MNQ', 'ES', 'MCL'): SC.update(pickle.load(open(f'nacht/r75_{_m}_day_tr.pkl', 'rb')))
import scalp as _s
SC = {k: v for k, v in SC.items() if _s.pf(v.R.to_numpy()) >= 1.3}
print("Kandidaten", len(SC))
T26 = paket(9); NT = len(alle_tage)
def tage_usd(df, m_):
    st = df.stop.to_numpy(); q = np.clip(np.floor(150 / (st * PVx[m_])), 1, 10); tg = pd.Series(datum(df.t_aus)).map(TAGPOS).to_numpy(); ok = ~pd.isna(tg)
    return np.bincount(tg[ok].astype(int), (q * df.R.to_numpy() * st * PVx[m_])[ok], minlength=NT)
def blocke(listen):
    x = pd.concat([l.assign(p=i) for i, l in enumerate(listen)]).sort_values(["t_ein", "p"]); frei = 0; keep = []
    for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
    return x[np.array(keep)][["t_ein", "t_aus", "R", "stop"]]
BASE = {m_: T26[T26.m == m_][["t_ein", "t_aus", "R", "stop"]] for m_ in ("MGC", "ES", "MNQ", "MCL")}
SEL = {m_: [BASE[m_]] for m_ in BASE}; DT = {m_: tage_usd(BASE[m_], m_) for m_ in BASE}
def tstat(x): return x.mean() / x.std() * np.sqrt(len(x))
kand = [(k, v.dropna()) for k, v in SC.items()]; genutzt = set(); log = []
print("Basis 26 Bots: t", round(tstat(sum(DT.values())), 2), "usd", round(sum(DT.values()).sum()), flush=True)
for schritt in range(15):
    ges = sum(DT.values()); best = (tstat(ges) + 0.1, None, None, None)
    for k, v in kand:
        base_sig = " | ".join(k[1].split(" | ")[:2])
        if (k[0], base_sig) in genutzt: continue
        neu = blocke(SEL[k[0]] + [v]); dn = tage_usd(neu, k[0]); ts_ = tstat(ges - DT[k[0]] + dn)
        if ts_ > best[0]: best = (ts_, k, v, dn)
    if best[1] is None: break
    k = best[1]; SEL[k[0]].append(best[2]); DT[k[0]] = best[3]; genutzt.add((k[0], " | ".join(k[1].split(" | ")[:2])))
    log.append((schritt + 1, k[0], k[1], round(best[0], 2), round(sum(DT.values()).sum())))
    print(log[-1], flush=True)
pol = POL["dynamisch 15 % / 8 %"]
def prop(name, SELx):
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SELx.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    for firma in ("Lucid", "MFFU"):
        ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res]); erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        ev_n, ev = kette(DAYS, pol, firma); mon = pd.Series([b for _, b in ev], index=[DAYS[k][0].to_period("M") for k, _ in ev]).groupby(level=0).sum()
        alle = pd.period_range(DAYS[0][0].to_period("M"), DAYS[-1][0].to_period("M"), freq="M"); mon = mon.reindex(alle, fill_value=0).iloc[4:]
        print(f"{name:28s} {firma:5s} | Tr/Mon {len(TR) / 60:.1f} | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste):.0f} "
              f"| Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | 1 Konto 2021-26 {sum(b for _, b in ev):,.0f} $, Monate mit Payout {(mon > 0).sum()}/{len(mon)}", flush=True)
prop("26 Bots", {m_: [BASE[m_]] for m_ in BASE})
prop(f"26 Bots + {len(log)} neue", SEL)
