# Runde 20: Gold-Paket mit Scalps (COMEX 15m 1R + London 15m 1R) statt COMEX 30m 3R; Oel mit halbem Risiko
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r14.py").read().split("\nrows = []\nfor risiko")[0])
def scalp_orb(st, n, k):
    a_ = scalp.orb(d, tick, st, n, k, fenster=60); tt_ = trend_t.reindex(a_.t.to_numpy()).to_numpy()
    return nur_eng(lib.backtest(SA, ms(a_[a_.dir.to_numpy() * tt_ >= 3]), tick=tick, pv=pv, fee=1.24), "t_ein").rename(columns={"t_aus": "t1"})[["t_ein", "t1", "R", "stop"]]
comex15 = scalp_orb(8*60+20, 15, 1); london15 = scalp_orb(3*60, 15, 1)
V = {"bisher (Crabel, COMEX30 3R, Fib)": einzeln([cgE, orbE, fibE]),
     "neu (Crabel, COMEX15 1R, London15 1R, Fib)": einzeln([cgE, comex15, london15, fibE]),
     "neu ohne Fib": einzeln([cgE, comex15, london15])}
for nm, g in V.items():
    print(f"{nm:45s} Gold-Trades {len(g)} WR {(g.R>0).mean():.2f} PF {scalp.pf(g.R.to_numpy()):.2f}", flush=True)
    for risiko, firma in itertools.product((500, 750), ("Lucid", "MFFU")):
        t = pd.concat([usd(g, 10.0, risiko, "min1", 10), usd(MCL, 100.0, risiko * 0.5, "min1", 10)]); t = t[t.q > 0]
        s_ = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
        print(f"    {risiko}$ {firma:5s}: Trades/Mon {len(t)/60:.1f} WR {(t.R>0).mean():.2f} | bestanden {s_['bestanden']:.2f} geplatzt {s_['geplatzt']:.2f} Auszahlung {s_['mit_auszahlung']:.2f} Ø {s_['ausgezahlt_je_konto']:.0f}$ | Tage {s_['tage_bis_bestanden']:.0f}", flush=True)
