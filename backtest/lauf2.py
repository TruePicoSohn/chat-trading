exec(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/prep.py").read())
import strat, strat2, itertools, time
LV = strat.levels_je_tag(L)
K = {n: lib.kerzen(mn, n) for n in (5, 15, 30, 60)}
A = {n: lib.atr(K[n], 14) for n in K}
TR = {n: strat2.trend_htf(mn, n) for n in (60, 240)}
ergeb = []
def rec(name, par, a, topdown=None):
    for td in (None, 60, 240):
        b = a if td is None else strat2.mit_trend(a, *TR[td])
        tr = lib.backtest(SA, b); e = lib.auswertung(tr, HALB)
        ergeb.append(dict(fam=name, **{k: str(v) for k, v in par.items()}, topdown=str(td),
                          n=e["ges"]["n"], pf=e["ges"]["pf"], wr=e["ges"]["wr"], sumR=e["ges"]["sumR"], usd=e["ges"]["usd"],
                          n1=e["h1"]["n"], pf1=e["h1"]["pf"], n2=e["h2"]["n"], pf2=e["h2"]["pf"], proMon=e["ges"]["n"] / 12))
t0 = time.time()
FE = ("alle", "lon+ny", "ny", "asien")
for tf, tiefe, sn, zm, fe in itertools.product((5, 15, 30), (0.5, 0.618), (0.786, 1.0), ("0", "-27", "2.0"), FE):
    rec("V1 Fibonacci", dict(tf=tf, tiefe=tiefe, stop=sn, ziel=zm, fenster=fe), strat2.fibonacci(K[tf], A[tf], tiefe, sn, zm, fe))
print("V1", len(ergeb), round(time.time() - t0), flush=True)
for tf, mu, tol, zm, fe in itertools.product((5, 15, 30), ("engulfing", "hammer", "star"), (0.5, 2.0), ("level", 1.0, 2.0), FE):
    rec("V2 Kerzenmuster@Level", dict(tf=tf, muster=mu, tol=tol, ziel=zm, fenster=fe), strat2.kerzenmuster(K[tf], LV, mu, tol, zm, fe))
print("V2", len(ergeb), round(time.time() - t0), flush=True)
for tf, ei, zm, fe in itertools.product((5, 15, 30, 60), ("schluss", "retest"), ("mess", 1.0, 2.0), FE):
    rec("V3 Kopf-Schulter", dict(tf=tf, einstieg=ei, ziel=zm, fenster=fe), strat2.kopf_schulter(K[tf], A[tf], ei, zm, fe))
print("V3", len(ergeb), round(time.time() - t0), flush=True)
for tf, ln, br, ei, zm, fe in itertools.product((5, 15, 30), (6, 12), (1.0, 2.0), ("schluss", "retest"), (1.0, 2.0), FE):
    rec("V4 Ausbruch", dict(tf=tf, laenge=ln, breite=br, einstieg=ei, ziel=zm, fenster=fe), strat2.ausbruch(K[tf], A[tf], ln, br, ei, zm, fe))
print("V4", len(ergeb), round(time.time() - t0), flush=True)
pd.DataFrame(ergeb).to_pickle(lib.HIER + "ergeb2.pkl")
print("FERTIG")
