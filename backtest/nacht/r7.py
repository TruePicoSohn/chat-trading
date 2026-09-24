# Runde 7: (a) nur Crabel Gold (+Oel) bei hoeherem Risiko/mehr Kontrakten fuer Prop; (b) COMEX-Eroeffnungsausbruch nur an engen Tagen (Crabel-Idee)
import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r6.py").read().split("rows = []")[0])
rows = []
for (nm, streams), modus, risiko, maxkt, firma in itertools.product({"Crabel Gold": [("g", 10.0)], "Crabel Gold + Oel": [("g", 10.0), ("l", 100.0)]}.items(),
                                                                   ("min1",), (500, 750, 1000, 1500), (5, 10), ("Lucid", "MFFU")):
    parts = []
    for s, pvm in streams:
        src = G["Crabel MGC"] if s == "g" else MCL
        parts.append(usd(src, pvm, risiko, modus, maxkt))
    t = pd.concat(parts); t = t[t.q > 0]
    x = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
    rows.append(dict(strategie=nm, risiko=risiko, maxkt=maxkt, firma=firma, wr=(t.R > 0).mean(), usd_mon=t.R.sum() / 60, **x))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.sort_values("ausgezahlt_je_konto", ascending=False).head(16).drop(columns=["konten"]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
# (b) COMEX-ORB nur an NR7/Innenstab-Tagen
d_ = markt.lade("MGC"); d_["t_close"] = d_.t + 60; trd = trend_minute("MGC")
tg = d_[d_.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
eng = ((rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)
a = scalp.orb(d_.assign(**{"rng": d_.h - d_.l}), tick, 8*60+20, 30, 3)
tt = trd.reindex(a.t.to_numpy()).to_numpy(); tagv = d_.set_index("t_close").tag.reindex(a.t.to_numpy()).to_numpy()
for ab, nurEng in itertools.product((0, 3, 5), (False, True)):
    aa = a[(a.dir.to_numpy() * tt >= ab) & ((pd.Series(tagv).map(eng).fillna(False).to_numpy()) if nurEng else True)]
    tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GRENZE
    if len(tr) > 20: print(f"COMEX-ORB Trend>={ab} {'nur enge Tage' if nurEng else 'alle Tage'}: n={len(tr)} WR={(tr.R>0).mean():.2f} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f}")
