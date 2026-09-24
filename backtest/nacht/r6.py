# Runde 6: realistische Prop-Simulation mit ganzen Kontrakten (MGC 10 $/Pkt, MCL 100 $/Pkt), max. 5 Kt je Markt,
# Modus "auslassen" (1 Kt > Risiko -> Trade entfaellt) vs "min1" (immer mind. 1 Kt)
import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r5.py").read().split("def als_tr")[0])
from sim2 import sim2
def kombi2(aktiv_namen, korb):
    NM = alle.NAMEN; prio = np.array([aktiv_namen.index(n) if n in aktiv_namen else 50 for n in NM], np.int64)
    aktiv = np.array([n in aktiv_namen for n in NM]); E_ = alle.E
    r = np.array(sim2(O, H, L, T, p_net, p_atr, frei, E_.j.to_numpy(np.int64), E_.ein.to_numpy(), E_.dir.to_numpy(np.int64), E_.stop.to_numpy(),
                      E_.ziel.to_numpy(), E_.s.to_numpy(np.int64), prio, aktiv, korb, 5.0, 3.0, True, tick, pv, 1.24))
    return pd.DataFrame(r, columns=["t0", "t1", "s", "dir", "R", "stop"])
def datum(t): return pd.to_datetime(np.asarray(t, np.int64), unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).normalize()
def usd(tr, pvm, risiko, modus, maxkt=5):
    q = np.floor(risiko / (tr.stop.to_numpy() * pvm))
    q = np.where(q < 1, 0 if modus == "auslassen" else 1, np.minimum(q, maxkt))
    return pd.DataFrame({"datum": datum(tr.t1 if "t1" in tr else tr.t_aus), "R": q * tr.R.to_numpy() * tr.stop.to_numpy() * pvm, "q": q})
G = {"Crabel+Fib+Korb": kombi2(["Crabel", "Fibonacci 30m"], True), "Fib+Korb": kombi2(["Fibonacci 30m"], True),
     "Crabel MGC": cg.rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]}
MCL = cl.rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]
rows = []
for (nm, tr), mit_mcl, modus, risiko, firma in itertools.product(G.items(), (False, True), ("auslassen", "min1"), (150, 250, 350, 500, 750), ("Lucid", "MFFU")):
    if nm != "Crabel MGC" and risiko == 750: continue
    t = usd(tr, 10.0, risiko, modus)
    if mit_mcl: t = pd.concat([t, usd(MCL, 100.0, risiko, modus)])
    t = t[t.q > 0]
    x = sim(t[["datum", "R"]], 1.0, firma, eval_max=180)
    rows.append(dict(strategie=nm + (" + Crabel MCL" if mit_mcl else ""), modus=modus, risiko=risiko, firma=firma, trades=len(t),
                     wr=(t.R > 0).mean(), usd_mon=t.R.sum() / 60, **x))
e = pd.DataFrame(rows); e.to_pickle("nacht/r6.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 60)
cols = ["strategie", "modus", "risiko", "firma", "trades", "wr", "usd_mon", "bestanden", "geplatzt", "zeit", "tage_bis_bestanden", "mit_auszahlung", "ausgezahlt_je_konto"]
print(e.sort_values("ausgezahlt_je_konto", ascending=False)[cols].head(30).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
