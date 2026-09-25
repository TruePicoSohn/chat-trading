import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r14.py").read().split("\nrows = []\nfor risiko")[0])
for mitOel, risiko, firma in itertools.product((False, True), (500, 750), ("Lucid", "MFFU")):
    parts = [usd(gold, 10.0, risiko, "min1", 10)] + ([usd(MCL, 100.0, risiko * 0.5, "min1", 10)] if mitOel else [])
    t = pd.concat(parts); t = t[t.q > 0]; s_ = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
    print(f"{'Gold + Oel (halbes Risiko)' if mitOel else 'nur Gold-Paket':26s} {risiko}$ {firma}: Trades/Mon {len(t)/60:.1f} WR {(t.R>0).mean():.2f} | bestanden {s_['bestanden']:.2f} geplatzt {s_['geplatzt']:.2f} Zeit {s_['zeit']:.2f} Auszahlung {s_['mit_auszahlung']:.2f} Ø {s_['ausgezahlt_je_konto']:.0f}$ | Tage bis bestanden {s_['tage_bis_bestanden']:.0f}", flush=True)
