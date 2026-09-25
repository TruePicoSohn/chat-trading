# Runde 20: Gold-Paket mit Scalps (COMEX 15m 1R + London 15m 1R) statt COMEX 30m 3R; Oel mit halbem Risiko
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r14.py").read().split("\nrows = []\nfor risiko")[0])
def scalp_orb(st, n, k):
    a_ = scalp.orb(d, tick, st, n, k, fenster=60); tt_ = trend_t.reindex(a_.t.to_numpy()).to_numpy()
    return nur_eng(lib.backtest(SA, ms(a_[a_.dir.to_numpy() * tt_ >= 3]), tick=tick, pv=pv, fee=1.24), "t_ein").rename(columns={"t_aus": "t1"})[["t_ein", "t1", "R", "stop"]]


c3 = scalp_orb(8*60+20, 15, 3); l3 = scalp_orb(3*60, 15, 3); a3 = scalp_orb(20*60, 30, 3); ny3 = scalp_orb(9*60+30, 15, 3)
V = {"Crabel + COMEX3 + London3": einzeln([cgE, c3, l3]),
     "+ Asien 20:00": einzeln([cgE, c3, l3, a3]),
     "+ Asien + NYSE": einzeln([cgE, c3, l3, a3, ny3])}
for nm, g in V.items():
    yy = pd.to_datetime(g.t1, unit="s").dt.year
    print(f"{nm:28s} Gold-Trades {len(g)} ({len(g)/60:.1f}/Mon) WR {(g.R>0).mean():.2f} PF {scalp.pf(g.R.to_numpy()):.2f} sumR {g.R.sum():.1f} | " + " ".join(f"{j}:{g.R[yy.values==j].sum():+.0f}" for j in range(2021, 2027)), flush=True)
    for firma in ("Lucid", "MFFU"):
        t = pd.concat([usd(g, 10.0, 750, "min1", 10), usd(MCL, 100.0, 375, "min1", 10)]); t = t[t.q > 0]
        s_ = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
        print(f"    750$ {firma:5s}: bestanden {s_['bestanden']:.2f} geplatzt {s_['geplatzt']:.2f} Auszahlung {s_['mit_auszahlung']:.2f} Ø {s_['ausgezahlt_je_konto']:.0f}$ | Tage {s_['tage_bis_bestanden']:.0f}", flush=True)
