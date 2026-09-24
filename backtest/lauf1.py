exec(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/prep.py").read())
import strat, itertools, time
LV = strat.levels_je_tag(L)
K = {n: lib.kerzen(mn, n) for n in (1, 5, 15, 30, 60)}
EV = {n: strat.ifvg_ereignisse(K[n]) for n in (1, 5)}
print({n: len(e) for n, e in EV.items()})
MON = 12.0
ergeb = []
def rec(name, par, a):
    tr = lib.backtest(SA, a); e = lib.auswertung(tr, HALB)
    ergeb.append(dict(fam=name, **{k: str(v) for k, v in par.items()}, n=e["ges"]["n"], pf=e["ges"]["pf"], wr=e["ges"]["wr"], sumR=e["ges"]["sumR"],
                      usd=e["ges"]["usd"], n1=e["h1"]["n"], pf1=e["h1"]["pf"], n2=e["h2"]["n"], pf2=e["h2"]["pf"],
                      proMon=e["ges"]["n"] / MON))
t0 = time.time()
# Familie 1
for tf, tol, puf, zm, mg, fe in itertools.product((15, 30, 60), (0.5, 2.0), (0.3, 1.0), ("level", 1.0, 2.0, 3.0),
                                                  (0.3, 1.0), ("alle", "lon+ny", "ny", "asien")):
    rec("1 Level+FVG", dict(tf=tf, tol=tol, puf=puf, ziel=zm, minGap=mg, fenster=fe),
        strat.level_fvg(K[tf], L, LV, None, tol, puf, zm, mg, fe))
print("F1", len(ergeb), round(time.time() - t0))
# Familie 2
for ltf, htf in itertools.product((1, 5), (30, 60)):
    E = strat.htf_treffer(EV[ltf], K[htf], LV)
    for nl in (False, True):
        Es = E[E["htfLevel"]] if nl else E[E["inHTF"]]
        for puf, zm, fe in itertools.product((0.3, 1.0), ("level", 1.0, 2.0, 3.0), ("alle", "lon+ny", "ny", "asien")):
            rec("2 HTF-FVG+IFVG", dict(tf=f"{ltf}/{htf}", puf=puf, ziel=zm, fenster=fe, nurLevel=nl),
                strat.auftraege_aus(Es, LV, puf, zm, fe))
print("F2", len(ergeb), round(time.time() - t0))
# Familie 3
for ltf, puf, zm, fe, rueck in itertools.product((1, 5), (0.3, 1.0), ("level", 1.0, 2.0, 3.0),
                                                 ("alle", "lon+ny", "ny", "asien"), (15, 60)):
    rec("3 Sweep+IFVG", dict(tf=ltf, puf=puf, ziel=zm, fenster=fe, rueck=rueck),
        strat.sweep_ifvg(EV[ltf], K[1], LV, puf, zm, fe, rueck))
print("F3", len(ergeb), round(time.time() - t0))
print("FERTIG")
pd.DataFrame(ergeb).to_pickle(lib.HIER + "ergeb1.pkl")
