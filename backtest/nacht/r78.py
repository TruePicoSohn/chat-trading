# Runde 78: sauberer Paketaufbau nach dem Zufalls-Kontrolltest. Strenge Regel (Zufallsanteil ~13 %): PF >= 1,3, JEDES Jahr 2022-2025 PF >= 1,2, >= 300 Trades.
# 1) die 9 neuen Bots des 26er-Pakets nach dieser Regel pruefen  2) Grundpaket (17 Bots) + gierige Ergaenzung nur aus strengen Kandidaten (r75 + r77)
# 3) Kontrolle: dieselbe Ergaenzung aus Muenzwurf-Kandidaten (r75 ZUFALL). Rollover-korrigierte Daten.
import sys, io, contextlib, pickle, glob, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r67e.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
JG = np.array([pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() for y in range(2021, 2028)])
def streng(df, pfmin=1.3, jmin=1.2, nmin=300):
    R = df.R.to_numpy(); y = np.searchsorted(JG, df.t_aus.to_numpy(), side="right") + 2020
    jp = [scalp.pf(R[y == j]) if (y == j).sum() >= 5 else 0 for j in (2022, 2023, 2024, 2025)]
    return len(R) >= nmin and scalp.pf(R) >= pfmin and min(jp) >= jmin, round(scalp.pf(R), 2), round(min(jp), 2), len(R)
print("== 1) die 9 neuen Bots des 26er-Pakets nach strenger Regel (PF >= 1,3, jedes Jahr >= 1,2, >= 300 Trades)")
for m_, v in S_.items():
    for i in v[1:]:
        cd = CAND[i]; ok, pf, pm, n = streng(pd.DataFrame({"R": cd["R"], "t_aus": cd["ta"]}))
        print(f"   {'OK ' if ok else 'NEIN'} {m_:4s} {cd['basis'][:75]:75s} PF {pf} | schwaechstes Jahr {pm} | {n} Trades")
NT = len(alle_tage)
def tage_usd(df, m_):
    st = df.stop.to_numpy(); q = np.clip(np.floor(150 / (st * PVx[m_])), 1, 10); tg = pd.Series(datum(df.t_aus)).map(TAGPOS).to_numpy(); ok = ~pd.isna(tg)
    return np.bincount(tg[ok].astype(int), (q * df.R.to_numpy() * st * PVx[m_])[ok], minlength=NT)
def blocke(listen):
    x = pd.concat([l.assign(p=i) for i, l in enumerate(listen)]).sort_values(["t_ein", "p"]); frei = 0; keep = []
    for t0, t1 in zip(x.t_ein.to_numpy(), x.t_aus.to_numpy()): keep.append(t0 >= frei); frei = t1 if t0 >= frei else frei
    return x[np.array(keep)][["t_ein", "t_aus", "R", "stop"]]
def tstat(x):
    sd = x.std(); return x.mean() / sd * np.sqrt(len(x)) if sd > 0 else 0.0
T17 = paket(0)
BASE = {m_: T17[T17.m == m_][["t_ein", "t_aus", "R", "stop"]] for m_ in ("MGC", "ES", "MNQ", "MCL")}
def lade_kand(muster):
    SC = {}
    for f in glob.glob(muster): SC.update(pickle.load(open(f, "rb")))
    return [(k, v.dropna()) for k, v in SC.items() if streng(v.dropna())[0]]
def gierig(kand, name):
    SEL = {m_: [BASE[m_]] for m_ in BASE}; DT = {m_: tage_usd(BASE[m_], m_) for m_ in BASE}; genutzt = set(); log = []
    t0 = tstat(sum(DT.values()))
    for schritt in range(20):
        ges = sum(DT.values()); best = (tstat(ges) + 0.1, None, None, None)
        for k, v in kand:
            b = (k[0], k[1].split(" | ")[0])
            if b in genutzt: continue
            dn = tage_usd(blocke(SEL[k[0]] + [v]), k[0]); ts_ = tstat(ges - DT[k[0]] + dn)
            if ts_ > best[0]: best = (ts_, k, v, dn)
        if best[1] is None: break
        k = best[1]; SEL[k[0]].append(best[2]); DT[k[0]] = best[3]; genutzt.add((k[0], k[1].split(" | ")[0])); log.append((k[0], k[1], round(best[0], 2)))
    print(f"\n== {name}: {len(kand)} Kandidaten | t-Wert Basis {t0:.2f} -> {tstat(sum(DT.values())):.2f} | aufgenommen {len(log)}")
    for l in log: print("   ", l)
    return SEL
pol = POL["dynamisch 15 % / 8 %"]
def prop(name, SELx):
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SELx.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    for firma in ("Lucid", "MFFU"):
        ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res]); erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        ev_n, ev = kette(DAYS, pol, firma); mon = pd.Series([b for _, b in ev], index=[DAYS[k][0].to_period("M") for k, _ in ev]).groupby(level=0).sum()
        alle = pd.period_range(DAYS[0][0].to_period("M"), DAYS[-1][0].to_period("M"), freq="M"); mon = mon.reindex(alle, fill_value=0).iloc[4:]
        print(f"{name:34s} {firma:5s} | Tr/Mon {len(TR) / 60:.1f} | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste):.0f} "
              f"| Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | 1 Konto 2021-26 {sum(b for _, b in ev):,.0f} $, Monate mit Payout {(mon > 0).sum()}/{len(mon)}", flush=True)
ECHT = gierig(lade_kand("nacht/r75_*_day_tr.pkl") + lade_kand("nacht/r77_*_day_tr.pkl"), "echte strenge Kandidaten (r75 + Kerzen r77)")
ZUF = gierig(lade_kand("nacht/r75_*_day_zufall_tr.pkl"), "KONTROLLE Muenzwurf-Kandidaten")
print()
prop("17 Bots (Grundpaket, korrigiert)", {m_: [BASE[m_]] for m_ in BASE})
prop("17 + strenge echte", ECHT)
prop("17 + Muenzwurf (Kontrolle)", ZUF)
