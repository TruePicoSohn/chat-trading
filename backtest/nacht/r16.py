# Runde 16: Stresstest Ausfuehrung - zusaetzlicher Schlupf je Seite (1 bzw. 3 Ticks extra)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r14.py").read().split("\nrows = []\nfor risiko")[0])
for extra in (0, 1, 3):
    g2 = gold.assign(R=gold.R - 2 * extra * 0.1 / gold.stop); o2 = MCL.assign(R=MCL.R - 2 * extra * 0.01 / MCL.stop)
    pfg = scalp.pf(g2.R.to_numpy()); pfo = scalp.pf(o2.R.to_numpy())
    for risiko, firma in ((500, "Lucid"), (500, "MFFU")):
        t = pd.concat([usd(g2, 10.0, risiko, "min1", 10), usd(o2, 100.0, risiko, "min1", 10)]); t = t[t.q > 0]
        s_ = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
        print(f"+{extra} Tick/Seite | PF Gold {pfg:.2f} Oel {pfo:.2f} | {firma} {risiko}$: bestanden {s_['bestanden']:.2f} geplatzt {s_['geplatzt']:.2f} Auszahlung {s_['mit_auszahlung']:.2f} Ø {s_['ausgezahlt_je_konto']:.0f}$", flush=True)
